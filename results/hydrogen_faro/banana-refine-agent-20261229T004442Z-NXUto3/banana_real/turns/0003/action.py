import os, json, pickle, inspect
import numpy as np
import lab, faro

def show(s=""):
    print(s, flush=True)

# 1. Inspect helper modules imported by lab.py
for mod_name in ["to_eval", "route_reuse", "ik_eval", "_task_loader", "env"]:
    try:
        mod = __import__(mod_name)
        src = inspect.getsource(mod)
        show(f"=== {mod_name}.py ({len(src.splitlines())} lines) ===")
        for i, l in enumerate(src.splitlines(), 1):
            show(f"{i:3d}: {l}")
    except Exception as e:
        show(f"=== {mod_name} ERR: {e} ===")

# 2. Inspect best_run.pkl and to_run.pkl wrenches and stats
for fn in ["best_run.pkl", "to_run.pkl"]:
    show(f"\n=== {fn} DETAILS ===")
    try:
        with open(f"/lab/seed/{fn}", "rb") as f:
            d = pickle.load(f)
        res = d["results"]
        for k in ["to_cost", "to_converged", "to_iterate"]:
            if k in d:
                show(f"  {k}={d[k]}")
        if "best_iterate" in res:
            bi = res["best_iterate"]
            show(f"  best_iterate keys={list(bi.keys()) if isinstance(bi, dict) else type(bi)}")
            if isinstance(bi, dict):
                for bk, bv in bi.items():
                    if not isinstance(bv, (dict, np.ndarray, list)):
                        show(f"    bi[{bk}]={bv}")
        t_scale = res.get("t_scale")
        if t_scale is not None:
            ts_m = [float(np.mean(t_scale[m*20:(m+1)*20])) for m in range(14)]
            show("  t_scale mean/mode: " + " ".join(f"M{m}:{v:.3f}" for m, v in enumerate(ts_m)))
            show(f"  t_scale min={np.min(t_scale):.4f} max={np.max(t_scale):.4f}")
        for grp in ["rob_Ws", "obj_Ws"]:
            g = res.get(grp, {})
            for body, chdict in g.items():
                show(f"  {grp}[{body}] keys={list(chdict.keys())}")
                for ch, arr in chdict.items():
                    arr = np.asarray(arr)
                    # Check shape (N, 6) or (N, ...)
                    per_m = []
                    for m in range(14):
                        sl = arr[m*20:(m+1)*20]
                        mx = float(np.max(np.abs(sl))) if sl.size else 0.0
                        # also check component 2 (Fz) if 6D
                        if sl.ndim == 2 and sl.shape[1] >= 3:
                            fz_min = float(np.min(sl[:, 2]))
                            fz_max = float(np.max(sl[:, 2]))
                            ft_max = float(np.max(np.hypot(sl[:, 0], sl[:, 1])))
                            per_m.append(f"M{m}:fz[{fz_min:.1f},{fz_max:.1f}]ft={ft_max:.1f}")
                        else:
                            per_m.append(f"M{m}:{mx:.1f}")
                    show(f"    {ch} shape={arr.shape}: " + " ".join(per_m))
        # Check robot & crate endpoints
        rxs = res["robot_xs"]["robot"]
        cxs = res["obj_xs"]["crate"]
        show(f"  final robot xyz={np.round(rxs[-1, :3], 4).tolist()}, crate xyz={np.round(cxs[-1, :3], 4).tolist()}")
    except Exception as e:
        show(f"  ERR inspecting {fn}: {e}")

# 3. Inspect key FARO TO files for weights, bounds, solver options, diagnostics
fdir = os.path.dirname(faro.__file__)
targets = [
    "tasks/to_task.py",
    "evaluators/to.py",
    "cost/state_ctrl_cost.py",
    "ocp/formulation/to.py",
    "ocp/moto_contact/force_constr_funcs.py",
    "solvers/moto.py",
    "tasks/_diagnostics.py",
]
dump_lines = []
for rel in targets:
    p = os.path.join(fdir, rel)
    dump_lines.append(f"\n==================== {rel} ====================")
    try:
        with open(p) as f:
            txt = f.read()
        for i, l in enumerate(txt.splitlines(), 1):
            dump_lines.append(f"{i:4d}: {l}")
    except Exception as e:
        dump_lines.append(f"ERR: {e}")

with open("/lab/turn3_faro.txt", "w") as f:
    f.write("\n".join(dump_lines))
show(f"\nSaved {len(dump_lines)} lines to /lab/turn3_faro.txt")

# Print concise excerpts of to_task.py, cost/state_ctrl_cost.py, and solvers/moto.py
for rel in ["tasks/to_task.py", "cost/state_ctrl_cost.py", "evaluators/to.py"]:
    p = os.path.join(fdir, rel)
    show(f"\n=== EXCERPT {rel} ===")
    try:
        with open(p) as f:
            ls = f.read().splitlines()
        for i, l in enumerate(ls[:220], 1):
            show(f"{i:3d}: {l}")
        if len(ls) > 220:
            show(f"... ({len(ls)-220} more lines in /lab/turn3_faro.txt)")
    except Exception as e:
        show(f"ERR: {e}")
