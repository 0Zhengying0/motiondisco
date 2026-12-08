"""Trajectory-batched collision updates for the FARO KSO and TO entry points."""
import ctypes as ct
from functools import lru_cache
from pathlib import Path
import sys
import weakref

import numpy as np
from faro.collision.collision_manager import CollisionManager
from faro.configs.identifiers import capsule_name
from faro.configs.objects import FixedBox, Plane
from shinka.performance import event

# Match the plain C structs in geometry.h, including double alignment.
_joint = np.dtype([("parent", "i4"), ("kind", "i4"), ("q", "i4"), ("placement", "f8", (3, 4))], align=True)
_shape = np.dtype([("joint", "i4"), ("kind", "i4"), ("size", "f8", (3,)), ("placement", "f8", (3, 4))], align=True)
_identity = np.eye(4)[:3]
_joint_types = {"JointModelRX": 0, "JointModelRY": 1, "JointModelRZ": 2, "JointModelFreeFlyer": 3}


@lru_cache(maxsize=1)
def _library():
    path = Path(sys.prefix) / "lib/libmotiondisco_geometry.so"
    if not path.is_file():
        raise RuntimeError(f"Missing {path}. Build both FARO backends with scripts/build_faro_cuda.sh.")
    lib = ct.CDLL(str(path))
    ptr, integer = ct.c_void_p, ct.c_int
    for name, result, arguments in (
        ("md_geometry_create", ptr, [ptr, integer, ptr, integer, ptr, integer, integer]),
        ("md_coal_create", ptr, [ptr, integer, ptr, integer]),
        ("md_geometry_retract", integer, [ptr, ptr, ptr, integer, ptr]),
        ("md_geometry_run", integer, [ptr, ptr, integer, ptr, ptr]),
        ("md_coal_finish", integer, [ptr, integer, ptr, ptr]),
        ("md_geometry_destroy", None, [ptr]), ("md_coal_destroy", None, [ptr]),
        ("md_geometry_error", ct.c_char_p, []), ("md_coal_error", ct.c_char_p, []),
    ):
        fn = getattr(lib, name)
        fn.restype = result
        fn.argtypes = arguments
    return lib


def supports(scene):
    return (all(j.shortname() in _joint_types for cfg in scene.robots.values()
                for j in list(cfg.pin_model.joints)[1:]) and
            all(isinstance(obj, (Plane, FixedBox)) for obj in
                (*scene.env_objects.values(), *scene.fixed_env_objects.values())))


