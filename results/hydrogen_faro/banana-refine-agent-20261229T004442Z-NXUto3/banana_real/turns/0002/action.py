import os, json, pickle, inspect
import numpy as np
import lab, faro

def show(msg):
    print(msg)

# 1. lab.py
lab_src = inspect.getsource(lab).splitlines()
show(f"=== LAB.PY ({len(lab_src)} lines) ===")
for i, l in enumerate(lab_src, 1):
    if l.strip():
        show(f"{i:3d}: {l}")

# 2. faro files
fdir = os.path.dirname(faro.__file__)
py_files = []
for root, _, files in os.walk(fdir):
    for fn in sorted(files):
        if fn.endswith(".py"):
            py_files.append(os.path.relpath(os.path.join(root, fn), fdir))
show(f"=== FARO PY ({len(py_files)}) ===")
show(", ".join(py_files))

# 3. Inspect best_run.pkl vs to_run.pkl
with open("/lab/seed/best_run.pkl", "rb") as f:
    best = pickle.load(f)
with open("/lab/seed/to_run.pkl", "rb") as f:
    to_fin = pickle.load(f)

res = best["results"]
t_scale = res.get("t_scale")
step_ts = res.get("step_ts")
show(f"=== BEST_RUN SUMMARY (nodes_per_mode={best.get('nodes_per_mode')}) ===")
if t_scale is not None:
    ts_modes = [float(np.mean(t_scale[m*20:(m+1)*20])) for m in range(14)]
    show("t_scale mean/mode: " + " ".join(f"M{m}:{v:.3f}" for m, v in enumerate(ts_modes)))
    show(f"t_scale min={np.min(t_scale):.4f} max={np.max(t_scale):.4f} total_T={np.sum(step_ts) if step_ts is not None else '?'}")

torques = res.get("torques", {})
tlim = res.get("torque_limit", {})
show(f"torques keys={list(torques.keys())}, tlim keys={list(tlim.keys())}")
for k, tau in torques.items():
    lim = tlim.get(k)
    if lim is not None:
        ratio = np.abs(tau) / np.maximum(np.abs(lim), 1e-9)
        per_m = [float(np.max(ratio[m*20:(m+1)*20])) for m in range(14)]
        show(f"tau/lim[{k}] shape={tau.shape} max/mode: " + " ".join(f"M{m}:{v:.2f}" for m, v in enumerate(per_m)))

rob_ws = res.get("rob_Ws", {})
show(f"rob_Ws keys={list(rob_ws.keys())}")
for k, w in rob_ws.items():
    # w shape likely (N, 6) or similar
    per_m_max = [float(np.max(np.abs(w[m*20:(m+1)*20]))) for m in range(14)]
    show(f"rob_W[{k}] shape={w.shape} max_abs/mode: " + " ".join(f"M{m}:{v:.1f}" for m, v in enumerate(per_m_max)))

obj_ws = res.get("obj_Ws", {})
show(f"obj_Ws keys={list(obj_ws.keys())}")
for k, w in obj_ws.items():
    per_m_max = [float(np.max(np.abs(w[m*20:(m+1)*20]))) for m in range(14)]
    show(f"obj_W[{k}] shape={w.shape} max_abs/mode: " + " ".join(f"M{m}:{v:.1f}" for m, v in enumerate(per_m_max)))

# Check robot xyz and crate xyz at mode ends
rxs = res["robot_xs"]["robot"]
cxs = res["obj_xs"]["crate"]
show(f"robot_xs shape={rxs.shape}, crate_xs shape={cxs.shape}")
for m in range(14):
    idx = min((m+1)*20 - 1, len(rxs)-1)
    rxyz = np.round(rxs[idx, :3], 3).tolist()
    cxyz = np.round(cxs[idx, :3], 3).tolist()
    show(f"M{m:02d} end: rob_xyz={rxyz} crate_xyz={cxyz}")
