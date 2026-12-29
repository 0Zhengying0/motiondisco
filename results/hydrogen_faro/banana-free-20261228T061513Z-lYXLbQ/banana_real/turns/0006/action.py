import inspect
import os
import json
import numpy as np
import pinocchio as pin
from scipy.optimize import minimize
import lab
import ik_eval
from lab import *

print("=== LAB.PY ===")
print(inspect.getsource(lab))

print("=== TASK & ROBOTS ===")
rob = task.scene.robots[task.robot_id]
model = rob.pin_model
data = model.createData()
print("robot_id:", task.robot_id, "nq:", model.nq, "nv:", model.nv)
print("effortLimit[6:]:", np.round(model.effortLimit[6:], 1))
print("velocityLimit[6:]:", np.round(model.velocityLimit[6:], 1))

# Check link positions at initial q
q0 = np.array(task.resolved_state.robots[task.robot_id].q)
pin.forwardKinematics(model, data, q0)
pin.updateFramePlacements(model, data)
for fn in ["pelvis", "torso_link", "left_hip_pitch_link", "left_knee_link", "left_ankle_roll_link", "left_sole", "right_sole", "left_shoulder_pitch_link", "left_ee"]:
    if model.existFrame(fn):
        print(f"  init {fn:26s}: {np.round(data.oMf[model.getFrameId(fn)].translation, 4)}")

# Check Turn 3 plan if saved in /history/0003/
h3_dir = "/history/0003/0000"
if os.path.exists(h3_dir):
    print("history/0003/0000 files:", sorted(os.listdir(h3_dir)))
    for fn in ["plan.json", "report.json"]:
        fp = os.path.join(h3_dir, fn)
        if os.path.exists(fp):
            with open(fp) as f:
                txt = f.read()
            print(f"--- {fn} (len={len(txt)}) ---")
            print(txt[:1500])

# Test Pinocchio IK for direct step floor (z=0) -> table (z=0.73) without table penetration
id_ls = model.getFrameId("left_sole")
id_rs = model.getFrameId("right_sole")
R_sole = data.oMf[id_ls].rotation.copy()
lb = model.lowerPositionLimit[7:].copy()
ub = model.upperPositionLimit[7:].copy()

def test_step_up_ik():
    # left_sole on floor at x=0.50, y=0.12, z=0.0; right_sole on table at x=0.72, y=-0.12, z=0.73
    q_init = q0.copy()
    q_init[0:3] = [0.55, 0.0, 0.72]
    # Bend right hip/knee high
    q_init[13] = -2.2  # right_hip_pitch
    q_init[16] = 2.5   # right_knee
    q_init[17] = -0.3  # right_ankle_pitch
    x0 = np.concatenate([q_init[0:3], [0.0, 0.0, 0.0], q_init[7:]])
    bnds = [(0.35, 0.64), (-0.2, 0.2), (0.55, 0.85), (-0.3, 0.3), (-0.4, 0.5), (-0.2, 0.2)] + list(zip(lb, ub))
    def loss(x):
        q = q_init.copy()
        q[0:3] = x[0:3]
        R_p = pin.rpy.rpyToMatrix(x[3:6])
        q[3:7] = pin.Quaternion(R_p).coeffs()
        q[7:] = x[6:]
        pin.forwardKinematics(model, data, q)
        pin.updateFramePlacements(model, data)
        ls = data.oMf[id_ls]
        rs = data.oMf[id_rs]
        err = 200.0 * (np.sum((ls.translation - np.array([0.50, 0.12, 0.0]))**2) +
                       np.sum((rs.translation - np.array([0.72, -0.12, 0.73]))**2))
        err += 20.0 * (np.sum((ls.rotation - R_sole)**2) + np.sum((rs.rotation - R_sole)**2))
        # Penalize any right leg link colliding with table (x > 0.63 and z < 0.73)
        for fn in ["right_knee_link", "right_ankle_roll_link", "pelvis"]:
            if model.existFrame(fn):
                p = data.oMf[model.getFrameId(fn)].translation
                if p[0] > 0.63 and p[2] < 0.74:
                    err += 100.0 * (p[0] - 0.63)**2 * (0.74 - p[2])**2
        return err + 0.01 * np.sum(x[6:]**2)
    res = minimize(loss, x0, method="L-BFGS-B", bounds=bnds, options={"maxiter": 300})
    q = q_init.copy()
    q[0:3] = res.x[0:3]
    q[3:7] = pin.Quaternion(pin.rpy.rpyToMatrix(res.x[3:6])).coeffs()
    q[7:] = res.x[6:]
    pin.forwardKinematics(model, data, q)
    pin.updateFramePlacements(model, data)
    print(f"\n=== STEP-UP 0->0.73 IK (loss={res.fun:.2e}) ===")
    for fn in ["pelvis", "left_sole", "right_sole", "right_knee_link"]:
        if model.existFrame(fn):
            print(f"  {fn:18s}: {np.round(data.oMf[model.getFrameId(fn)].translation, 4)}")
    print("  right leg q:", np.round(q[13:19], 3))

test_step_up_ik()

# Build clean Plan A:
# floor walk -> grasp crate -> lift -> walk forward holding crate -> place crate on table -> release -> step onto table -> step onto crate -> grasp banana
pA = get_initial_mode()
walk(pA, 2)                                     # right, left step toward crate
append_mode(pA, left_ee=(15, 1), right_ee=(17, 1))  # grasp crate left & right
append_mode(pA, crate=())                       # lift crate off floor
walk(pA, 2)                                     # step closer to table while holding crate
append_mode(pA, crate=(6, 2, 1))                # place crate bottom(6) on table_short top(2)
append_mode(pA, left_ee=(), right_ee=())        # release crate
append_mode(pA, right_sole=())                  # lift right foot
append_mode(pA, right_sole=(2, 1))              # right foot on table_short top(2)
append_mode(pA, left_sole=())                   # lift left foot
append_mode(pA, left_sole=(2, 1))               # left foot on table_short top(2)
append_mode(pA, right_sole=())                  # lift right foot
append_mode(pA, right_sole=(14, 1))             # right foot on crate top(14)
append_mode(pA, left_sole=())                   # lift left foot
append_mode(pA, left_sole=(14, 1))              # left foot on crate top(14)
append_mode(pA, left_ee=(9, 1), right_ee=(11, 1))  # grasp banana left(9), right(11)

print(f"\nPlan A num modes: {len(pA['left_sole'])}")
okA, kinA, metA, _ = probe(pA, terminal=True)
print("Plan A probe: ok=", okA, "max_violation=", metA.get("max_violation"))
if kinA is not None:
    rxs = np.array(kinA["robot_xs"][task.robot_id])
    cxs = np.array(kinA["obj_xs"]["crate"])
    for k in range(len(rxs)):
        print(f"  k={k:2d}: rob={np.round(rxs[k,:3],3)} crate={np.round(cxs[k,:3],3)}")
    submit(pA, kso=kinA, iterations=300)
    print("Submitted Plan A with KSO seed.")
else:
    submit(pA, iterations=300)
    print("Submitted Plan A cold.")
