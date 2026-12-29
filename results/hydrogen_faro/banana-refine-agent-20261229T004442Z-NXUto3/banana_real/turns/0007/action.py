import json, os, pickle, inspect, signal, traceback
import numpy as np
import lab, to_eval, route_reuse

def show(s=""):
    print(s, flush=True)

def to_tuples(obj):
    if isinstance(obj, list):
        return tuple(to_tuples(x) for x in obj)
    if isinstance(obj, dict):
        return {k: [to_tuples(m) for m in v] for k, v in obj.items()}
    return obj

with open("/lab/seed/plan.json") as f:
    plan = json.load(f)
with open("/lab/seed/request.json") as f:
    req = json.load(f)
with open("/lab/seed/report.json") as f:
    rep = json.load(f)
with open("/lab/seed/best_run.pkl", "rb") as f:
    best_d = pickle.load(f)
best_res = best_d["results"]

show("=== 1. SEED PLAN, REQ, REP ===")
chs = list(plan.keys())
n_m = len(plan[chs[0]])
for m in range(n_m):
    show(f"M{m:02d}: " + " | ".join(f"{c}={plan[c][m]}" for c in chs))
show("req(no plan): " + json.dumps({k: v for k, v in req.items() if k != "plan"}))
to_rep = rep.get("to", {})
show("rep.kso: " + json.dumps(rep.get("kso", {})))
show("rep.to(summary): " + json.dumps({k: v for k, v in to_rep.items() if k != "violations"}))
for v in to_rep.get("violations", [])[:12]:
    show("  seed_vio: " + json.dumps(v))

show("\n=== 2. LAB / TO_EVAL / ROUTE_REUSE KEY LOGIC ===")
try:
    for mod in (lab, route_reuse, to_eval):
        src = inspect.getsource(mod)
        lines = src.splitlines()
        show(f"[{mod.__name__}] {len(lines)} lines")
        if mod is lab:
            for i, ln in enumerate(lines):
                if "def submit" in ln:
                    show("\n".join(lines[i:i+35]))
                    break
        elif mod is route_reuse:
            for i, ln in enumerate(lines):
                if "def to_guess" in ln:
                    show("\n".join(lines[i:i+40]))
                    break
        elif mod is to_eval:
            for i, ln in enumerate(lines):
                if any(k in ln for k in ("WEIGHT", "DEFAULT_", "PRESOLVE", "def evaluate", "def _build_problem", "weight_scale", "warm")):
                    show(f"  L{i+1}: {ln}")
except Exception:
    traceback.print_exc()

show("\n=== 3. BEST_RUN PER-MODE DIAGNOSTICS ===")
try:
    ts = np.asarray(best_res["t_scale"], dtype=float).reshape(-1)
    step_ts = np.asarray(best_res["step_ts"], dtype=float).reshape(-1)
    torq_raw = best_res["torques"]
    torq = np.asarray(torq_raw["robot"] if isinstance(torq_raw, dict) else torq_raw, dtype=float)
    tlim_raw = best_res["torque_limit"]
    tlim = np.asarray(tlim_raw["robot"] if isinstance(tlim_raw, dict) else tlim_raw, dtype=float).reshape(-1)
    rxs = np.asarray(best_res["robot_xs"]["robot"], dtype=float)
    cxs = np.asarray(best_res["obj_xs"]["crate"], dtype=float)
    npm = len(ts) // n_m
    show(f"npm={npm}, torq={torq.shape}, tlim={tlim.shape}, rob={rxs.shape}, crate={cxs.shape}")
    for m in range(n_m):
        sl = slice(m * npm, (m + 1) * npm)
        dur = float(np.sum(step_ts[sl]))
        ts_m = float(np.mean(ts[sl]))
        ratios = np.abs(torq[sl]) / np.maximum(tlim[None, :], 1e-6)
        idx = np.unravel_index(np.argmax(ratios), ratios.shape)
        tratio = float(ratios[idx])
        rend = np.round(rxs[min((m + 1) * npm, len(rxs) - 1), :3], 3).tolist()
        cend = np.round(cxs[min((m + 1) * npm, len(cxs) - 1), :3], 3).tolist()
        show(f"M{m:02d}: dur={dur:.2f} ts={ts_m:.2f} tau/lim={tratio:.2f}(j{idx[1]}) rob={rend} crate={cend}")
    rw = best_res["rob_Ws"]["robot"]
    for ch, arr in rw.items():
        arr = np.asarray(arr, dtype=float)
        parts = []
        for m in range(n_m):
            seg = arr[m * npm:(m + 1) * npm]
            fn = seg[:, 2]
            ft = np.linalg.norm(seg[:, :2], axis=1)
            if np.max(np.abs(seg)) > 0.5:
                parts.append(f"M{m:02d}(z:[{fn.min():.1f},{fn.max():.1f}],t_max:{ft.max():.1f})")
        show(f"W[{ch}]: " + " ".join(parts))
