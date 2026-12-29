import inspect, json, os, pickle, traceback
import numpy as np
import lab, to_eval, to_segments
import faro
import faro.ocp.moto_contact.force_constr_funcs as fcf

def to_tuples(obj):
    if isinstance(obj, list):
        return tuple(to_tuples(x) for x in obj)
    if isinstance(obj, dict):
        return {k: [to_tuples(m) for m in v] for k, v in obj.items()}
    return obj

def load_res(path):
    with open(path, "rb") as f:
        d = pickle.load(f)
    return d["results"] if isinstance(d, dict) and "results" in d else d

out = []
full = []
def log(s):
    out.append(str(s))
    full.append(str(s))

# 1. Seed plan, request, report
try:
    with open("/lab/seed/plan.json") as f:
        plan = json.load(f)
    faro_plan = to_tuples(plan)
    chs = list(plan.keys())
    n_modes = len(plan[chs[0]])
    abbr = {"left_sole": "LS", "right_sole": "RS", "left_ee": "LE", "right_ee": "RE", "crate": "C"}
    ms = []
    for m in range(n_modes):
        pts = [f"{abbr.get(c,c)}={plan[c][m]}" for c in chs if plan[c][m]]
        ms.append(f"M{m:02d}:" + (" ".join(pts) if pts else "FREE"))
    log("PLAN: " + " | ".join(ms[:7]))
    log("      " + " | ".join(ms[7:]))
    with open("/lab/seed/request.json") as f:
        sreq = json.load(f)
    with open("/lab/seed/report.json") as f:
        srep = json.load(f)
    sto = srep.get("to", {})
    vtop = [(v.get("mode"), v.get("subject"), v.get("family"), round(float(v.get("value", 0)), 3)) for v in sto.get("violations", [])[:6]]
    log(f"SEED req={sreq} st={sto.get('status')} bp={sto.get('best_prim')} mv={sto.get('max_violation')} it={sto.get('outer_iters')} t={sto.get('seconds')}")
    log(f"SEED vtop={vtop}")
except Exception:
    log("ERR S1:\n" + traceback.format_exc())

# 2. History submissions
tried_configs = set()
try:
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
            tried_configs.add((rq.get("warm"), rq.get("seconds"), rq.get("presolve"), rq.get("hard_to")))
            to = rep.get("to", {})
            phys = to.get("physical", {}) if isinstance(to.get("physical"), dict) else {}
            vt = [(v.get("mode"), v.get("subject"), v.get("family"), round(float(v.get("value", 0)), 3)) for v in to.get("violations", [])[:4]]
            log(f"H/{tdir}/{sub}: w={rq.get('warm')} s={rq.get('seconds')} pre={rq.get('presolve')} h={rq.get('hard_to')} it={rq.get('iterations')} wt={rq.get('weights')} -> st={to.get('status')} bp={to.get('best_prim')} mv={to.get('max_violation')} t={to.get('seconds')} phys={phys.get('pass')} top={vt}")
except Exception:
    log("ERR S2:\n" + traceback.format_exc())

# 3. Key source snippets + full dump
try:
    full.append("=== LAB ===")
    full.append(inspect.getsource(lab))
    full.append("=== TO_EVAL ===")
    full.append(inspect.getsource(to_eval))
    full.append("=== FCF ===")
    full.append(inspect.getsource(fcf))
    def compact_fn(mod, name, max_l=24):
        src = inspect.getsource(getattr(mod, name)).splitlines()
        kept = [ln for ln in src if ln.strip() and not ln.strip().startswith(("#", '"""', "'''"))]
        log(f"FN {mod.__name__}.{name} ({len(src)}L):")
        for ln in kept[:max_l]:
            log("  " + ln)
        if len(kept) > max_l:
            log(f"  ...({len(kept)-max_l} more)")
    for mod, fn, ml in [
        (lab, "submit", 16),
        (to_eval, "_apply_weights", 18),
        (to_eval, "_install_guess", 22),
        (to_eval, "_solve_problem", 24),
        (fcf, "ee_patch_env_force_constr", 24),
    ]:
        compact_fn(mod, fn, ml)
except Exception:
    log("ERR S3:\n" + traceback.format_exc())

# 4. Exact FARO violations on seed best_run and to_run
ik_res = load_res("/lab/seed/ik_run.pkl")
best_res = load_res("/lab/seed/best_run.pkl")
to_res = load_res("/lab/seed/to_run.pkl")

