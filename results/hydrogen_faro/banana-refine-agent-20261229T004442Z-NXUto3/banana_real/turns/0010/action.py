import inspect, json, os, pickle, traceback
import numpy as np
import lab, to_eval, to_segments, to_warm_start, route_reuse
import faro.tasks.to_task as to_task_mod
import faro.solvers.moto as moto_mod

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

show("=== 1. LAB.PY & TO_EVAL WARM/WEIGHTS ===")
try:
    lab_lines = inspect.getsource(lab).splitlines()
    for i, ln in enumerate(lab_lines):
        if any(k in ln for k in ("def submit", "def optimize", "def probe")):
            show(f"[lab L{i+1}]")
            for j in range(i, min(len(lab_lines), i + 28)):
                show(f"  {j+1}: {lab_lines[j]}")
except Exception:
    traceback.print_exc()

try:
    te_lines = inspect.getsource(to_eval).splitlines()
    for start, end in [(1, 145), (260, 420)]:
        show(f"[to_eval L{start}-{end}]")
        for j in range(start - 1, min(len(te_lines), end)):
            ln = te_lines[j]
            if ln.strip():
                show(f"  {j+1}: {ln}")
except Exception:
    traceback.print_exc()

show("=== 2. MOTO & TO_TASK CONSTRAINT EVAL ===")
try:
    for mod in (to_task_mod, moto_mod):
        lines = inspect.getsource(mod).splitlines()
        show(f"[{mod.__name__}] {len(lines)} lines")
        for i, ln in enumerate(lines):
            if any(k in ln for k in ("def max_constraint_violation", "def filtered_constraint_violations", "def set_warm_start", "def solve", "def _")):
                if any(w in ln for w in ("solve", "warm", "viol", "coll", "eval", "step")):
                    show(f"  L{i+1}: {ln}")
                    for j in range(i + 1, min(len(lines), i + 16)):
                        show(f"    {j+1}: {lines[j]}")
except Exception:
    traceback.print_exc()

show("=== 3. H6/0000..0003 REPORTS & TOP CONSTRAINTS ===")
for sub in ("0000", "0001", "0002", "0003"):
    d = f"/history/0006/{sub}"
    try:
        with open(f"{d}/report.json") as rf:
            rep = json.load(rf)
        tr = rep.get("to", {})
        show(f"h6/{sub}: status={tr.get('status')} best_prim={tr.get('best_prim'):.4f} max_vio={tr.get('max_violation'):.4f} iters={tr.get('outer_iters')} time={tr.get('seconds'):.1f}s")
        for v in tr.get("violations", [])[:4]:
            show(f"  rep_vio: M{v.get('mode')} {v.get('subject')} {v.get('family')}={v.get('value'):.4f}{v.get('unit','')} ({v.get('other','')})")
        with open(f"{d}/to_constraints.json") as cf:
            rows = json.load(cf)
        by_k = {}
        for r in rows:
            nd = r.get("node", -1)
            m = nd // 20 if isinstance(nd, int) and nd >= 0 else -1
            k = (m, decode_name(r.get("name", "?")), r.get("kind", ""))
            v = float(r.get("violation", 0.0))
            if k not in by_k or v > by_k[k][0]:
                by_k[k] = (v, nd, r.get("idx"))
        for (m, nm, kd), (v, nd, ix) in sorted(by_k.items(), key=lambda kv: -kv[1][0])[:6]:
            show(f"  tc: M{m:02d}(n{nd})[{kd}] {nm}[{ix}]={v:.4f}")
        with open(f"{d}/solver.log") as lf:
            llines = lf.read().splitlines()
        show(f"  log({len(llines)}): first={llines[:3]} | last={llines[-4:]}")
    except Exception as e:
        show(f"h6/{sub} err: {e}")

show("=== 4. SEED BEST_RUN & TO_RUN EXACT CHECK ===")
try:
    with open("/lab/seed/plan.json") as f:
        plan = json.load(f)
    with open("/lab/seed/best_run.pkl", "rb") as f:
        best_d = pickle.load(f)
    with open("/lab/seed/to_run.pkl", "rb") as f:
        to_d = pickle.load(f)
    show(f"best_d keys={list(best_d.keys())} best_res keys={list(best_d['results'].keys())}")
    faro_plan = to_tuples(plan)
    prob = to_eval._build_problem(lab.hard, faro_plan, nodes_per_mode=20, time_per_mode=1.0, presolve=0)
    tt = prob.to_task
    show("weights=" + json.dumps({k: round(float(v), 5) for k, v in tt.weights.items() if isinstance(v, (int, float, np.floating))}))
    show("moto_wrap methods=" + str([m for m in dir(tt.moto_wrap) if not m.startswith("_")]))
    show("sqp_coll methods=" + str([m for m in dir(tt.sqp_coll) if not m.startswith("_")]))
    for lbl, res in [("seed_best", best_d["results"]), ("seed_to", to_d["results"])]:
        x0, u0 = to_segments.warm_start_dicts(res)
        tt.moto_wrap.set_warm_start(tt.sqp_coll, x0, u0)
        tt.resolve_collisions(res["robot_xs"], res["obj_xs"])
        # Check if 1-iter solve evaluates current violations or look at sqp_coll methods
        r_end = res["robot_xs"]["robot"][-1, :3]
        c_end = res["obj_xs"]["crate"][-1, :3]
        show(f"[{lbl}] r_end={np.round(r_end,4).tolist()} c_end={np.round(c_end,4).tolist()} sum_ts={float(np.sum(res['step_ts'])):.3f}")
except Exception:
    traceback.print_exc()
