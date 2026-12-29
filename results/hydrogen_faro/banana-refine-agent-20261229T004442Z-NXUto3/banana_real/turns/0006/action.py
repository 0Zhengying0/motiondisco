import json, pickle, inspect, traceback
import numpy as np
import lab, to_eval, route_reuse

def show(s=""):
    print(s, flush=True)

with open("/lab/seed/plan.json") as f:
    plan = json.load(f)
with open("/lab/seed/request.json") as f:
    req = json.load(f)
with open("/lab/seed/report.json") as f:
    rep = json.load(f)
with open("/lab/seed/ik_run.pkl", "rb") as f:
    ik_d = pickle.load(f)
with open("/lab/seed/best_run.pkl", "rb") as f:
    best_d = pickle.load(f)
with open("/lab/seed/to_run.pkl", "rb") as f:
    to_d = pickle.load(f)

ik_res = ik_d["results"]
best_res = best_d["results"]
to_res = to_d["results"]

# Save full sources for reference if needed
with open("/lab/t6_sources.txt", "w") as f:
    for mod in (lab, to_eval, route_reuse):
        f.write(f"=== {mod.__name__} ===\n")
        f.write(inspect.getsource(mod) + "\n\n")

show("=== 1. SEED PLAN & REPORT ===")
chs = list(plan.keys())
n_m = len(plan[chs[0]])
for m in range(n_m):
    show(f"M{m:02d}: " + " | ".join(f"{c}={plan[c][m]}" for c in chs))
show("req(no plan): " + json.dumps({k: v for k, v in req.items() if k != "plan"}))
show("rep keys: " + str(list(rep.keys())))
for k, v in rep.items():
    s = json.dumps(v) if isinstance(v, (dict, list)) else str(v)
    show(f"  rep.{k}: {s[:220]}")

show("\n=== 2. LAB.PY & TO_EVAL SIGNATURES ===")
for fn in (lab.submit, lab.optimize, lab.probe, to_eval.run_to if hasattr(to_eval, "run_to") else to_eval._build_problem):
    try:
        show(f"{fn.__module__}.{fn.__name__}{inspect.signature(fn)}")
    except Exception as e:
        show(f"sig err: {e}")
show("to_eval funcs: " + str([n for n, o in inspect.getmembers(to_eval, inspect.isfunction)]))
show("route_reuse funcs: " + str([n for n, o in inspect.getmembers(route_reuse, inspect.isfunction)]))

# Check how seconds and weights work in to_eval
to_src = inspect.getsource(to_eval)
for line in to_src.splitlines():
    if any(k in line for k in ("def ", "seconds", "time_per_mode", "weight", "warm", "presolve", "hard_to", "terminal_goal")):
        show("  [to_eval] " + line.rstrip())

show("\n=== 3. BEST_RUN PER-MODE STATS ===")
try:
    ts = np.asarray(best_res["t_scale"], dtype=float).reshape(-1)
    step_ts = np.asarray(best_res["step_ts"], dtype=float).reshape(-1)
    torq = np.asarray(best_res["torques"], dtype=float)
    tlim = np.asarray(best_res["torque_limit"], dtype=float)
    rxs = np.asarray(best_res["robot_xs"]["robot"], dtype=float)
    cxs = np.asarray(best_res["obj_xs"]["crate"], dtype=float)
    npm = len(ts) // n_m
    show(f"npm={npm}, torques={torq.shape}, tlim={tlim.shape}, rob={rxs.shape}, crate={cxs.shape}")
    for m in range(n_m):
        sl = slice(m * npm, (m + 1) * npm)
        dur = float(np.sum(step_ts[sl]))
        ts_m = float(np.mean(ts[sl]))
        tratio = float(np.max(np.abs(torq[sl]) / np.maximum(tlim[None, :], 1e-6)))
        rend = np.round(rxs[min((m + 1) * npm, len(rxs) - 1), :3], 3).tolist()
        cend = np.round(cxs[min((m + 1) * npm, len(cxs) - 1), :3], 3).tolist()
        show(f"M{m:02d}: dur={dur:.2f}s ts={ts_m:.2f} max|tau|/lim={tratio:.2f} rob_end={rend} crate_end={cend}")
    ow = best_res.get("obj_Ws", {})
    for body, val in ow.items():
        arr = np.asarray(val)
        show(f"obj_Ws[{body}] shape={arr.shape} max={np.max(np.abs(arr)):.2f}")
except Exception:
    traceback.print_exc()

show("\n=== 4. EXACT FARO CONSTRAINTS ON best_run.pkl ===")
try:
    prob = to_eval._build_problem(lab.hard, plan, nodes_per_mode=20, time_per_mode=1.0, presolve=0)
    guess = route_reuse.to_guess(prob, (best_res, ([0, prob.num_modes], [0, prob.num_modes])))
    if isinstance(guess, dict) and "x0" in guess:
        prob.moto_wrap.set_warm_start(prob.sqp_coll, guess["x0"], guess["u0"])
    else:
        prob.moto_wrap.set_warm_start(prob.sqp_coll, best_res["x0_dict"], best_res["u0_dict"])
    prob.resolve_collisions(best_res["robot_xs"], best_res["obj_xs"])
    vios = prob.moto_wrap.filtered_constraint_violations(prob.sqp_coll, tol=1e-4)
    show(f"max_vio={prob.max_constraint_violation():.6f}, sum_vio={prob.sum_constraint_violations():.6f}, n_vio(>1e-4)={len(vios)}")
    by_key = {}
    for v in vios:
        node = v.get("node", -1)
        m = node // 20 if isinstance(node, int) and node >= 0 else -1
        k = (m, str(v.get("name", "?")))
        val = float(v.get("violation", 0.0))
        if k not in by_key or val > by_key[k][0]:
            by_key[k] = (val, node, v.get("kind", ""))
    top = sorted(by_key.items(), key=lambda kv: -kv[1][0])[:30]
    for (m, name), (val, node, kind) in top:
        show(f"  M{m:02d} (node {node:3d}) [{kind}] {name}: {val:.5f}")
except Exception:
    traceback.print_exc()

show("\n=== 5. QUEUING TARGETED WARM-STARTED SUBMISSIONS ===")
cands = [
    ("v_1.5s_soft", dict(kso=ik_res, to=best_res, warm="velocities", seconds=1.5, presolve=0, iterations=900, hard_to=False)),
    ("c_1.5s_hard", dict(kso=ik_res, to=best_res, warm="contacts",   seconds=1.5, presolve=0, iterations=900, hard_to=True)),
    ("v_2.0s_soft", dict(kso=ik_res, to=best_res, warm="velocities", seconds=2.0, presolve=0, iterations=900, hard_to=False)),
    ("p_1.5s_p15",  dict(kso=ik_res, to=best_res, warm="pose",       seconds=1.5, presolve=15, iterations=900, hard_to=False)),
]
for label, kw in cands:
    try:
        lab.submit(plan, **kw)
        show(f"Submitted {label}: warm={kw['warm']} sec={kw['seconds']} pre={kw['presolve']} it={kw['iterations']} hard_to={kw['hard_to']}")
    except Exception as e:
        show(f"Submit failed {label}: {e}")
