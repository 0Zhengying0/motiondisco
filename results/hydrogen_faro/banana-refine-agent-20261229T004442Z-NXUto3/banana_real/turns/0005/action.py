import os, json, pickle, inspect, traceback
import numpy as np
import faro, lab, to_eval, route_reuse

def show(s=""):
    print(s, flush=True)

# 1. Seed JSONs
with open("/lab/seed/plan.json") as f:
    plan = json.load(f)
with open("/lab/seed/request.json") as f:
    req = json.load(f)
with open("/lab/seed/report.json") as f:
    rep = json.load(f)

show("=== SEED PLAN (14 modes) ===")
chs = list(plan.keys())
n_m = len(plan[chs[0]])
for m in range(n_m):
    row = " | ".join(f"{c}:{plan[c][m]}" for c in chs)
    show(f"M{m:02d}: {row}")

show("\n=== REQUEST & REPORT ===")
show("req: " + json.dumps({k: v for k, v in req.items() if k != "plan"}))
rep_short = {k: v for k, v in rep.items() if not isinstance(v, (dict, list)) or len(str(v)) < 300}
show("rep_scalars: " + json.dumps(rep_short))
for k, v in rep.items():
    if k not in rep_short:
        show(f"rep[{k}]: {str(v)[:400]}")

# 2. Compact source of to_eval.py and route_reuse.py
for mod in (to_eval, route_reuse):
    lines = [l for l in inspect.getsource(mod).splitlines() if l.strip() and not l.strip().startswith("#")]
    show(f"\n=== {mod.__name__}.py ({len(lines)} code lines) ===")
    for i, l in enumerate(lines, 1):
        show(f"{i:3d}: {l}")

# 3. Compact force_constr_funcs.py and ocp/formulation/to.py
fdir = os.path.dirname(faro.__file__)
for rel in ("ocp/moto_contact/force_constr_funcs.py", "ocp/formulation/to.py"):
    with open(os.path.join(fdir, rel)) as f:
        lines = [l for l in f.read().splitlines() if l.strip() and not l.strip().startswith("#")]
    show(f"\n=== {rel} ({len(lines)} code lines) ===")
    for l in lines[:90]:
        show("  " + l)
    if len(lines) > 90:
        show(f"  ... ({len(lines)-90} more lines)")

# 4. Seed pkls wrenches & best_iterate
show("\n=== SEED PKLS WRENCHES ===")
for fn in ("best_run.pkl", "to_run.pkl"):
    with open(f"/lab/seed/{fn}", "rb") as f:
        d = pickle.load(f)
    res = d["results"]
    bi = res.get("best_iterate")
    bi_info = {k: v for k, v in bi.items() if not isinstance(v, (dict, np.ndarray, list))} if isinstance(bi, dict) else bi
    show(f"{fn}: keys={list(res.keys())}, best_iterate={bi_info}")
    for grp in ("rob_Ws", "obj_Ws"):
        for body, cdict in res.get(grp, {}).items():
            for ch, arr in cdict.items():
                arr = np.asarray(arr)
                if not np.any(np.abs(arr) > 1e-6):
                    continue
                parts = []
                for m in range(n_m):
                    sl = arr[m*20:(m+1)*20]
                    if np.any(np.abs(sl) > 1e-6):
                        n0 = float(np.max(np.linalg.norm(sl[:, :3], axis=1)))
                        n1 = float(np.max(np.linalg.norm(sl[:, 3:6], axis=1)))
                        z0 = (float(np.min(sl[:, 2])), float(np.max(sl[:, 2])))
                        z1 = (float(np.min(sl[:, 5])), float(np.max(sl[:, 5])))
                        parts.append(f"M{m}:c0={n0:.1f}(z:{z0[0]:.1f}/{z0[1]:.1f}),c1={n1:.1f}(z:{z1[0]:.1f}/{z1[1]:.1f})")
                show(f"  {grp}[{body}][{ch}] {arr.shape}: " + " | ".join(parts))

# 5. Evaluate exact constraint violations of best_run.pkl in FARO ToTask
show("\n=== EXACT VIOLATIONS OF best_run.pkl ===")
try:
    with open("/lab/seed/best_run.pkl", "rb") as f:
        best_res = pickle.load(f)["results"]
    prob = to_eval._build_problem(lab.hard, plan, nodes_per_mode=20, time_per_mode=1.0, presolve=0)
    guess = route_reuse.to_guess(prob, (best_res, ([0, prob.num_modes], [0, prob.num_modes])))
    show(f"prob type={type(prob).__name__}, guess type={type(guess).__name__}, guess keys={list(guess.keys()) if isinstance(guess, dict) else 'n/a'}")
    if hasattr(prob, "moto_wrap") and isinstance(guess, dict) and "x0" in guess:
        prob.moto_wrap.set_warm_start(prob.sqp_coll, guess["x0"], guess["u0"])
    elif hasattr(prob, "set_warm_start") and isinstance(guess, dict):
        prob.set_warm_start(guess)
    prob.resolve_collisions(best_res["robot_xs"], best_res["obj_xs"])
    show(f"max_vio={prob.max_constraint_violation():.6f}, sum_vio={prob.sum_constraint_violations():.6f}")
    prob.print_top_n_constr_vio(30)
except Exception:
    traceback.print_exc()
