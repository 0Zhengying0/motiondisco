import inspect, json, os, pickle, traceback
import numpy as np
import lab, to_eval, to_segments, route_reuse, to_warm_start

def show(s=""):
    print(s, flush=True)

def decode_name(s):
    parts = str(s).split("_")
    out = []
    for p in parts:
        if len(p) >= 4 and len(p) % 2 == 0 and all(c in "0123456789abcdef" for c in p):
            try:
                out.append(bytes.fromhex(p).decode("utf-8"))
                continue
            except Exception:
                pass
        out.append(p)
    return "_".join(out)

def to_tuples(obj):
    if isinstance(obj, list):
        return tuple(to_tuples(x) for x in obj)
    if isinstance(obj, dict):
        return {k: [to_tuples(m) for m in v] for k, v in obj.items()}
    return obj

show("=== 1. TO_EVAL / TO_WARM_START / MOTO INSPECT ===")
for mod, start, end in [
    (to_eval, 470, 620),
    (to_eval, 1180, 1265),
]:
    lines = inspect.getsource(mod).splitlines()
    show(f"--- {mod.__name__} L{start}-{end} ---")
    for i in range(max(0, start - 1), min(len(lines), end)):
        show(f"{i+1}: {lines[i]}")

show("--- to_warm_start.py ---")
tw_lines = inspect.getsource(to_warm_start).splitlines()
for i, ln in enumerate(tw_lines[:90]):
    show(f"{i+1}: {ln}")

show("=== 2. LAB_SUBMIT / RUNNER INSPECT ===")
show("lab dir: " + str(sorted(os.listdir("/lab"))))
show("seed dir: " + str(sorted(os.listdir("/lab/seed"))))
import faro
show("moto_wrap methods: " + str([m for m in dir(faro.solvers.moto.MotoSolver) if not m.startswith("_")]) if hasattr(faro.solvers, "moto") else "no faro.solvers.moto")

with open("/lab/seed/plan.json") as f:
    plan = json.load(f)
with open("/lab/seed/request.json") as f:
    req = json.load(f)
with open("/lab/seed/best_run.pkl", "rb") as f:
    best_res = pickle.load(f)["results"]
with open("/lab/seed/to_run.pkl", "rb") as f:
    to_res = pickle.load(f)["results"]

faro_plan = to_tuples(plan)
task_ctx = lab.hard
prob = to_eval._build_problem(task_ctx, faro_plan, nodes_per_mode=20, time_per_mode=1.0, presolve=0)
tt = prob.to_task
show("tt.weights keys/vals: " + json.dumps({k: float(v) if isinstance(v, (int, float, np.floating)) else str(v) for k, v in tt.weights.items()}))
show("moto_wrap attrs: " + str([a for a in dir(tt.moto_wrap) if not a.startswith("_")]))
show("sqp_coll attrs: " + str([a for a in dir(tt.sqp_coll) if not a.startswith("_")]))

show("=== 3. EVALUATE EXACT VIOLATIONS ON best_run & to_run ===")
for label, res in [("seed_best", best_res), ("seed_to", to_res)]:
    try:
        x0, u0 = to_segments.warm_start_dicts(res)
        tt.moto_wrap.set_warm_start(tt.sqp_coll, x0, u0)
        tt.resolve_collisions(res["robot_xs"], res["obj_xs"])
        # Trigger constraint evaluation without stepping if possible
        for fn in ("eval_constraints", "evaluate", "compute_violations", "update", "linearize"):
            if hasattr(tt.moto_wrap, fn):
                show(f"found moto_wrap.{fn}")
        # Try common MoTo / SQP evaluation methods on sqp_coll
        if hasattr(tt.sqp_coll, "eval_nlp"):
            tt.sqp_coll.eval_nlp()
        elif hasattr(tt.moto_wrap, "solve"):
            pass
        # Also inspect moto.py around constraint violation and max_iters=0
        raw_vios = tt.moto_wrap.filtered_constraint_violations(tt.sqp_coll, tol=1e-4)
        show(f"[{label}] pre-eval max_vio={tt.max_constraint_violation():.5f} n_raw={len(raw_vios)}")
    except Exception:
        traceback.print_exc()

show("--- to_task.py & solvers/moto.py key snippets ---")
import faro.tasks.to_task as to_task_mod
import faro.solvers.moto as moto_mod
for mod in (to_task_mod, moto_mod):
    lines = inspect.getsource(mod).splitlines()
    show(f"[{mod.__name__}] {len(lines)} lines")
    for i, ln in enumerate(lines):
        if any(k in ln for k in ("def max_constraint_violation", "def filtered_constraint_violations", "def set_warm_start", "def solve", "best_prim", "max_vio")):
            show(f"  L{i+1}: {ln}")
            for j in range(i + 1, min(len(lines), i + 18)):
                show(f"    {j+1}: {lines[j]}")

show("=== 4. H6/0001 & H6/0003 CONSTRAINTS + SOLVER LOG TAIL ===")
for sub in ("0000", "0001", "0003"):
    d = f"/history/0006/{sub}"
    try:
        with open(f"{d}/to_constraints.json") as cf:
            rows = json.load(cf)
        by_k = {}
        for r in rows:
            node = r.get("node", -1)
            m = node // 20 if isinstance(node, int) and node >= 0 else -1
            nm = decode_name(r.get("name", "?"))
            k = (m, nm, r.get("kind", ""))
            v = float(r.get("violation", 0.0))
            if k not in by_k or v > by_k[k][0]:
                by_k[k] = (v, node, r.get("idx"))
        show(f"h6/{sub} top violations (total={len(rows)}):")
        for (m, nm, kd), (v, nd, ix) in sorted(by_k.items(), key=lambda kv: -kv[1][0])[:10]:
            show(f"  M{m:02d}(n{nd:3d})[{kd}] {nm}[{ix}]: {v:.5f}")
        with open(f"{d}/solver.log") as lf:
            llines = lf.read().splitlines()
        show(f"h6/{sub} solver.log (first 6 + last 8 of {len(llines)}):")
        for ln in llines[:6] + ["..."] + llines[-8:]:
            show("  " + ln)
    except Exception as e:
        show(f"h6/{sub} err: {e}")
