import inspect
import numpy as np
import pinocchio as pin
from scipy.optimize import minimize
import lab
import ik_eval
import to_eval
from lab import *

print("=== LAB.PY ===")
for i, l in enumerate(inspect.getsource(lab).splitlines(), 1):
    print(f"{i:3d}: {l}")

print("\n=== IK_EVAL (_solve_kso / _make_kso_task) ===")
ik_lines = inspect.getsource(ik_eval).splitlines()
print(f"ik_eval total lines: {len(ik_lines)}")
for i, l in enumerate(ik_lines, 1):
    if "def " in l or "max_violation" in l or "kso" in l.lower() or "seed" in l.lower() or "warm" in l.lower() or "goal" in l.lower():
        print(f"{i:3d}: {l}")

print("\n=== TO_EVAL (lines 180-300) ===")
to_lines = inspect.getsource(to_eval).splitlines()
for i in range(180, min(len(to_lines), 290)):
    print(f"{i+1:3d}: {to_lines[i]}")

# Check joint limits and terminal IK feasibility in Pinocchio
model = task.scene.robots[task.robot_id].pin_model
data = model.createData()
print("\n=== JOINT LIMITS ===")
for jid in range(2, model.njoints):
    j = model.joints[jid]
    nm = model.names[jid]
    iq = j.idx_q
    print(f"q[{iq:2d}] {nm:28s}: [{model.lowerPositionLimit[iq]:6.3f}, {model.upperPositionLimit[iq]:6.3f}]")

# Try numerical IK at pelvis=[0.988, 0.0, 1.82], crate=[0.988, 0.0, 0.88]
# Check sole and ee frame orientations at q0
q0 = np.array(task.resolved_state.robots[task.robot_id].q)
pin.forwardKinematics(model, data, q0)
pin.updateFramePlacements(model, data)
for fn in ["left_sole", "right_sole", "left_ee", "right_ee"]:
    M = data.oMf[model.getFrameId(fn)]
    print(f"init {fn:10s}: pos={np.round(M.translation,4)} R_diag={np.round(np.diag(M.rotation),3)} z_col={np.round(M.rotation[:,2],3)}")

# Numerical IK for terminal pose: pelvis=[0.988,0,1.82], soles at z=1.030 flat, left_ee at [1.0,0.03,2.48], right_ee at [1.0,-0.03,2.48]
# Note: check what orientation left_ee/right_ee had in k=18 of Candidate 3/0000:
# k=18 left_ee rpy=[1.559, -0.002, 0.007], right_ee rpy=[-1.502, -0.006, -0.007]
# Let's check what R that corresponds to: z-axis of ee points inward (left_ee z -> -y, right_ee z -> +y)!
R_sole = data.oMf[model.getFrameId("left_sole")].rotation.copy()
R_le_target = pin.rpy.rpyToMatrix(np.array([np.pi/2, 0.0, 0.0]))   # z-col = [0, -1, 0]
R_re_target = pin.rpy.rpyToMatrix(np.array([-np.pi/2, 0.0, 0.0]))  # z-col = [0, +1, 0]

q_seed = q0.copy()
q_seed[0:3] = [0.988, 0.0, 1.82]
q_seed[3:7] = [0.0, 0.0, 0.0, 1.0]
q_seed[7:] = 0.0
# Set shoulder pitch up
for jid in range(2, model.njoints):
    if "shoulder_pitch" in model.names[jid]:
        q_seed[model.joints[jid].idx_q] = -2.2

lb = model.lowerPositionLimit[7:].copy()
ub = model.upperPositionLimit[7:].copy()
bounds = list(zip(lb, ub))

id_ls = model.getFrameId("left_sole")
id_rs = model.getFrameId("right_sole")
id_le = model.getFrameId("left_ee")
id_re = model.getFrameId("right_ee")

def ik_loss(qj):
    q = q_seed.copy()
    q[7:] = qj
    pin.forwardKinematics(model, data, q)
    pin.updateFramePlacements(model, data)
    ls = data.oMf[id_ls]
    rs = data.oMf[id_rs]
    le = data.oMf[id_le]
    re = data.oMf[id_re]
    err = 0.0
    # soles: z=1.030, x near 0.988, y near +/-0.11, orientation R_sole
    err += 100.0 * ((ls.translation[2] - 1.030)**2 + (rs.translation[2] - 1.030)**2)
    err += 10.0 * ((ls.translation[0] - 0.988)**2 + (rs.translation[0] - 0.988)**2)
    err += 10.0 * (np.sum((ls.rotation - R_sole)**2) + np.sum((rs.rotation - R_sole)**2))
    # ees: banana at [1.0, 0.0, 2.5], half_extents [0.03, 0.03, 0.075]
    # left_ee y=+0.03, right_ee y=-0.03, x=1.0, z in [2.425, 2.575] (aim 2.45)
    err += 100.0 * ((le.translation[0] - 1.0)**2 + (le.translation[1] - 0.03)**2 + max(0.0, 2.435 - le.translation[2])**2 + max(0.0, le.translation[2] - 2.565)**2)
    err += 100.0 * ((re.translation[0] - 1.0)**2 + (re.translation[1] + 0.03)**2 + max(0.0, 2.435 - re.translation[2])**2 + max(0.0, re.translation[2] - 2.565)**2)
    err += 10.0 * (np.sum((le.rotation[:, 2] - R_le_target[:, 2])**2) + np.sum((re.rotation[:, 2] - R_re_target[:, 2])**2))
    return err

res = minimize(ik_loss, q_seed[7:], method="L-BFGS-B", bounds=bounds, options={"maxiter": 400})
q_sol = q_seed.copy()
q_sol[7:] = res.x
pin.forwardKinematics(model, data, q_sol)
pin.updateFramePlacements(model, data)
print(f"\n=== PINOCCHIO TERMINAL IK (loss={res.fun:.2e}) ===")
for fn in ["left_sole", "right_sole", "left_ee", "right_ee"]:
    M = data.oMf[model.getFrameId(fn)]
    print(f"  {fn:10s}: pos={np.round(M.translation,4)} z_col={np.round(M.rotation[:,2],3)}")
print("  joints:", np.round(q_sol[7:], 3))
