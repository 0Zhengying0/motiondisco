import inspect
import numpy as np
import pinocchio as pin
import env
import _task_loader
import ik_eval
import to_eval
from lab import *

print("=== ENV.PY ===")
print(inspect.getsource(env))

print("=== IK_EVAL.PY (first 120 lines) ===")
print("\n".join(inspect.getsource(ik_eval).splitlines()[:120]))

print("=== TO_EVAL.PY (first 120 lines) ===")
print("\n".join(inspect.getsource(to_eval).splitlines()[:120]))

print("=== SCENE DETAILS ===")
sc = task.scene
print("collision_rules:", sc.collision_rules)
print("contact_mode:", sc.contact_mode if hasattr(sc, "contact_mode") else None)
for name, obj in sc.objects.items():
    print(f"obj {name}: type={type(obj).__name__}, pos={getattr(obj, 'pos', None)}, half_extents={getattr(obj, 'half_extents', None)}")
    if hasattr(obj, "faces"):
        for f in obj.faces:
            print("  face:", f)

rob = sc.robots[task.robot_id]
model = rob.pin_model
data = model.createData()
q0 = np.array(task.resolved_state.robots[task.robot_id].q)
pin.forwardKinematics(model, data, q0)
pin.updateFramePlacements(model, data)
print("\n=== ROBOT FRAMES & JOINTS ===")
for i, j in enumerate(model.joints):
    name = model.names[i]
    idx_q = j.idx_q
    nq_j = j.nq
    lb = model.lowerPositionLimit[idx_q:idx_q+nq_j] if nq_j > 0 else []
    ub = model.upperPositionLimit[idx_q:idx_q+nq_j] if nq_j > 0 else []
    print(f"joint {i:2d} {name:28s} q0={np.round(q0[idx_q:idx_q+nq_j],3)} bounds=({np.round(lb,3)}, {np.round(ub,3)})")

print("\nFrame positions at q0:")
for f in model.frames:
    if any(k in f.name for k in ["sole", "foot", "ankle", "hand", "ee", "palm", "torso", "pelvis", "head", "wrist"]):
        fid = model.getFrameId(f.name)
        print(f"  {f.name:30s}: {np.round(data.oMf[fid].translation, 4)}")

# Check max standing height (legs straight)
q_straight = q0.copy()
q_straight[7:] = 0.0
pin.forwardKinematics(model, data, q_straight)
pin.updateFramePlacements(model, data)
l_sole = [f.name for f in model.frames if "sole" in f.name or "foot" in f.name]
print("Frame z at q_straight (pelvis z=0.7747):")
for fname in l_sole + [f.name for f in model.frames if "palm" in f.name or "hand" in f.name or "ee" in f.name]:
    fid = model.getFrameId(fname)
    print(f"  {fname:30s}: {np.round(data.oMf[fid].translation, 4)}")

print("\n=== QUICK KSO PROBES ===")
def try_probe(label, plan, terminal=False):
    try:
        ok, kin, metrics, _ = probe(plan, terminal=terminal)
        print(f"PROBE [{label}]: ok={ok}, max_viol={metrics['max_violation']:.5f}, n_modes={len(plan['left_sole'])}")
        if kin and "robot_xs" in kin:
            rxs = kin["robot_xs"][task.robot_id]
            cxs = kin["obj_xs"].get("crate", None)
            print(f"  final robot xyz={np.round(rxs[-1][:3], 4)}, crate xyz={np.round(cxs[-1][:3], 4) if cxs is not None else None}")
        return ok, kin, metrics
    except Exception as e:
        print(f"PROBE [{label}] ERROR: {e}")
        return False, None, None

# Test 1: Direct step floor -> table_short (face 2)
p1 = get_initial_mode()
append_mode(p1, right_sole=())
append_mode(p1, right_sole=(2, 1))
append_mode(p1, left_sole=())
append_mode(p1, left_sole=(2, 1))
try_probe("direct_floor_to_table", p1, terminal=False)

# Test 2: Step floor -> crate -> table_short
p2 = get_initial_mode()
append_mode(p2, right_sole=())
append_mode(p2, right_sole=(14, 1))
append_mode(p2, left_sole=())
append_mode(p2, left_sole=(14, 1))
append_mode(p2, right_sole=())
append_mode(p2, right_sole=(2, 1))
append_mode(p2, left_sole=())
append_mode(p2, left_sole=(2, 1))
try_probe("floor_crate_table", p2, terminal=False)

# Test 3: Terminal pose only (stand on crate on table? No, full trajectory needed, so test lifting crate from table? Wait, check crate on table + robot on crate -> banana)
# Let's test if standing on table, can robot grasp crate on floor?
p3 = get_initial_mode()
append_mode(p3, right_sole=())
append_mode(p3, right_sole=(14, 1))
append_mode(p3, left_sole=())
append_mode(p3, left_sole=(14, 1))
append_mode(p3, right_sole=())
append_mode(p3, right_sole=(2, 1))
append_mode(p3, left_sole=())
append_mode(p3, left_sole=(2, 1))
append_mode(p3, left_ee=(15, 1), right_ee=(17, 1))
append_mode(p3, crate=())
append_mode(p3, crate=(6, 2, 1))
try_probe("crate_step_then_lift_crate_to_table", p3, terminal=False)
