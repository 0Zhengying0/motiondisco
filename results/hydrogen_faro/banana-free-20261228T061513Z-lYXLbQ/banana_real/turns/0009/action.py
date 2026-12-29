import inspect
import json
import os
import pickle
import numpy as np
import env
import faro
import ik_eval
import to_eval
import trajectory_check
from lab import *

rob = task.scene.robots[task.robot_id]
print("=== ROBOT CONFIG ===")
print("attrs:", [a for a in dir(rob) if not a.startswith("_")])
for attr in ("nq", "nv", "nu", "tau_max", "vel_max", "q_min", "q_max", "joint_names"):
    if hasattr(rob, attr):
        val = getattr(rob, attr)
        print(f"  {attr}: {np.round(val, 3).tolist() if isinstance(val, np.ndarray) else val}")
if hasattr(rob, "pin_model"):
    print("  pin_model names:", list(rob.pin_model.names))
if hasattr(rob, "patch_ees"):
    print("  patch_ees:", {k: np.round(v, 4).tolist() for k, v in rob.patch_ees.items()})

print("\n=== ENV.PY ===")
print(inspect.getsource(env))

print("\n=== TRAJECTORY_CHECK.PY ===")
tc_lines = inspect.getsource(trajectory_check).splitlines()
print(f"total lines: {len(tc_lines)}")
for i, line in enumerate(tc_lines[:220], 1):
    print(f"{i:3d}: {line}")

print("\n=== TO_EVAL.PY (lines 1-240) ===")
te_lines = inspect.getsource(to_eval).splitlines()
print(f"total lines: {len(te_lines)}")
for i, line in enumerate(te_lines[:240], 1):
    print(f"{i:3d}: {line}")

print("\n=== FARO to.py lines 420-535 ===")
to_py = os.path.join(os.path.dirname(faro.__file__), "ocp", "formulation", "to.py")
with open(to_py) as f:
    for idx, line in enumerate(f.read().splitlines(), 1):
        if 420 <= idx <= 535:
            print(f"{idx:4d}: {line}")

h6 = "/history/0006/0000"
print("\n=== 0006/0000 FILES & LOGS ===")
for fn in ("solver.time.json", "kso_metrics.json", "feedback.json"):
    fp = os.path.join(h6, fn)
    if os.path.exists(fp):
        print(f"--- {fn} ---")
        with open(fp) as f:
            print(f.read()[:2500])

with open(os.path.join(h6, "solver.log")) as f:
    slog = f.readlines()
print(f"solver.log lines: {len(slog)}")
print("".join(slog[:25]))
print("...")
print("".join(slog[-25:]))

with open(os.path.join(h6, "plan.json")) as f:
    p6 = json.load(f)
plan6 = {k: [tuple(x) for x in v] for k, v in p6.items()}

with open(os.path.join(h6, "to_run.pkl"), "rb") as f:
    to_data = pickle.load(f)
res = to_data["results"]
print("\n=== 0006/0000 TO TRAJECTORY & MODE BREAKDOWN ===")
print("results keys:", list(res.keys()))

try:
    t_scale = np.array(res["t_scale"]).reshape(-1) if "t_scale" in res else None
    rxs = np.array(res["robot_xs"][task.robot_id])
    cxs = np.array(res["obj_xs"]["crate"])
    rob_Ws = {k: np.array(v) for k, v in res["rob_Ws"][task.robot_id].items()}
    tau_max = np.array(rob.tau_max)
    vel_max = np.array(rob.vel_max)
    slope = tau_max / vel_max
    torques = np.array(res["torques"][task.robot_id]) if "torques" in res else None
    for m in range(len(p6["left_sole"])):
        i0, i1 = m * 20, (m + 1) * 20
        v_m = rxs[i0:i1 + 1, rob.nq:]
        ts = float(np.mean(t_scale[i0:i1])) if t_scale is not None else 1.0
        le_max = float(np.max(np.abs(rob_Ws["left_ee"][i0:i1])))
        re_max = float(np.max(np.abs(rob_Ws["right_ee"][i0:i1])))
        ls_max = float(np.max(np.abs(rob_Ws["left_sole"][i0:i1])))
        rs_max = float(np.max(np.abs(rob_Ws["right_sole"][i0:i1])))
        p_str = ""
        if torques is not None:
            tau_m = torques[i0:i1]
            vn_m = v_m[1:, 6:]
            pwr = np.maximum(np.abs(tau_m + slope * vn_m), np.abs(tau_m - slope * vn_m)) - tau_max
            idx = np.unravel_index(np.argmax(pwr), pwr.shape)
            p_str = f"pwr={pwr[idx]:6.2f}(j={idx[1]:2d},tau={tau_m[idx]:6.1f},v={vn_m[idx]:5.2f})"
        print(
            f"m={m:2d} LS={str(p6['left_sole'][m]):7s} RS={str(p6['right_sole'][m]):7s} "
            f"LE={str(p6['left_ee'][m]):7s} RE={str(p6['right_ee'][m]):7s} C={str(p6['crate'][m]):9s} "
            f"ts={ts:.2f} | rob={np.round(rxs[i1, :3], 2)} crate={np.round(cxs[i1, :3], 2)} | "
            f"W(LE={le_max:5.1f},RE={re_max:5.1f},LS={ls_max:5.1f},RS={rs_max:5.1f}) {p_str}"
        )
except Exception as e:
    print("mode breakdown error:", type(e).__name__, e)

print("\n=== 0006/0000 TRAJECTORY_CHECK ===")
try:
    tchk = trajectory_check.check(hard, plan6, res, 20)
    print(json.dumps(tchk, indent=2, default=encode)[:4000])
except Exception as e:
    print("trajectory_check error:", type(e).__name__, e)
