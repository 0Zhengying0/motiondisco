import json
import os
import pickle
import numpy as np
import faro
import to_eval
from lab import *

rob = task.scene.robots[task.robot_id]
print(f"ROB: nq={rob.nq} nv={rob.nv} nu={rob.nu}")
print("names:", list(rob.pin_model.names))
print("tau_max:", np.round(rob.tau_max, 2).tolist())
print("vel_max:", np.round(rob.vel_max, 2).tolist())
print("patch_ees:", {k: np.round(v, 4).tolist() for k, v in rob.patch_ees.items()})

print("\n=== ROB_CONSTR_FACTORY & TO.PY POWER/CTRL ===")
rcf_py = os.path.join(os.path.dirname(faro.__file__), "ocp", "moto_contact", "rob_constr_factory.py")
with open(rcf_py) as f:
    for idx, line in enumerate(f.read().splitlines(), 1):
        if 70 <= idx <= 165:
            print(f"rcf:{idx:3d}: {line}")

to_py = os.path.join(os.path.dirname(faro.__file__), "ocp", "formulation", "to.py")
with open(to_py) as f:
    for idx, line in enumerate(f.read().splitlines(), 1):
        if 425 <= idx <= 515:
            print(f"to:{idx:3d}: {line}")

print("\n=== TO_EVAL SETTINGS ===")
with open(to_eval.__file__) as f:
    te_lines = f.read().splitlines()
for idx, line in enumerate(te_lines[:120], 1):
    if line.strip() and not line.strip().startswith("#"):
        if any(k in line for k in ("=", "TO_", "MAX", "TOL", "WEIGHT", "PRESOLVE", "WARM")):
            print(f"te:{idx:3d}: {line}")

h6 = "/history/0006/0000"
with open(os.path.join(h6, "plan.json")) as f:
    p6 = json.load(f)
with open(os.path.join(h6, "ik_run.pkl"), "rb") as f:
    ik6 = pickle.load(f)["results"]
with open(os.path.join(h6, "to_run.pkl"), "rb") as f:
    to6_data = pickle.load(f)
res = to6_data["results"]

rxs = np.array(res["robot_xs"][task.robot_id])
cxs = np.array(res["obj_xs"]["crate"])
k_rxs = np.array(ik6["robot_xs"][task.robot_id])
k_cxs = np.array(ik6["obj_xs"]["crate"])
torques = np.array(res["torques"][task.robot_id])
t_scale = np.array(res["t_scale"]).reshape(-1)
rob_Ws = {k: np.array(v) for k, v in res["rob_Ws"][task.robot_id].items()}
print(f"\nSHAPES: rxs={rxs.shape} cxs={cxs.shape} torques={torques.shape} t_scale={t_scale.shape}")
print(f"best_iterate type={type(res.get('best_iterate')).__name__} keys={list(res['best_iterate'].keys()) if isinstance(res.get('best_iterate'), dict) else None}")

tau_max = np.array(rob.tau_max)
vel_max = np.array(rob.vel_max)
slope = tau_max / vel_max
n_act = len(tau_max)
# Pinocchio velocity: nv = 6 + n_act? Check rxs[:, rob.nq:] width
v_width = rxs.shape[1] - rob.nq
print(f"n_act={n_act}, v_width={v_width}, rob.nv={rob.nv}")

print("\n=== 0006/0000 MODE SUMMARY (KSO vs TO) ===")
for m in range(len(p6["left_sole"])):
    i0, i1 = m * 20, (m + 1) * 20
    # KSO has 1 sample per mode (+1?)
    km = min(m + 1, len(k_rxs) - 1)
    ts = float(np.mean(t_scale[i0:i1]))
    tau_m = torques[i0:i1]
    # Joint velocities are last n_act of v (rob.nq + 6 : rob.nq + rob.nv)
    vn_m = rxs[i0 + 1:i1 + 1, rob.nq + 6:rob.nq + 6 + n_act]
    pwr = np.maximum(np.abs(tau_m + slope * vn_m), np.abs(tau_m - slope * vn_m)) - tau_max
    idx = np.unravel_index(np.argmax(pwr), pwr.shape)
    jname = rob.pin_model.names[idx[1] + 2] if idx[1] + 2 < len(rob.pin_model.names) else str(idx[1])
    le_W = rob_Ws["left_ee"][i0:i1]
    re_W = rob_Ws["right_ee"][i0:i1]
    # Normal/tangential wrench check in world or local? Print max |W|
    print(
        f"m={m:2d} LS={str(p6['left_sole'][m]):6s} RS={str(p6['right_sole'][m]):6s} "
        f"LE={str(p6['left_ee'][m]):6s} RE={str(p6['right_ee'][m]):6s} C={str(p6['crate'][m]):8s} "
        f"ts={ts:.2f} | K_rob={np.round(k_rxs[km,:3],2)} T_rob={np.round(rxs[i1,:3],2)} "
        f"K_C={np.round(k_cxs[km,:3],2)} T_C={np.round(cxs[i1,:3],2)} | "
        f"W_LE={np.max(np.abs(le_W)):5.1f} W_RE={np.max(np.abs(re_W)):5.1f} "
        f"pwr={pwr[idx]:5.2f}({jname})"
    )

print("\n=== 0006/0000 SOLVER LOG TAIL ===")
with open(os.path.join(h6, "solver.log")) as f:
    slog = [l.rstrip() for l in f.readlines()]
for l in slog[-20:]:
    print(l)
