"""Measure the last feasible prefix pose and initialize the placement solve from it."""

import itertools
import json
import sys
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pinocchio as pin
from scipy.optimize import lsq_linear
from scipy.spatial.transform import Rotation

import ik_eval
from _task_loader import load_task
from shinka.performance import configured_seed, derive_seed, seed_python_numpy


def pose_geometry(task, states):
    rid = task.robot_id
    q = states["robot_xs"][rid][-1]
    model = task.scene.robots[rid].pin_model
    data = model.createData()
    pin.framesForwardKinematics(model, data, q[:model.nq])
    feet = {s: data.oMf[model.getFrameId(s)].translation.tolist()
            for s in ("left_sole", "right_sole")}

    box = states["obj_xs"]["white_box"][-1]
    table = task.resolved_state.fixed_env_objects["table_tall"].q
    box_half = np.asarray(task.scene.objects["white_box"].half_extents)
    table_half = np.asarray(task.scene.objects["table_tall"].half_extents)
    rb = Rotation.from_quat(box[3:7]).as_matrix()
    rt = Rotation.from_quat(table[3:7]).as_matrix()
    if not np.allclose(rt[:, 2], [0, 0, 1]):
        raise ValueError("Expected a horizontal tabletop in Parkour 1")
    top = table[:3] + rt[:, 2] * table_half[2]
    bottom = box[:3] - rb[:, 2] * box_half[2]

    # Nearest projected points of the box and tabletop, with all coordinates
    # bounded by their half-extents. Overlapping projections have zero distance.
    basis = np.column_stack((rb[:2, :], -rt[:2, :2]))
    limits = np.r_[box_half, table_half[:2]]
    nearest = lsq_linear(basis, top[:2] - box[:2], bounds=(-limits, limits), method="bvls")
    if not nearest.success:
        raise RuntimeError(nearest.message)
    corners = [bottom + rb[:, :2] @ (box_half[:2] * signs)
               for signs in itertools.product((-1, 1), repeat=2)]
    return dict(sole_xyz_m=feet, pelvis_xyz_m=q[:3].tolist(),
                box_center_xyz_m=box[:3].tolist(), box_bottom_center_xyz_m=bottom.tolist(),
                tabletop_center_xyz_m=top.tolist(), tabletop_half_extents_xy_m=table_half[:2].tolist(),
                box_bottom_minus_tabletop_z_m=float(bottom[2] - top[2]),
                bottom_corner_z_range_relative_to_top_m=[float(f(c[2] for c in corners) - top[2])
                                                         for f in (min, max)],
                box_to_tabletop_xy_gap_m=float(np.linalg.norm(nearest.fun)))


def continuation(source, kso):
    # Both solves use the same start-padded horizon (30). Remove one leading
    # padding state, retain the pinned initial pose, and hold the final pose
    # for the newly added contact. KSO controls are next configurations.
    count = kso.num_states
    if not kso.hard_initial or kso.has_terminal_goal or ik_eval.KSO_PAD != "start":
        raise ValueError("Unexpected prefix formulation")
    indices = [0, *range(2, count), count - 1]
    guess = {}
    for owner, blocks in source.items():
        guess[owner] = {}
        for name, old in blocks.items():
            if len(old) != count:
                raise ValueError("The two prefix horizons must match")
            guess[owner][name] = old[indices]
    controls = {
        "robots": {rid: {"next_configuration": xs[1:]} for rid, xs in guess["robots"].items()},
        "objects": {name: xs[1:] for name, xs in guess["objects"].items()},
    }
    kso.solver.set_initial_guess(guess, controls)
    states = kso.get_results()
    kso.resolve_collisions(states["robot_xs"], states["obj_xs"])
    kso.apply_params()


def inspect(arm, output):
    descent = arm in ("start_side", "target_side")
    plan_name = "table" if descent else arm
    raw = json.loads((output / "inputs" / f"{plan_name}.json").read_text())
    plan = {key: [tuple(v) for v in seq] for key, seq in raw.items()}
    if {len(seq) for seq in plan.values()} != {27} or ik_eval.bucket_length(21) != ik_eval.bucket_length(22):
        raise ValueError("Expected the archived 27-mode plan and matched KSO horizons")
    dest = output / arm
    dest.mkdir()
    seed = derive_seed(configured_seed(), "evaluation", 21)
    seed_python_numpy(seed)
    task = load_task()
    summary = dict(arm=arm, evaluation_seed=seed, mode21_warm_start="not_run")
    cost, states, err = ik_eval._solve_with_retries(ik_eval._truncate_plan(plan, 21), 21, "none", 4)
    if err or (cost is not False and states is None):
        raise RuntimeError(err or "Feasible KSO returned no trajectory")
    summary["mode20"] = "infeasible" if cost is False else "feasible"
    if cost is not False:
        np.savez(dest / "mode20_trajectory.npz", robot_q=states["robot_xs"][task.robot_id],
                 white_box_q=states["obj_xs"]["white_box"])
        summary.update(pose_geometry(task, states))
        if descent:
            # Use state 18 from the same accepted 0..20 trajectory in both arms.
            # A separate 0..18 solve could land somewhere else.
            at18 = {key: {k: v[18:19] for k, v in states[key].items()}
                    for key in ("robot_xs", "obj_xs")}
            feet = pose_geometry(task, at18)["sole_xyz_m"]
            far_edge = float(task.resolved_state.fixed_env_objects["table_short"].q[0]
                             + task.scene.objects["table_short"].half_extents[0])
            summary["mode18_sole_xyz_m"] = feet
            summary["short_table_far_edge_x_m"] = far_edge
            summary["mode18_both_on_far_floor"] = all(
                xyz[0] > far_edge and abs(xyz[2]) <= 0.01 for xyz in feet.values()
            )
        (dest / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")

        # trim_results trims the physical q arrays but deliberately preserves
        # the full padded x0_dict in backend coordinates.
        def seed_from_previous(kso, cms):
            continuation(states["x0_dict"], kso)
        seed_python_numpy(seed)
        ik_eval._pools["none"] = None
        with patch.object(ik_eval.kso_warm_start, "apply", seed_from_previous):
            c21, _, err = ik_eval._solve_with_retries(ik_eval._truncate_plan(plan, 22), 22, "none", 4)
        summary["mode21_warm_start"] = "error" if err else ("infeasible" if c21 is False else "feasible")
        summary["mode21_solver_error"] = err
        summary["mode21_failed_solves"] = ik_eval._pooled(ik_eval._failed_attempts[(22, "none")])
    (dest / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(f"{arm}: mode 20 {summary['mode20']}, mode 21 {summary['mode21_warm_start']}", flush=True)
    if err:
        raise RuntimeError(err)


if __name__ == "__main__":
    inspect(sys.argv[1], Path(sys.argv[2]).resolve())