except Exception:
    traceback.print_exc()

show("\n=== 4. HISTORY 0006 CHECK ===")
try:
    h6 = "/history/0006"
    if os.path.isdir(h6):
        show("h6 entries: " + str(sorted(os.listdir(h6))))
        for sub in sorted(os.listdir(h6)):
            p_sub = os.path.join(h6, sub)
            if os.path.isdir(p_sub):
                files = sorted(os.listdir(p_sub))
                show(f"  {sub}: {files}")
                rep_p = os.path.join(p_sub, "report.json")
                if os.path.exists(rep_p):
                    with open(rep_p) as rf:
                        rj = json.load(rf)
                    rt = rj.get("to", {})
                    show(f"    status={rt.get('status')} best_prim={rt.get('best_prim')} max_vio={rt.get('max_violation')} best_iter={rt.get('best_outer_iter')} cost={rt.get('cost')}")
except Exception:
    traceback.print_exc()

show("\n=== 5. EXACT FARO VIOLATIONS ON best_run (45s cap) ===")
def _alarm_handler(signum, frame):
    raise TimeoutError("_build_problem exceeded 45s")
try:
    signal.signal(signal.SIGALRM, _alarm_handler)
    signal.alarm(45)
    faro_plan = to_tuples(plan)
    task_ctx = lab.task if req.get("hard_to") is False else lab.hard
    sec = float(req.get("seconds", 1.0))
    prob = to_eval._build_problem(task_ctx, faro_plan, nodes_per_mode=20, time_per_mode=sec, presolve=0)
    signal.alarm(0)
    guess = route_reuse.to_guess(prob, (best_res, ([0, prob.num_modes], [0, prob.num_modes])))
    if isinstance(guess, dict) and "x0" in guess:
        prob.moto_wrap.set_warm_start(prob.sqp_coll, guess["x0"], guess["u0"])
    else:
        prob.moto_wrap.set_warm_start(prob.sqp_coll, best_res["x0_dict"], best_res["u0_dict"])
    prob.resolve_collisions(best_res["robot_xs"], best_res["obj_xs"])
    vios = prob.moto_wrap.filtered_constraint_violations(prob.sqp_coll, tol=1e-4)
    show(f"max_vio={prob.max_constraint_violation():.6f}, sum_vio={prob.sum_constraint_violations():.6f}, n_vio={len(vios)}")
    by_key = {}
    for v in vios:
        node = v.get("node", -1)
        m = node // 20 if isinstance(node, int) and node >= 0 else -1
        k = (m, str(v.get("name", "?")))
        val = float(v.get("violation", 0.0))
        if k not in by_key or val > by_key[k][0]:
            by_key[k] = (val, node, v.get("kind", ""))
    for (m, name), (val, node, kind) in sorted(by_key.items(), key=lambda kv: -kv[1][0])[:25]:
        show(f"  M{m:02d}(n{node:3d})[{kind}] {name}: {val:.5f}")
except Exception:
    signal.alarm(0)
    traceback.print_exc()
