import os, pickle, inspect
import numpy as np
import faro, to_eval, route_reuse

def show(s=""):
    print(s, flush=True)

# 1. Print to_eval.py and route_reuse.py in full
for mod in (to_eval, route_reuse):
    src = inspect.getsource(mod).splitlines()
    show(f"=== {mod.__name__}.py ({len(src)} lines) ===")
    for i, l in enumerate(src, 1):
        show(f"{i:3d}: {l}")

# 2. Print force_constr_funcs.py, ocp/formulation/to.py, tasks/_diagnostics.py (compact)
fdir = os.path.dirname(faro.__file__)
for rel, limit in [
    ("ocp/moto_contact/force_constr_funcs.py", 250),
    ("ocp/formulation/to.py", 200),
    ("tasks/_diagnostics.py", 180),
]:
    p = os.path.join(fdir, rel)
    with open(p) as f:
        ls = f.read().splitlines()
    show(f"\n=== {rel} ({len(ls)} lines) ===")
    for i, l in enumerate(ls[:limit], 1):
        if l.strip():
            show(f"{i:3d}: {l}")

# 3. Inspect key signatures/sections in tasks/to_task.py and solvers/moto.py
for rel in ("tasks/to_task.py", "solvers/moto.py"):
    p = os.path.join(fdir, rel)
    with open(p) as f:
        ls = f.read().splitlines()
    show(f"\n=== {rel} ({len(ls)} lines) key lines ===")
    for i, l in enumerate(ls, 1):
        s = l.strip()
        if any(k in s for k in ("def ", "class ", "weight", "t_scale", "goal", "terminal", "warm", "rescue", "best_iterate", "presolve", "tol", "max_iter", "status")):
            show(f"{i:3d}: {l}")

# 4. Compare ik_run.pkl, best_run.pkl, to_run.pkl
show("\n=== SEED PKLS SUMMARY ===")
for fn in ("ik_run.pkl", "best_run.pkl", "to_run.pkl"):
    with open(f"/lab/seed/{fn}", "rb") as f:
        d = pickle.load(f)
    res = d["results"]
    rxs = res["robot_xs"]["robot"]
    cxs = res["obj_xs"]["crate"]
    show(f"{fn}: rob_end={np.round(rxs[-1,:3],4).tolist()} crate_end={np.round(cxs[-1,:3],4).tolist()}")
    if fn == "best_run.pkl":
        for ch, arr in res["rob_Ws"].items():
            arr = np.asarray(arr)
            parts = []
            for m in range(14):
                sl = arr[m*20:(m+1)*20]
                if not np.any(np.abs(sl) > 1e-6):
                    continue
                n0 = float(np.max(np.linalg.norm(sl[:,:3], axis=1)))
                n1 = float(np.max(np.linalg.norm(sl[:,3:6], axis=1)))
                z0 = (float(np.min(sl[:,2])), float(np.max(sl[:,2])))
                z1 = (float(np.min(sl[:,5])), float(np.max(sl[:,5])))
                parts.append(f"M{m}:n0={n0:.1f},z0={z0[0]:.1f}/{z0[1]:.1f},n1={n1:.1f},z1={z1[0]:.1f}/{z1[1]:.1f}")
            show(f"  rob_W[{ch}] shape={arr.shape}: " + " | ".join(parts))
        for body, cdict in res["obj_Ws"].items():
            for ch, arr in cdict.items():
                arr = np.asarray(arr)
                parts = []
                for m in range(14):
                    sl = arr[m*20:(m+1)*20]
                    if not np.any(np.abs(sl) > 1e-6):
                        continue
                    n0 = float(np.max(np.linalg.norm(sl[:,:3], axis=1)))
                    n1 = float(np.max(np.linalg.norm(sl[:,3:6], axis=1)))
                    z0 = (float(np.min(sl[:,2])), float(np.max(sl[:,2])))
                    z1 = (float(np.min(sl[:,5])), float(np.max(sl[:,5])))
                    parts.append(f"M{m}:n0={n0:.1f},z0={z0[0]:.1f}/{z0[1]:.1f},n1={n1:.1f},z1={z1[0]:.1f}/{z1[1]:.1f}")
                show(f"  obj_W[{body}][{ch}] shape={arr.shape}: " + " | ".join(parts))
