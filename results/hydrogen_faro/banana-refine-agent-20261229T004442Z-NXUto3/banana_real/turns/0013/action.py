import inspect, json, os, pickle, traceback
import numpy as np
import lab, to_eval, to_segments
import faro.ocp.moto_contact.force_constr_funcs as fcf

def to_tuples(obj):
    if isinstance(obj, list):
        return tuple(to_tuples(x) for x in obj)
    if isinstance(obj, dict):
        return {k: [to_tuples(m) for m in v] for k, v in obj.items()}
    return obj

out = []
full = []

def log(s):
    out.append(str(s))
    full.append(str(s))

# 1. Seed plan, request, report
with open("/lab/seed/plan.json") as f:
    plan = json.load(f)
chs = list(plan.keys())
n_modes = len(plan[chs[0]])
abbr = {"left_sole": "LS", "right_sole": "RS", "left_ee": "LE", "right_ee": "RE", "crate": "C"}
mode_strs = []
for m in range(n_modes):
    pts = [f"{abbr.get(c,c)}={plan[c][m]}" for c in chs if plan[c][m]]
    mode_strs.append(f"M{m:02d}:" + (" ".join(pts) if pts else "FREE"))
log("PLAN: " + " | ".join(mode_strs[:7]))
log("      " + " | ".join(mode_strs[7:]))

with open("/lab/seed/request.json") as f:
    sreq = json.load(f)
with open("/lab/seed/report.json") as f:
    srep = json.load(f)
sto = srep.get("to", {})
log(f"SEED req={sreq} st={sto.get('status')} bp={sto.get('best_prim')} mv={sto.get('max_violation')} it={sto.get('outer_iters')} t={sto.get('seconds')}")
vtop = [(v.get("mode"), v.get("subject"), v.get("family"), round(float(v.get("value", 0)), 3)) for v in sto.get("violations", [])[:6]]
log(f"SEED vtop={vtop}")

# 2. History submissions
for tdir in sorted(os.listdir("/history")):
    tp = f"/history/{tdir}"
    if not os.path.isdir(tp):
        continue
    for sub in sorted(d for d in os.listdir(tp) if os.path.isdir(f"{tp}/{d}")):
        dp = f"{tp}/{sub}"
        if not os.path.exists(f"{dp}/report.json"):
            continue
        with open(f"{dp}/request.json") as rf:
            rq = json.load(rf)
        with open(f"{dp}/report.json") as rp:
            rep = json.load(rp)
        to = rep.get("to", {})
        phys = to.get("physical", {}) if isinstance(to.get("physical"), dict) else {}
        vt = [(v.get("mode"), v.get("subject"), v.get("family"), round(float(v.get("value", 0)), 3)) for v in to.get("violations", [])[:4]]
        log(f"H/{tdir}/{sub}: w={rq.get('warm')} s={rq.get('seconds')} pre={rq.get('presolve')} h={rq.get('hard_to')} it={rq.get('iterations')} wt={rq.get('weights')} -> st={to.get('status')} bp={to.get('best_prim')} mv={to.get('max_violation')} t={to.get('seconds')} phys={phys.get('pass')} top={vt}")

# 3. Full dumps of lab, to_eval, force_constr_funcs to file + compact key excerpts
full.append("=== LAB ===")
full.append(inspect.getsource(lab))
full.append("=== TO_EVAL ===")
full.append(inspect.getsource(to_eval))
full.append("=== FORCE_CONSTR_FUNCS ===")
full.append(inspect.getsource(fcf))

def compact_fn(mod, name, max_l=28):
    src = inspect.getsource(getattr(mod, name)).splitlines()
    kept = []
    for ln in src:
        s = ln.strip()
        if not s or s.startswith("#") or s.startswith('"""') or s.startswith("'''"):
            continue
        kept.append(ln)
    log(f"FN {mod.__name__}.{name} ({len(src)}L):")
    for ln in kept[:max_l]:
        log("  " + ln)
    if len(kept) > max_l:
        log(f"  ...({len(kept)-max_l} more)")

for mod, fn, ml in [
    (lab, "submit", 20),
    (to_eval, "_apply_weights", 18),
    (to_eval, "_install_guess", 22),
    (to_eval, "_solve_problem", 30),
    (fcf, "ee_patch_env_force_constr", 28),
]:
    try:
        compact_fn(mod, fn, ml)
    except Exception as e:
        log(f"FN err {fn}: {e}")

# 4. Exact FARO violations on best_run and to_run
faro_plan = to_tuples(plan)
for tlbl, tctx in [("hard", lab.hard), ("native", lab.task)]:
    prob = to_eval._build_problem(tctx, faro_plan, nodes_per_mode=20, time_per_mode=1.0, presolve=0)
    tt = prob.to_task
    for lbl, fname in [("best_run", "/lab/seed/best_run.pkl"), ("to_run", "/lab/seed/to_run.pkl")]:
        with open(fname, "rb") as f:
            res = pickle.load(f)["results"]
        x0, u0 = to_segments.warm_start_dicts(res)
        tt.moto_wrap.set_warm_start(tt.sqp_coll, x0, u0)
        tt.resolve_collisions(res["robot_xs"], res["obj_xs"])
        if hasattr(tt, "set_initial_coll_params"):
            sig = inspect.signature(tt.set_initial_coll_params)
            if len(sig.parameters) == 0:
                tt.set_initial_coll_params()
            else:
                tt.set_initial_coll_params(tt.sqp_coll)
        rows = to_eval._violation_rows(tt)
        trows = to_eval._translate_rows(rows, tctx, faro_plan, 20)
        max_raw = max((float(r["violation"]) for r in rows), default=0.0)
        by_key = {}
        for r in rows:
            nd = r.get("node", -1)
            m = nd // 20 if isinstance(nd, int) and nd >= 0 else -1
            k = (m, str(r.get("name", "")), str(r.get("kind", "")))
            v = float(r.get("violation", 0.0))
            if k not in by_key or v > by_key[k][0]:
                by_key[k] = (v, nd, r.get("idx"))
        top_raw = [(f"M{m:02d}n{nd}", nm, kd, ix, round(v, 4)) for (m, nm, kd), (v, nd, ix) in sorted(by_key.items(), key=lambda kv: -kv[1][0])[:8] if v > 0.01]
        top_tr = [(tr.get("mode"), tr.get("subject"), tr.get("family"), round(float(tr.get("value", 0)), 4), tr.get("other")) for tr in trows[:6]]
        log(f"[{tlbl}/{lbl}] max_raw={max_raw:.4f} top_raw={top_raw}")
        log(f"[{tlbl}/{lbl}] top_tr={top_tr}")
        full.append(f"=== FULL VIO {tlbl}/{lbl} ===")
        for r in sorted(rows, key=lambda x: -float(x.get("violation", 0)))[:40]:
            full.append(str(r))

with open("/lab/t13_full.txt", "w") as f:
    f.write("\n".join(full))

text = "\n".join(out)
if len(text) > 3600:
    print("WARN_LEN", len(text), "check /lab/t13_full.txt")
    print(text[-3500:], flush=True)
else:
    print(text, flush=True)
