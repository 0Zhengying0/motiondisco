"""GPU regression against FARO/Pinocchio/Coal for every pair and node."""
import os
from pathlib import Path
import sys

import numpy as np
import pytest


@pytest.mark.skipif(os.environ.get("MOTIONDISCO_SOLVER_DEVICE") not in ("geometry", "cuda"),
                    reason="requires FARO's compiled CUDA geometry backend and a GPU")
def test_g1_batched_geometry(monkeypatch):
    example = Path(__file__).resolve().parents[1] / "examples/loco_manipulation"
    monkeypatch.syspath_prepend(str(example))
    import pinocchio as pin
    from _task_loader import load_task
    from cuda_geometry import BatchedCollisionManager
    from faro.collision.collision_index import CollisionIndex
    from faro.collision.collision_manager import CollisionManager

    task = load_task("example_scene", "default")
    scene, state = task.scene, task.resolved_state
    index = CollisionIndex.from_scene(scene)
    cpu = CollisionManager(scene, index)
    gpu = BatchedCollisionManager(scene, index)
    rng = np.random.default_rng(42)
    rid = task.robot_id
    model = scene.robots[rid].pin_model
    q0 = state.robots[rid].q
    increments = rng.normal(size=(11, 40))
    increments[3:6, :5] *= 1.e-8
    increments[3:6, 5:10] *= 5.
    reference = np.array([-.3, .25, 1., .5, -.5, .5, .5])
    expected = np.stack([pin.liegroups.SE3().integrate(reference, v) for v in increments[:6].T])
    retracted = gpu.retract_manifold(increments, reference)
    np.testing.assert_allclose(retracted[:7].T, expected, atol=1e-12, rtol=0)
    np.testing.assert_array_equal(retracted[7:], increments[6:])
    rng = np.random.default_rng(42)
    for nodes in (1, 21, 4):
        robot = np.stack([q0 if k == 0 else pin.integrate(model, q0, rng.normal(0, .13, model.nv))
                          for k in range(nodes)])
        objects = {}
        for name, obj in state.env_objects.items():
            obj_q = np.tile(obj.q[:7], (nodes, 1))
            obj_q[1:, :3] += rng.normal(0, .3, (nodes-1, 3))
            if nodes > 1:
                quat = rng.normal(size=(nodes-1, 4))
                obj_q[1:, 3:] = quat / np.linalg.norm(quat, axis=1, keepdims=True)
                # Force a box/box penetration, including its nearest witnesses.
                obj_q[1] = state.fixed_env_objects["table1"].q[:7]
                obj_q[-1, 3:] *= 1.00001  # A non-unit intermediate solver iterate.
            objects[name] = obj_q
        for manager in (cpu, gpu):
            manager.allocate(nodes-1)
            manager.set_fixed_env_qs(state)
            manager.set_robot_trajectories({rid: robot})
            manager.set_movable_poses(objects)
            manager.resolve_all()
        for attr in ("cap_T_W", "cap_T_W_inv", "obj_T_W", "obj_T_W_inv"):
            for name, expected in getattr(cpu, attr).items():
                np.testing.assert_allclose(getattr(gpu, attr)[name], expected, atol=1e-12, rtol=0)
        for group, pairs in index.groups.items():
            for name in pairs:
                cc, gc = cpu.buffers.coll_pair_dists[name], gpu.buffers.coll_pair_dists[name]
                for key in ("dist", "p1_W", "p2_W"):
                    tol = 2.e-6 if key == "dist" else 3.e-4
                    np.testing.assert_allclose(gc[key], cc[key], atol=tol, rtol=0,
                                               err_msg=f"{group} {pairs[name]} {key}")
                np.testing.assert_allclose(gpu.buffers.coll_pair_vals[name], cpu.buffers.coll_pair_vals[name],
                                           atol=3.e-4, rtol=0, err_msg=f"{group} {pairs[name]}")
    assert gpu.cuda_queries > 0 and gpu.coal_queries > 0
    assert gpu.cuda_queries + gpu.coal_queries == (1+21+4)*len(index.pair_names)
