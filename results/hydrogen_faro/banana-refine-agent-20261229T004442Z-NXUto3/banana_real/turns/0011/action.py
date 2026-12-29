import inspect, json, os, pickle, traceback
import numpy as np
import lab, to_eval, to_segments, to_warm_start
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

show("=== 1. SEED PLAN, REQUEST, REPORT ===")
try:
    with open("/lab/seed/plan.json") as f:
        plan = json.load(f)
    chs = list(plan.keys())
    n_modes = len(plan[chs[0]])
    for m in range(n_modes):
        parts = [f"{c}={plan[c][m]}" for c in chs if plan[c][m]]
        show(f"  M{m:02d}: " + (", ".join(parts) if parts else "ALL_FREE"))
    with open("/lab/seed/request.json") as f:
        sreq = json.load(f)
    show("seed req: " + json.dumps(sreq))
    with open("/lab/seed/report.json") as f:
        srep = json.load(f)
    sto = srep.get("to", {})
    show(f"seed rep: stage={srep.get('stage')} kso={srep.get('kso')} to_status={sto.get('status')} best_prim={sto.get('best_prim')} max_vio={sto.get('max_violation')} iters={sto.get('outer_iters')} time={sto.get('seconds')}")
    for v in sto.get("violations", [])[:8]:
        show(f"  seed_vio: M{v.get('mode')} {v.get('subject')} {v.get('family')}={v.get('value'):.4f}{v.get('unit','')} ({v.get('other','')})")
except Exception:
    traceback.print_exc()

show("=== 2. HISTORY SUBMISSIONS ===")
try:
    for tdir in sorted(os.listdir("/history")):
        tp = f"/history/{tdir}"
        if not os.path.isdir(tp):
            continue
        subs = sorted(d for d in os.listdir(tp) if os.path.isdir(f"{tp}/{d}"))
        if not subs:
            continue
        for sub in subs:
            dp = f"{tp}/{sub}"
            if not os.path.exists(f"{dp}/report.json"):
                continue
            with open(f"{dp}/request.json") as rf:
                rq = json.load(rf)
            with open(f"{dp}/report.json") as rp:
                rep = json.load(rp)
            to = rep.get("to", {})
            phys = to.get("physical", {}) if isinstance(to.get("physical"), dict) else {}
            vios = [(v.get("mode"), v.get("subject"), v.get("family"), round(float(v.get("value", 0)), 3)) for v in to.get("violations", [])[:3]]
            show(f"  {tdir}/{sub}: warm={rq.get('warm')} sec={rq.get('seconds')} pre={rq.get('presolve')} hard={rq.get('hard_to')} it={rq.get('iterations')} -> st={to.get('status')} bp={to.get('best_prim')} mv={to.get('max_violation')} t={to.get('seconds'):.1f}s phys={phys.get('pass')} top={vios}")
except Exception:
    traceback.print_exc()

show("=== 3. LAB / TO_EVAL / MOTO KEY LOGIC ===")
try:
    for name, mod in [("lab", lab), ("to_eval", to_eval), ("moto", moto_mod), ("to_task", to_task_mod)]:
        lines = inspect.getsource(mod).splitlines()
        show(f"[{name}] {len(lines)} lines")
        if name == "lab":
            for i, ln in enumerate(lines):
                if ln.startswith("def "):
                    show(f"  L{i+1}: {ln}")
            for i in range(len(lines)):
                if "def submit(" in lines[i]:
                    for j in range(i, min(len(lines), i + 25)):
                        show(f"    {j+1}: {lines[j]}")
        elif name == "to_eval":
            for i, ln in enumerate(lines):
                if ln.startswith("def ") or "weight" in ln.lower() or "warm" in ln.lower() or "presolve" in ln.lower():
                    if ln.startswith("def ") or any(k in ln for k in ("_apply_weights", "warm_mode", "presolve", "time_per_mode", "hard_to")):
                        show(f"  L{i+1}: {ln}")
        elif name == "moto":
            for i, ln in enumerate(lines):
                if ln.startswith("def ") or ln.startswith("    def "):
                    show(f"  L{i+1}: {ln}")
except Exception:
    traceback.print_exc()

show("=== 4. SEED BEST_RUN & TO_RUN PER-MODE SUMMARY ===")
try:
    import trajectory_check
    with open("/lab/seed/plan.json") as f:
        plan = json.load(f)
    faro_plan = to_tuples(plan)
    for lbl, fname in [("best_run", "/lab/seed/best_run.pkl"), ("to_run", "/lab/seed/to_run.pkl")]:
        with open(fname, "rb") as f:
            d = pickle.load(f)
        res = d["results"]
        tc = trajectory_check.check(lab.hard, faro_plan, res, 20)
        r_xs = res["robot_xs"]["robot"]
        c_xs = res["obj_xs"]["crate"]
        ts = np.asarray(res["step_ts"], dtype=float).reshape(14, 20)
        taus = np.asarray(res["torques"]["robot"], dtype=float).reshape(14, 20, -1)
        tlim = np.asarray(res["torque_limit"]["robot"], dtype=float).reshape(-1)
        show(f"[{lbl}] tc_pass={tc['pass']} fails={tc['fails']} worst={tc['worst']}")
        show(f"  final_robot_xyz={np.round(r_xs[-1,:3], 5).tolist()} crate_xyz={np.round(c_xs[-1,:3], 5).tolist()}")
        for m in range(14):
            dur = float(ts[m].sum())
            k_end = (m + 1) * 20
            tratio = float(np.max(np.abs(taus[m]) / np.maximum(tlim[None, :], 1e-6)))
            r_xyz = np.round(r_xs[k_end, :3], 3).tolist()
            c_xyz = np.round(c_xs[k_end, :3], 3).tolist()
            show(f"  M{m:02d}: dur={dur:.3f}s max_tau_ratio={tratio:.3f} r={r_xyz} c={c_xyz}")
except Exception:
    traceback.print_exc()

show("=== 5. SQP_COLL & MOTO_WRAP METHODS ===")
try:
    prob = to_eval._build_problem(lab.hard, faro_plan, nodes_per_mode=20, time_per_mode=1.0, presolve=0)
    tt = prob.to_task
    show("moto_wrap: " + str([a for a in dir(tt.moto_wrap) if not a.startswith("_")]))
    show("sqp_coll: " + str([a for a in dir(tt.sqp_coll) if not a.startswith("_")]))
    show("tt attrs: " + str([a for a in dir(tt) if not a.startswith("_")]))
except Exception:
    traceback.print_exc()
