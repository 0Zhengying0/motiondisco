import json, os, pickle, signal, traceback
import numpy as np
import lab, to_eval, to_segments, trajectory_check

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

show("=== 1. SEED PLAN (14 MODES) ===")
chs = list(plan.keys())
n_m = len(plan[chs[0]])
for m in range(n_m):
    show(f"M{m:02d}: " + " | ".join(f"{c}={plan[c][m]}" for c in chs))

show("=== 2. SEED REQ & REP ===")
show("seed_req: " + json.dumps({k: v for k, v in req.items() if k not in ("plan", "kso", "to")}))
show("seed_req_has: kso=" + str(req.get("kso") is not None) + " to=" + str(req.get("to") is not None))
to_rep = rep.get("to", {})
show("seed_rep.to: " + json.dumps({k: v for k, v in to_rep.items() if k != "violations"}))
for v in to_rep.get("violations", [])[:8]:
    show("  vio: " + json.dumps({k: v.get(k) for k in ("mode", "subject", "family", "value", "unit", "other")}))

show("=== 3. HISTORY 0006 REQ + CONSTRAINTS ===")
for i in range(4):
    d = f"/history/0006/{i:04d}"
    try:
        with open(f"{d}/request.json") as rf:
            rq = json.load(rf)
        show(f"h6/{i:04d} req: " + json.dumps({k: v for k, v in rq.items() if k not in ("plan", "kso", "to")}))
        with open(f"{d}/to_constraints.json") as cf:
            tc = json.load(cf)
        show(f"  tc keys={list(tc.keys()) if isinstance(tc, dict) else type(tc).__name__} len={len(tc)}")
        if isinstance(tc, list):
            for row in tc[:4]:
                show("   " + str(row)[:140])
        elif isinstance(tc, dict):
            for k, val in list(tc.items())[:4]:
                show(f"   {k}: {str(val)[:120]}")
    except Exception as e:
        show(f"h6/{i:04d} err: {e}")

show("=== 4. BEST_RUN PHYSICAL CHECK & WRENCHES ===")
faro_plan = to_tuples(plan)
task_ctx = lab.task if req.get("hard_to") is False else lab.hard
try:
    phys = trajectory_check.check(task_ctx, faro_plan, best_res, 20)
    show(f"phys pass={phys['pass']} fails={phys['fails']}")
    show("worst=" + json.dumps({k: round(float(v), 4) for k, v in phys["worst"].items()}))
    for line in trajectory_check.describe(phys, max_items=8):
        show("  " + line)
except Exception:
    traceback.print_exc()

try:
    cfg = task_ctx.scene.robots[task_ctx.robot_id]
    show("j13,14,16=" + str([cfg.joint_names[j] for j in (13, 14, 16)]))
    rw = best_res["rob_Ws"]["robot"]
    for m in (1, 2, 3, 6, 7, 11, 13):
        sl = slice(m * 20, (m + 1) * 20)
        parts = []
        for ch in ("left_sole", "right_sole", "left_ee", "right_ee"):
            w = np.asarray(rw[ch][sl], float)
            if np.max(np.abs(w[:, :3])) > 0.5:
                mn = np.round(w[:, :3].min(axis=0), 1).tolist()
                mx = np.round(w[:, :3].max(axis=0), 1).tolist()
                parts.append(f"{ch}=[{mn}..{mx}]")
        show(f"  M{m:02d} W: " + " | ".join(parts))
except Exception:
    traceback.print_exc()

show("=== 5. EXACT FARO CONSTRAINTS ON best_run ===")
def _alarm_handler(signum, frame):
    raise TimeoutError("build exceeded 60s")
try:
    signal.signal(signal.SIGALRM, _alarm_handler)
    signal.alarm(60)
    sec = float(req.get("seconds", 1.0))
    prob = to_eval._build_problem(task_ctx, faro_plan, nodes_per_mode=20, time_per_mode=sec,
                                  weight_scale=req.get("weights"), presolve=0)
    signal.alarm(0)
    tt = prob.to_task
    x0, u0 = to_segments.warm_start_dicts(best_res)
    tt.moto_wrap.set_warm_start(tt.sqp_coll, x0, u0)
    tt.resolve_collisions(best_res["robot_xs"], best_res["obj_xs"])
    raw_vios = tt.moto_wrap.filtered_constraint_violations(tt.sqp_coll, tol=1e-4)
    show(f"max_vio={tt.max_constraint_violation():.5f} sum_vio={tt.sum_constraint_violations():.5f} n_raw={len(raw_vios)}")
    t_vios = to_eval._translate_rows(raw_vios, task_ctx, faro_plan, 20, getattr(tt, "collision_index", None))
    seen = {}
    for v in t_vios:
        k = (v.get("mode"), v.get("subject"), v.get("family"), v.get("other", ""))
        if k not in seen or float(v.get("value", 0)) > float(seen[k].get("value", 0)):
            seen[k] = v
    for k, v in sorted(seen.items(), key=lambda kv: -float(kv[1].get("value", 0)))[:15]:
        show(f"  M{v.get('mode')}: {v.get('subject')} {v.get('family')}={float(v.get('value',0)):.4f}{v.get('unit','')} ({v.get('other','')})")
except Exception:
    signal.alarm(0)
    traceback.print_exc()
