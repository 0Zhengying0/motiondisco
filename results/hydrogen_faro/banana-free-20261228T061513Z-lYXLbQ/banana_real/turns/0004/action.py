import inspect
import pickle
import numpy as np
import pinocchio as pin
import lab
import ik_eval
import to_eval
from lab import *

print("=== LAB.PY ===")
print(inspect.getsource(lab))

print("=== IK_EVAL FULL ===")
print(inspect.getsource(ik_eval))

print("=== TO_EVAL RELEVANT ===")
to_src = inspect.getsource(to_eval).splitlines()
print(f"to_eval lines: {len(to_src)}")
for i, line in enumerate(to_src[:180], 1):
    print(f"{i:3d}: {line}")

# Inspect Turn 3 Candidate 0000 KSO result if available
try:
    ik3 = previous(3, 0, "ik")
    print("\n=== CANDIDATE 3/0000 IK ===")
    print("keys:", list(ik3.keys()))
    rxs = np.array(ik3["robot_xs"][task.robot_id])
    cxs = np.array(ik3["obj_xs"]["crate"])
    for k in range(len(rxs)):
        print(f"  k={k:2d}: rob={np.round(rxs[k,:3],4)} crate={np.round(cxs[k,:3],4)}")
    # Print final joint angles and frame placements at k=18
    model = task.scene.robots[task.robot_id].pin_model
    data = model.createData()
    q18 = rxs[-1]
    pin.forwardKinematics(model, data, q18)
    pin.updateFramePlacements(model, data)
    for fname in ["pelvis", "left_sole", "right_sole", "left_ee", "right_ee"]:
        fid = model.getFrameId(fname)
        M = data.oMf[fid]
        print(f"  k=18 {fname:12s}: pos={np.round(M.translation,4)} rpy={np.round(pin.rpy.matrixToRpy(M.rotation),3)}")
    print("  k=18 joints (7:):", np.round(q18[7:], 3))
except Exception as e:
    print("Could not load previous(3,0,'ik'):", e)

# Quick diagnostic: check feasible terminal pose & banana reachability
model = task.scene.robots[task.robot_id].pin_model
data = model.createData()
q_test = np.array(task.resolved_state.robots[task.robot_id].q)
q_test[0:3] = [0.988, 0.0, 1.82]
q_test[3:7] = [0.0, 0.0, 0.0, 1.0]
q_test[7:] = 0.0
# Raise both arms straight up: shoulder_pitch = -pi/2 (-1.57) or +? Let's check both signs
for sp in [-1.57, 1.57, -2.5]:
    qt = q_test.copy()
    # find shoulder_pitch indices
    for jid, j in enumerate(model.joints):
        nm = model.names[jid]
        if "shoulder_pitch" in nm:
            qt[j.idx_q] = sp
    pin.forwardKinematics(model, data, qt)
    pin.updateFramePlacements(model, data)
    le = data.oMf[model.getFrameId("left_ee")].translation
    re = data.oMf[model.getFrameId("right_ee")].translation
    ls = data.oMf[model.getFrameId("left_sole")].translation
    print(f"sp={sp:5.2f}: left_sole={np.round(ls,4)}, left_ee={np.round(le,4)}, right_ee={np.round(re,4)}")
