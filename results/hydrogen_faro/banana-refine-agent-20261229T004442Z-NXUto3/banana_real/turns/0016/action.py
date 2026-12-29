import json, os, pickle, traceback
import numpy as np

lines = []
def add(s=""):
    lines.append(str(s))

# 1. Seed plan, request, report
try:
    with open("/lab/seed/plan.json") as f:
        plan = json.load(f)
    chs = list(plan.keys())
    n_modes = len(plan[chs[0]])
    abbr = {"left_sole": "LS", "right_sole": "RS", "left_ee": "LE", "right_ee": "RE", "crate": "C"}
    ms = []
    for m in range(n_modes):
        pts = [f"{abbr.get(c,c)}={plan[c][m]}" for c in chs if plan[c][m]]
        ms.append(f"M{m:02d}:" + (" ".join(pts) if pts else "FREE"))
    add("PLAN:")
    for i in range(0, n_modes, 5):
        add("  " + " | ".join(ms[i:i+5]))

    with open("/lab/seed/request.json") as f:
        sreq = json.load(f)
    with open("/lab/seed/report.json") as f:
        srep = json.load(f)
    sto = srep.get("to", {})
    add(f"SEED req={sreq}")
    add(f"SEED kso={srep.get('kso')} to_st={sto.get('status')} bp={sto.get('best_prim')} mv={sto.get('max_violation')} it={sto.get('outer_iters')} phys={sto.get('physical')}")
    for v in sto.get("violations", [])[:8]:
        add(f"  V M{v.get('mode')} {v.get('subject')} {v.get('family')}={v.get('value'):.4f} {v.get('other','')}")
except Exception:
    add("ERR1: " + traceback.format_exc().splitlines()[-1])

# 2. Extract compact to_eval.py & ee_patch_env_force_constr from /lab/t14_full.txt
try:
    with open("/lab/t14_full.txt") as f:
        t14 = f.read()
    te_block = t14.split("=== TO_EVAL ===")[1].split("=== FCF ===")[0]
    add("TO_EVAL_SLIM:")
    in_doc = False
    for ln in te_block.splitlines():
        st = ln.strip()
        if not st or st.startswith("#"):
            continue
        if st.startswith(('"""', "'''")):
            if st.count('"""') == 1 or st.count("'''") == 1:
                in_doc = not in_doc
            continue
        if in_doc:
            continue
        if st.startswith("def ") or any(k in st for k in ("weights", "scale_weights", "warm", "presolve", "time_per_mode", "t_scale", "resample", "set_warm_start", "max_violation", "best_prim", "status", "iterations", "hard", "evaluate(", "solve(")):
            add(" " + ln[:120])

    fcf_block = t14.split("=== FCF ===")[1].split("=== FULL VIO")[0]
    add("FCF_EE:")
    grab = False
    for ln in fcf_block.splitlines():
        if "def ee_patch_env_force_constr" in ln:
            grab = True
        elif grab and ln.startswith("def "):
            break
        if grab and ln.strip() and not ln.strip().startswith("#"):
            add(" " + ln[:120])
except Exception:
    add("ERR2: " + traceback.format_exc().splitlines()[-1])

# 3. Inspect best_run.pkl and to_run.pkl safely
def summarize_nested(d, npm, n_modes, prefix=""):
    if isinstance(d, dict):
        for k, v in d.items():
            summarize_nested(v, npm, n_modes, f"{prefix}.{k}" if prefix else str(k))
    else:
        a = np.asarray(d)
        if a.ndim >= 1 and a.shape[0] >= n_modes * npm:
            per_m = [round(float(np.max(np.abs(a[m*npm:(m+1)*npm]))), 2) for m in range(n_modes)]
            add(f"  {prefix} {a.shape} max/m={per_m}")
        elif a.ndim >= 1 and a.shape[0] == n_modes:
            add(f"  {prefix} {a.shape} vals={[round(float(x),3) for x in a.ravel()]}")
        else:
            add(f"  {prefix} {a.shape} mm={(round(float(a.min()),3), round(float(a.max()),3)) if a.size else None}")

for lbl, path in [("best_run", "/lab/seed/best_run.pkl"), ("to_run", "/lab/seed/to_run.pkl")]:
    try:
        with open(path, "rb") as f:
            d = pickle.load(f)
        res = d["results"] if isinstance(d, dict) and "results" in d else d
        rxs = next(iter(res["robot_xs"].values()))
        npm = len(rxs) // n_modes
        add(f"{lbl}: keys={list(res.keys())} n={len(rxs)} npm={npm} end_xyz={np.round(rxs[-1,:3],4).tolist()}")
        for k in ("t_scale", "rob_Ws", "obj_Ws"):
            if k in res:
                summarize_nested(res[k], npm, n_modes, k)
    except Exception:
        add(f"ERR_{lbl}: " + traceback.format_exc().splitlines()[-1])

out = "\n".join(lines)
with open("/lab/t16_out.txt", "w") as f:
    f.write(out)
print(f"TOTAL_LEN={len(out)}")
if len(out) <= 3500:
    print(out, flush=True)
else:
    print(out[:3500], flush=True)