class BatchedCollisionManager(CollisionManager):
    """Upload scene topology once and reuse trajectory-sized workspaces."""
    def __init__(self, scene, index):
        super().__init__(scene, index)
        joints, shapes, names = [], [], []
        self._robot_cols, self._object_cols = {}, {}
        nq = 0
        for rid, cfg in scene.robots.items():
            model = cfg.pin_model
            ids = {0: -1}
            self._robot_cols[rid] = slice(nq, nq + model.nq)
            for i in range(1, model.njoints):
                joint = model.joints[i]
                ids[i] = len(joints)
                joints.append((ids[int(model.parents[i])], _joint_types[joint.shortname()],
                               nq + joint.idx_q, model.jointPlacements[i].homogeneous[:3]))
            nq += model.nq
            for name, cap in cfg.collision_model.capsules.items():
                frame = model.frames[model.getFrameId(cap.frame)]
                names.append(capsule_name(rid, name))
                shapes.append((ids[frame.parentJoint], 0, (cap.radius, cap.length, 0), frame.placement.homogeneous[:3]))
        for name, obj in {**scene.fixed_env_objects, **scene.env_objects}.items():
            names.append(name)
            plane = isinstance(obj, Plane)
            shapes.append((len(joints), 2 if plane else 1, (0, 0, 0) if plane else obj.half_extents, _identity))
            joints.append((-1, 3, nq, _identity))
            self._object_cols[name] = slice(nq, nq + 7)
            nq += 7
        self._names = names
        mapping = {name: i for i, name in enumerate(names)}
        pairs = [p for group in index.groups.values() for p in group.values()]
        self._pairs = [p.name for p in pairs]
        edges = np.array([(mapping[p.name_i], mapping[p.name_j]) for p in pairs], dtype="i4")
        joint_desc, shape_desc = np.array(joints, dtype=_joint), np.array(shapes, dtype=_shape)
        lib = _library()
        self._device = lib.md_geometry_create(joint_desc.ctypes.data, len(joints), shape_desc.ctypes.data,
                                              len(shapes), edges.ctypes.data, len(pairs), nq)
        if not self._device:
            raise RuntimeError(lib.md_geometry_error().decode())
        weakref.finalize(self, lib.md_geometry_destroy, self._device)
        self._coal = lib.md_coal_create(shape_desc.ctypes.data, len(shapes), edges.ctypes.data, len(pairs))
        if not self._coal:
            raise RuntimeError(lib.md_coal_error().decode())
        weakref.finalize(self, lib.md_coal_destroy, self._coal)
        self._nq = nq
        self._fixed_q = {}
        self.cuda_queries = self.coal_queries = self.updates = 0

    def allocate(self, N):
        buffers = super().allocate(N)
        self.obj_T_W.clear()
        self.obj_T_W_inv.clear()
        n = self.N + 1
        self._q = np.empty((n, self._nq))
        self._poses = np.empty((len(self._names), n, 3, 4))
        self._hits = np.empty((len(self._pairs), n, 16))
        self._movable_ready = set()
        for name, q in self._fixed_q.items():
            self._q[:, self._object_cols[name]] = q
        return buffers

    def set_fixed_env_qs(self, resolved_state):
        super().set_fixed_env_qs(resolved_state)
        self._fixed_q = {k: v.q[:7].copy() for k, v in resolved_state.fixed_env_objects.items()}
        if self.N is not None:
            for name, q in self._fixed_q.items():
                self._q[:, self._object_cols[name]] = q

    def set_robot_trajectories(self, trajectories):
        if self.N is None:
            raise RuntimeError("Allocate the collision horizon first")
        if trajectories.keys() != self._robot_cols.keys():
            raise ValueError("Robot trajectory keys must match scene robot IDs")
        for rid, cols in self._robot_cols.items():
            q = np.asarray(trajectories[rid], dtype=float)
            if q.shape != self._q[:, cols].shape or not np.isfinite(q).all():
                raise ValueError(f"Invalid trajectory for {rid!r}")
            self._q[:, cols] = q
        self._robot_poses_ready = True

    def set_movable_poses(self, trajectories):
        if self.N is None:
            raise RuntimeError("Allocate the collision horizon first")
        for name, q in trajectories.items():
            q = np.asarray(q, dtype=float)
            if name not in self.scene.env_objects or q.ndim != 2 or q.shape[0] != self.N+1 or q.shape[1] < 7:
                raise ValueError(f"Invalid movable object trajectory for {name!r}")
            self._q[:, self._object_cols[name]] = q[:, :7]
            self._movable_ready.add(name)

    def retract_manifold(self, states, x0):
        """Reconstruct KSO poses from local increments for the next collision update."""
        n = states.shape[1]
        twists = np.ascontiguousarray(states[:6].T, dtype=np.float64)
        reference = np.ascontiguousarray(x0[:7], dtype=np.float64)
        if twists.shape != (n, 6) or reference.shape != (7,):
            raise ValueError("Expected 6D KSO increments and a 7D reference pose")
        base = np.empty((n, 7))
        lib = _library()
        if lib.md_geometry_retract(self._device, reference.ctypes.data, twists.ctypes.data, n, base.ctypes.data):
            raise RuntimeError(lib.md_geometry_error().decode())
        return np.vstack((base.T, states[6:]))

    def resolve_all(self):
        if self.N is None or not self._robot_poses_ready:
            raise RuntimeError("Set the collision horizon and robot trajectories first")
        if self.scene.fixed_env_objects and not self._fixed_env_ready:
            raise RuntimeError("Fixed environment poses are missing")
        if self.scene.env_objects.keys() - self._movable_ready:
            raise RuntimeError("Movable object trajectories are missing")
        n = self.N + 1
        lib = _library()
        if lib.md_geometry_run(self._device, self._q.ctypes.data, n, self._poses.ctypes.data, self._hits.ctypes.data):
            raise RuntimeError(lib.md_geometry_error().decode())
        fallback = lib.md_coal_finish(self._coal, n, self._poses.ctypes.data, self._hits.ctypes.data)
        if fallback < 0:
            raise RuntimeError(lib.md_coal_error().decode())
        self.coal_queries += fallback
        self.cuda_queries += n * len(self._pairs) - fallback
        self.updates += 1
        event("cuda_geometry", nodes=n, cuda_pairs=n * len(self._pairs) - fallback, coal_pairs=fallback)
        for i, name in enumerate(self._pairs):
            hit = self._hits[i]
            d = self.buffers.coll_pair_dists[name]
            d["dist"][:] = hit[:, 0]
            d["p1_W"][:] = hit[:, 1:4]
            d["p2_W"][:] = hit[:, 4:7]
            vals = self.buffers.coll_pair_vals[name]
            vals[:3] = hit[:, 10:13].T
            vals[3:6] = hit[:, 13:16].T
            vals[6:] = hit[:, 7:10].T
        for i, name in enumerate(self._names):
            if name in self.capsules:
                world, inverse = self.cap_T_W, self.cap_T_W_inv
            elif name in self.scene.env_objects:
                world, inverse = self.obj_T_W, self.obj_T_W_inv
            else:
                continue
            if name not in world:
                world[name] = np.empty((n, 4, 4))
                inverse[name] = np.empty((n, 4, 4))
            t = self._poses[i]
            world[name][:, :3] = t
            world[name][:, 3] = (0, 0, 0, 1)
            rt = t[:, :, :3].transpose(0, 2, 1)
            inverse[name][:, :3, :3] = rt
            inverse[name][:, :3, 3] = -(rt @ t[:, :, 3:])[:, :, 0]
            inverse[name][:, 3] = (0, 0, 0, 1)
