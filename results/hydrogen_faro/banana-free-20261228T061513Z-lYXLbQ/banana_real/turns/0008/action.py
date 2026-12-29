import inspect
import json
import os
import pickle
import numpy as np
import lab
import to_eval
from lab import *

print("=== LAB.PY (lines 1-165) ===")
lab_lines = inspect.getsource(lab).splitlines()
for i, line in enumerate(lab_lines[:165], 1):
    print(f"{i:3d}: {line}")

p_test = get_initial_mode()
walk(p_test, 2)
print("\n=== walk(p, 2) modes ===")
for m in range(len(p_test["left_sole"])):
    print(f"  m={m}: LS={p_test['left_sole'][m]} RS={p_test['right_sole'][m]}")

rob = task.scene.robots[task.robot_id]
print("\n=== ROBOT CFG ===")
print("tau_max:", np.round(rob.cfg.tau_max, 2))
print("vel_max:", np.round(rob.cfg.vel_max, 2))
print("patch_ees:", {k: np.round(v, 4).tolist() for k, v in rob.cfg.patch_ees.items()})

print("\n=== TO_EVAL CONFIG & FUNCS ===")
te_lines = inspect.getsource(to_eval).splitlines()
for i, line in enumerate(te_lines, 1):
    if any(k in line for k in ("TO_", "def _build_problem", "def _solve_problem", "def check(", "time_per_mode", "nodes_per_mode", "presolve")):
        print(f"{i:4d}: {line}")

h6 = "/history/0006/0000"
print("\n=== 0006/0000 TIMINGS & LOG TAIL ===")
with open(os.path.join(h6, "solver.time.json")) as f:
    print("solver.time.json:", f.read().strip())
with open(os.path.join(h6, "solver.log")) as f:
    slog = f.readlines()
print("solver.log lines:", len(slog))
print("".join(slog[-20:]))

print("\n=== 0006/0000 ALL VIOLATIONS BY MODE ===")
with open(os.path.join(h6, "to_run.pkl"), "rb") as f:
    to_data = pickle.load(f)
res = to_data["results"]
print("to_data keys:", list(to_data.keys()))
if "violations" in to_data:
    by_mode = {}
    for v in to_data["violations"]:
        m = v.get("mode", -1)
        key = (m, v.get("subject", ""), v.get("family", ""), v.get("raw", ""))
        by_mode[key] = max(by_mode.get(key, 0.0), float(v.get("value", 0.0)))
    for (m, subj, fam, raw), val in sorted(by_mode.items(), key=lambda kv: (-kv[1], kv[0][0])):
        if val > 0.01:
            print(f"  m={m:2d} {subj:10s} {fam:10s} max={val:8.4f} {raw}")
else:
    print("No violations key in to_data; checking report.json")

with open(os.path.join(h6, "plan.json")) as f:
    p6 = json.load(f)
print("\n=== 0006/0000 PLAN & WRENCH/TORQUE DIAGNOSTICS (modes 0-19) ===")
rxs = np.array(res["robot_xs"][task.robot_id])
cxs = np.array(res["obj_xs"]["crate"])
rob_Ws = {k: np.array(v) for k, v in res["rob_Ws"][task.robot_id].items()}
torques = np.array(res["torques"][task.robot_id]) if "torques" in res else None
t_scale = np.array(res["t_scale"]).reshape(-1) if "t_scale" in res else None
slope = rob.cfg.tau_max / rob.cfg.vel_max
nq = rob.nq

for m in range(len(p6["left_sole"])):
    i0, i1 = m * 20, (m + 1) * 20
    q_m = rxs[i0:i1+1, :nq]
    v_m = rxs[i0:i1+1, nq:]
    le_W = rob_Ws["left_ee"][i0:i1]
    re_W = rob_Ws["right_ee"][i0:i1]
    ls_W = rob_Ws["left_sole"][i0:i1]
    rs_W = rob_Ws["right_sole"][i0:i1]
    p_info = ""
    if torques is not None:
        tau_m = torques[i0:i1]
        vn_m = v_m[1:, 6:]
        pwr_viol = np.maximum(np.abs(tau_m + slope * vn_m), np.abs(tau_m - slope * vn_m)) - rob.cfg.tau_max
        jmax = int(np.unravel_index(np.argmax(pwr_viol), pwr_viol.shape)[1])
        p_info = f"maxPwrViol={pwr_viol.max():6.2f}(j={jmax},tau={tau_m[np.unravel_index(np.argmax(pwr_viol), pwr_viol.shape)]:.1f},v={vn_m[np.unravel_index(np.argmax(pwr_viol), pwr_viol.shape)]:.2f})"
    dt_m = float(np.mean(t_scale[i0:i1])) if t_scale is not None else 1.0
    print(f"m={m:2d} LS={str(p6['left_sole'][m]):7s} RS={str(p6['right_sole'][m]):7s} LE={str(p6['left_ee'][m]):7s} RE={str(p6['right_ee'][m]):7s} C={str(p6['crate'][m]):9s} ts={dt_m:.2f} | max|LE_W|={np.max(np.abs(le_W)):5.1f} max|RE_W|={np.max(np.abs(re_W)):5.1f} {p_info}")
