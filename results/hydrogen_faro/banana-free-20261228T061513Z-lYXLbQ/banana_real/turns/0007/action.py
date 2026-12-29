import os
import json
import pickle
import inspect
import numpy as np
import to_eval
import trajectory_check
import faro
from lab import *

print("=== /history/0006/0000 files ===")
h6 = "/history/0006/0000"
for fn in sorted(os.listdir(h6)):
    fp = os.path.join(h6, fn)
    if os.path.isfile(fp):
        print(f"  {fn:24s} {os.path.getsize(fp):10d} bytes")

print("\n=== report.json ===")
with open(os.path.join(h6, "report.json")) as f:
    print(f.read())

print("\n=== solver.log tail ===")
with open(os.path.join(h6, "solver.log")) as f:
    lines = f.readlines()
print(f"solver.log total lines: {len(lines)}")
print("".join(lines[:40]))
print("...")
print("".join(lines[-60:]))

print("\n=== to_run.pkl inspection ===")
with open(os.path.join(h6, "to_run.pkl"), "rb") as f:
    to_data = pickle.load(f)
print("to_data keys:", list(to_data.keys()))
res = to_data["results"]
print("results keys:", list(res.keys()))
rxs = np.array(res["robot_xs"][task.robot_id])
cxs = np.array(res["obj_xs"]["crate"])
print("rxs shape:", rxs.shape, "cxs shape:", cxs.shape)
if "t_scale" in res:
    print("t_scale:", np.round(np.array(res["t_scale"]).reshape(-1), 3))
for m in range(20):
    i0 = m * 20
    print(f"  mode {m:2d} (node {i0:3d}): rob={np.round(rxs[i0,:3],3)} crate={np.round(cxs[i0,:3],3)}")
print(f"  end     (node {len(rxs)-1:3d}): rob={np.round(rxs[-1,:3],3)} crate={np.round(cxs[-1,:3],3)}")

# Check plan.json from 0006/0000
with open(os.path.join(h6, "plan.json")) as f:
    p6 = json.load(f)
print("\n=== plan.json ===")
for m in range(len(p6["left_sole"])):
    print(f"  plan[{m:2d}]: LS={p6['left_sole'][m]} RS={p6['right_sole'][m]} LE={p6['left_ee'][m]} RE={p6['right_ee'][m]} C={p6['crate'][m]}")

# Inspect to_eval.py (lines 1-180 and 300-end)
print("\n=== TO_EVAL lines 1-180 ===")
te_lines = inspect.getsource(to_eval).splitlines()
for i in range(0, min(180, len(te_lines))):
    print(f"{i+1:3d}: {te_lines[i]}")

print("\n=== TO_EVAL lines 300-end ===")
for i in range(290, len(te_lines)):
    print(f"{i+1:3d}: {te_lines[i]}")

# Find FARO files defining Power_limit and ctrl_ineqs
faro_dir = os.path.dirname(faro.__file__)
print("\n=== FARO Power_limit / ctrl_ineqs search ===")
for root, _, files in os.walk(faro_dir):
    for fn in sorted(files):
        if fn.endswith(".py"):
            fp = os.path.join(root, fn)
            with open(fp) as f:
                txt = f.read()
            if "Power_limit" in txt or "ctrl_ineqs" in txt:
                print(f"File: {fp}")
                for idx, line in enumerate(txt.splitlines(), 1):
                    if any(k in line for k in ("Power_limit", "ctrl_ineqs", "mu", "friction", "power", "effort")):
                        print(f"  {idx:4d}: {line}")

# Check where acados build artifacts live
print("\n=== Acados build dirs ===")
for d in ["/tmp", "/lab", os.path.expanduser("~")]:
    if os.path.exists(d):
        hits = [x for x in os.listdir(d) if "acados" in x.lower() or "faro" in x.lower() or "build" in x.lower() or "c_generated" in x.lower()]
        if hits:
            print(d, hits[:20])
