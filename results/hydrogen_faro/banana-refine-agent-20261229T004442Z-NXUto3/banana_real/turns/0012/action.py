import inspect, json, os, pickle, re, traceback
import numpy as np
import lab, to_eval, to_segments
import faro
import faro.tasks.to_task as to_task_mod
import faro.solvers.moto as moto_mod

def show(s=""):
    print(s, flush=True)

def to_tuples(obj):
    if isinstance(obj, list):
        return tuple(to_tuples(x) for x in obj)
    if isinstance(obj, dict):
        return {k: [to_tuples(m) for m in v] for k, v in obj.items()}
    return obj

show("=== 1. H11 SEED PLAN & HISTORY (FROM feedback.txt) ===")
try:
    with open("/history/0011/feedback.txt") as f:
        fb = f.read().splitlines()
    in_sec = False
    for ln in fb:
        if ln.startswith("=== 1. SEED PLAN"):
            in_sec = True
        elif ln.startswith("=== 3. LAB / TO_EVAL"):
            break
        if in_sec:
            show(ln[:220])
except Exception:
    traceback.print_exc()

show("=== 2. LAB SUBMIT & TO_EVAL CORE ===")
try:
    ls = inspect.getsource(lab).splitlines()
    for i, ln in enumerate(ls):
        if any(k in ln for k in ("task =", "hard =", "def submit(", "def previous(")):
            for j in range(i, min(len(ls), i + 18)):
                show(f"lab:{j+1}: {ls[j]}")
except Exception:
    traceback.print_exc()

try:
    ts = inspect.getsource(to_eval).splitlines()
    def show_fn(prefix, max_lines=32):
        for i, ln in enumerate(ts):
            if ln.startswith(prefix):
                for j in range(i, min(len(ts), i + max_lines)):
                    if j > i and ts[j].startswith("def "):
                        break
                    show(f"te:{j+1}: {ts[j]}")
                break
    for pfx, ml in [
        ("def evaluate(", 45),
        ("def _apply_weights(", 20),
        ("def _build_problem(", 35),
        ("def _install_guess(", 20),
        ("def _solve_problem(", 40),
        ("def _violation_rows(", 15),
    ]:
        show_fn(pfx, ml)
except Exception:
    traceback.print_exc()

show("=== 3. CTRL_INEQS IN FARO ===")
try:
    faro_dir = os.path.dirname(faro.__file__)
    for root, _, files in os.walk(faro_dir):
        for fn in sorted(files):
            if not fn.endswith(".py"):
                continue
            fp = os.path.join(root, fn)
            with open(fp) as f:
                lines = f.read().splitlines()
            for idx, ln in enumerate(lines):
                if "ctrl_ineqs" in ln:
                    rel = os.path.relpath(fp, faro_dir)
                    show(f"{rel}:{idx+1}: {ln.strip()}")
                    for j in range(max(0, idx - 2), min(len(lines), idx + 8)):
                        show(f"  {j+1}: {lines[j]}")
except Exception:
    traceback.print_exc()

show("=== 4. EXACT SEED VIOLATIONS (best_run & to_run) ===")
try:
    with open("/lab/seed/plan.json") as f:
        plan = json.load(f)
    faro_plan = to_tuples(plan)
    for task_lbl, tctx in [("hard", lab.hard), ("native", lab.task)]:
        prob = to_eval._build_problem(tctx, faro_plan, nodes_per_mode=20, time_per_mode=1.0, presolve=0)
        tt = prob.to_task
        for lbl, fname in [("best_run", "/lab/seed/best_run.pkl"), ("to_run", "/lab/seed/to_run.pkl")]:
            with open(fname, "rb") as f:
                d = pickle.load(f)
            res = d["results"]
            x0, u0 = to_segments.warm_start_dicts(res)
            tt.moto_wrap.set_warm_start(tt.sqp_coll, x0, u0)
            tt.resolve_collisions(res["robot_xs"], res["obj_xs"])
            if hasattr(tt, "set_initial_coll_params"):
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
            show(f"[{task_lbl}/{lbl}] n_rows={len(rows)} max_raw={max_raw:.4f} top_translated={len(trows)}")
            for (m, nm, kd), (v, nd, ix) in sorted(by_key.items(), key=lambda kv: -kv[1][0])[:10]:
                if v > 0.01:
                    show(f"  M{m:02d}(n{nd})[{kd}] {nm}[{ix}]={v:.4f}")
            for tr in trows[:5]:
                show(f"  trans: M{tr.get('mode')} {tr.get('subject')} {tr.get('family')}={tr.get('value'):.4f}{tr.get('unit','')} ({tr.get('other','')})")
except Exception:
    traceback.print_exc()
