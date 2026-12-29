import inspect, json, os, pickle, re
import numpy as np
import to_eval, to_segments, lab

lines = []
def add(s=""):
    lines.append(str(s))

with open("/lab/t14_full.txt") as f:
    t14 = f.read()

# 1. Extract S1 + S2 from t14_full.txt (before === LAB ===)
head = t14.split("=== LAB ===")[0]
for ln in head.splitlines():
    if ln.startswith(("PLAN:", "      ", "SEED ", "H/")):
        add(ln[:200])

# 2. Extract compact to_eval.py (strip docstrings/comments/blank)
te_src = inspect.getsource(to_eval)
in_doc = False
add("=== TO_EVAL COMPACT ===")
for ln in te_src.splitlines():
    st = ln.strip()
    if not st or st.startswith("#"):
        continue
    if st.startswith(('"""', "'''")):
        if st.count('"""') == 1 or st.count("'''") == 1:
            in_doc = not in_doc
        continue
    if in_doc:
        continue
    if any(k in ln for k in ("def ", "weights", "warm", "presolve", "time_per_mode", "t_scale", "evaluate(", "solve", "set_warm_start", "max_violation", "best_prim", "status", "hard_to", "scale_weights", "iterations")):
        add(ln[:140])

# 3. Seed report details + best_run / to_run stats
with open("/lab/seed/report.json") as f:
    srep = json.load(f)
sto = srep.get("to", {})
add("=== SEED REPORT ===")
add(f"kso={srep.get('kso', {}).get('max_violation')} phys={sto.get('physical')} v_cnt={len(sto.get('violations', []))}")
for v in sto.get("violations", [])[:10]:
    add(f"  v: M{v.get('mode')} {v.get('subject')} {v.get('family')}={v.get('value'):.4f} {v.get('other','')}")

with open("/lab/seed/plan.json") as f:
    plan = json.load(f)
n_modes = len(next(iter(plan.values())))

for lbl, path in [("best_run", "/lab/seed/best_run.pkl"), ("to_run", "/lab/seed/to_run.pkl")]:
    with open(path, "rb") as f:
        d = pickle.load(f)
    res = d["results"] if isinstance(d, dict) and "results" in d else d
    add(f"=== {lbl} keys={list(d.keys()) if isinstance(d, dict) else 'raw'} res_keys={list(res.keys())} ===")
    ts = res.get("t_scale", {})
    if isinstance(ts, dict):
        ts_str = {k: (np.asarray(v).shape, round(float(np.min(v)), 3), round(float(np.max(v)), 3)) for k, v in ts.items()}
    else:
        arr = np.asarray(ts)
        ts_str = (arr.shape, round(float(arr.min()), 3), round(float(arr.max()), 3))
    add(f"  t_scale={ts_str}")
    rxs = next(iter(res["robot_xs"].values()))
    n_nodes = len(rxs)
    npm = n_nodes // n_modes
    add(f"  robot_xs shape={np.asarray(rxs).shape} npm={npm} end_xyz={np.round(rxs[-1, :3], 4)}")
    rws = res.get("rob_Ws", {})
    add(f"  rob_Ws keys={list(rws.keys())}")
    for k, arr in rws.items():
        a = np.asarray(arr)
        per_m = [round(float(np.max(np.abs(a[m*npm:(m+1)*npm]))), 2) for m in range(n_modes)]
        add(f"    {k} {a.shape} max|W|/mode={per_m}")

# 4. Save full to_eval + fcf excerpt to file, print fcf ee_patch_env_force_constr
import faro.ocp.moto_contact.force_constr_funcs as fcf
add("=== FCF ee_patch_env_force_constr ===")
for ln in inspect.getsource(fcf.ee_patch_env_force_constr).splitlines():
    st = ln.strip()
    if st and not st.startswith("#"):
        add(ln[:140])

with open("/lab/t15_full.txt", "w") as f:
    f.write("\n".join(lines))

txt = "\n".join(lines)
print(f"LEN={len(txt)}")
print(txt[:3300], flush=True)
