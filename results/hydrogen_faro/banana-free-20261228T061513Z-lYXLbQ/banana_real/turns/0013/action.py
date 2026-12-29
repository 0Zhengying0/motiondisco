import json, os, pickle
import numpy as np
import faro, to_eval, lab

print("=== HISTORY & CACHE ===")
print("history:", sorted(os.listdir("/history")))
if os.path.exists("/lab"):
    print("lab:", sorted(os.listdir("/lab")))

print("\n=== TURN 12 FEEDBACK TOP (lines 1-170) ===")
with open("/history/0012/feedback.txt") as f:
    lines = f.read().splitlines()
for i, l in enumerate(lines[:170], 1):
    print(f"{i:3d}: {l}")

print("\n=== LAB.PY SUBMIT / PROBE / OPTIMIZE ===")
with open(lab.__file__) as f:
    lab_lines = f.read().splitlines()
for i, l in enumerate(lab_lines, 1):
    if "def " in l or i > 100:
        print(f"lab:{i:3d}: {l}")

print("\n=== 0006/0000 MODES 0-9 DETAIL & PWR JTS ===")
rob = lab.task.scene.robots[lab.task.robot_id]
jnames = list(rob.pin_model.names)
tau_max = np.array(rob.tau_max)
vel_max = np.array(rob.vel_max)
slope = tau_max / vel_max
n_act = len(tau_max)
v_start = rob.nq + (rob.nv - n_act)

h6 = "/history/0006/0000"
with open(os.path.join(h6, "plan.json")) as f:
    p6 = json.load(f)
with open(os.path.join(h6, "to_run.pkl"), "rb") as f:
    res = pickle.load(f)["results"]

rxs = np.array(res["robot_xs"][lab.task.robot_id])
cxs = np.array(res["obj_xs"]["crate"])
torques = np.array(res["torques"][lab.task.robot_id])
t_scale = np.array(res["t_scale"]).reshape(-1)
rob_Ws = {k: np.array(v) for k, v in res["rob_Ws"][lab.task.robot_id].items()}

for m in range(10):
    i0, i1 = m * 20, (m + 1) * 20
    tau_m = torques[i0:i1]
    vn_m = rxs[i0 + 1:i1 + 1, v_start:v_start + n_act]
    pwr = np.maximum(np.abs(tau_m + slope * vn_m), np.abs(tau_m - slope * vn_m)) - tau_max
    idx = np.unravel_index(np.argmax(pwr), pwr.shape)
    jname = jnames[int(idx[1]) + 2]
    print(f"m={m} ts={t_scale[i0:i1].mean():.2f} pwr={pwr[idx]:6.2f}({jname}) tau={tau_m[idx]:.2f} vn={vn_m[idx]:.2f} tmax={tau_max[int(idx[1])]:.1f} vmax={vel_max[int(idx[1])]:.1f}")
    if pwr[idx] > 0:
        bad = np.where(pwr.max(0) > 0)[0]
        print("  all pwr>0:", [(jnames[int(j)+2], round(float(pwr[:, j].max()), 2)) for j in bad])
    print(f"  rob_end={np.round(rxs[i1,:7],3).tolist()} crate_end={np.round(cxs[i1,:7],3).tolist()}")