def eval_guess_vio(tctx, res_dict, warm=None, time_per_mode=1.0):
    prob = to_eval._build_problem(tctx, faro_plan, nodes_per_mode=20, time_per_mode=time_per_mode, presolve=0)
    tt = prob.to_task
    if warm is None:
        x0, u0 = to_segments.warm_start_dicts(res_dict)
        tt.moto_wrap.set_warm_start(tt.sqp_coll, x0, u0)
        tt.resolve_collisions(res_dict["robot_xs"], res_dict["obj_xs"])
        if hasattr(tt, "set_initial_coll_params"):
            tt.set_initial_coll_params()
    else:
        to_eval._install_guess(prob, tctx, faro_plan, kso_results=ik_res, to_results=res_dict, warm=warm, time_per_mode=time_per_mode)
    rows = to_eval._violation_rows(tt)
    max_raw = max((float(r.get("violation", 0.0)) for r in rows), default=0.0)
    return tt, rows, max_raw

try:
    sig_tr = inspect.signature(to_eval._translate_rows)
    log(f"_translate_rows sig={sig_tr}")
    for tlbl, tctx in [("hard", lab.hard), ("native", lab.task)]:
        for lbl, res_dict in [("best_run", best_res), ("to_run", to_res)]:
            tt, rows, max_raw = eval_guess_vio(tctx, res_dict, warm=None, time_per_mode=1.0)
            by_key = {}
            for r in rows:
                nd = r.get("node", -1)
                m = nd // 20 if isinstance(nd, int) and nd >= 0 else -1
                k = (m, str(r.get("name", "")), str(r.get("kind", "")))
                v = float(r.get("violation", 0.0))
                if k not in by_key or v > by_key[k][0]:
                    by_key[k] = (v, nd, r.get("idx"))
            top_raw = [(f"M{m:02d}n{nd}", nm, kd, ix, round(v, 4)) for (m, nm, kd), (v, nd, ix) in sorted(by_key.items(), key=lambda kv: -kv[1][0])[:8] if v > 0.01]
            log(f"[{tlbl}/{lbl}] max_raw={max_raw:.4f} top={top_raw}")
            try:
                if "collision_index" in sig_tr.parameters:
                    trows = to_eval._translate_rows(rows, tctx, faro_plan, 20, getattr(tt, "collision_index", None))
                else:
                    trows = to_eval._translate_rows(rows, tctx, faro_plan, 20)
                top_tr = [(tr.get("mode"), tr.get("subject"), tr.get("family"), round(float(tr.get("value", 0)), 4), tr.get("other")) for tr in trows[:5]]
                log(f"[{tlbl}/{lbl}] tr={top_tr}")
            except Exception as e:
                log(f"[{tlbl}/{lbl}] tr_err={e}")
            full.append(f"=== FULL VIO {tlbl}/{lbl} ===")
            for r in sorted(rows, key=lambda x: -float(x.get("violation", 0)))[:50]:
                full.append(str(r))
except Exception:
    log("ERR S4:\n" + traceback.format_exc())

# 5. Test _install_guess warm-start modes/durations and queue 2 clean targeted candidates
try:
    cand_scores = []
    for lbl, rdict in [("best_run", best_res), ("to_run", to_res)]:
        for w in ("velocities", "contacts", "pose"):
            for sec in (1.0, 1.22):
                _, _, mv = eval_guess_vio(lab.hard, rdict, warm=w, time_per_mode=sec)
                cand_scores.append((mv, lbl, w, sec))
    cand_scores.sort(key=lambda x: x[0])
    log("WARM_INIT_CHECK: " + str([(round(mv, 4), lbl, w, sec) for mv, lbl, w, sec in cand_scores[:6]]))

    # Queue up to 2 highest-integrity non-duplicate candidates (one hard_to=False, one hard_to=True)
    _, best_lbl, best_w, best_sec = cand_scores[0]
    chosen_to = best_res if best_lbl == "best_run" else to_res
    submitted = []
    for h_flag in (False, True):
        cfg = (best_w, best_sec, 0, h_flag)
        if cfg not in tried_configs:
            lab.submit(faro_plan, kso=ik_res, to=chosen_to, warm=best_w, seconds=best_sec, presolve=0, iterations=450, hard_to=h_flag)
            submitted.append((best_lbl, best_w, best_sec, h_flag))
    log("SUBMITTED_T14: " + str(submitted))
except Exception:
    log("ERR S5:\n" + traceback.format_exc())

with open("/lab/t14_full.txt", "w") as f:
    f.write("\n".join(full))

text = "\n".join(out)
if len(text) > 3400:
    print(f"TRUNC({len(text)}->3400)\n" + text[-3350:], flush=True)
else:
    print(text, flush=True)
