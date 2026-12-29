import inspect, json, os, pickle, traceback
import numpy as np
import faro.ocp.moto_contact.force_constr_funcs as fcf
import lab, to_eval

secs = []

# 1. All 12 violations in seed report + 0006 request meta + moto_gen
try:
    with open("/lab/seed/report.json") as f:
        srep = json.load(f)
    vios = srep.get("to", {}).get("violations", [])
    v_lines = [f"SEED_VIOS({len(vios)}):"]
    for v in vios:
        v_lines.append("  " + json.dumps(v, default=str))
    secs.append("\n".join(v_lines))

    h6 = []
    for sub in ("0000", "0001", "0002", "0003"):
        p = f"/history/0006/{sub}/request.json"
        if os.path.exists(p):
            with open(p) as f:
                rq = json.load(f)
            h6.append(f"{sub}:kso={bool(rq.get('kso'))},to={list(rq['to'].keys()) if isinstance(rq.get('to'), dict) else rq.get('to')},w={rq.get('warm')},s={rq.get('seconds')},pre={rq.get('presolve')},h={rq.get('hard_to')},wt={rq.get('weights')}")
    secs.append("H06_REQ: " + " | ".join(h6))
    mg = sorted(os.listdir("/lab/moto_gen")) if os.path.isdir("/lab/moto_gen") else []
    secs.append(f"MOTO_GEN({len(mg)}): {mg[:12]}")
except Exception:
    secs.append("ERR1: " + traceback.format_exc())

# 2. Unseen tail of t20_out.txt (DEF_W, BEST_ITER, FCF/wrenches)
try:
    with open("/lab/t20_out.txt") as f:
        t20 = f.read()
    i_w = t20.find("=== make_ocp_weights ===")
    i_t19 = t20.find("=== T19_WRENCHES_FCF ===")
    if i_w != -1:
        secs.append(t20[i_w:i_t19 if i_t19 != -1 else len(t20)].strip())
    i_bi = t20.find("=== BEST_ITER ===")
    if i_bi != -1:
        secs.append(t20[i_bi:].strip())
    if i_t19 != -1:
        t19_part = t20[i_t19:i_bi if i_bi != -1 else len(t20)].strip()
        secs.append(t19_part)
except Exception:
    secs.append("ERR2: " + traceback.format_exc())

# 3. FCF friction cone & ee_patch_env_force_constr full source
try:
    def slim_all(obj):
        out = []
        for ln in inspect.getsource(obj).splitlines():
            st = ln.strip()
            if st and not st.startswith("#") and not st.startswith(('"""', "'''")):
                out.append(ln.rstrip())
        return "\n".join(out)
    secs.append("=== fcf.linearized_friction_cone ===\n" + slim_all(fcf.linearized_friction_cone))
    secs.append("=== fcf.ee_patch_env_force_constr ===\n" + slim_all(fcf.ee_patch_env_force_constr))
except Exception:
    secs.append("ERR3: " + traceback.format_exc())

# 4. to_eval._solve_problem tail + _polish + _step_repair + to_solve + to_warm_start
try:
    sp_lines = slim_all(to_eval._solve_problem).splitlines()
    secs.append("=== _solve_problem_tail ===\n" + "\n".join(sp_lines[25:]))
    for fn_name in ("_polish", "_step_repair", "_physical_choice", "_violation_rows"):
        if hasattr(to_eval, fn_name):
            secs.append(f"=== to_eval.{fn_name} ===\n" + "\n".join(slim_all(getattr(to_eval, fn_name)).splitlines()[:35]))
    import to_solve, to_warm_start
    secs.append("=== to_solve fns ===\n" + str([k for k in dir(to_solve) if callable(getattr(to_solve, k)) and not k.startswith("__")]))
    for k in dir(to_solve):
        if callable(getattr(to_solve, k)) and not k.startswith("__"):
            src = slim_all(getattr(to_solve, k)).splitlines()
            if len(src) <= 60:
                secs.append(f"--- to_solve.{k} ---\n" + "\n".join(src[:45]))
    secs.append("=== to_warm_start fns ===\n" + str([k for k in dir(to_warm_start) if callable(getattr(to_warm_start, k)) and not k.startswith("__")]))
    if hasattr(to_warm_start, "build_guess"):
        secs.append("--- to_warm_start.build_guess ---\n" + "\n".join(slim_all(to_warm_start.build_guess).splitlines()[:40]))
except Exception:
    secs.append("ERR4: " + traceback.format_exc())

full = "\n".join(secs)
with open("/lab/t21_out.txt", "w") as f:
    f.write(full)

# Compact prioritized view <= 3350 chars
view_parts = []
for idx, s in enumerate(secs):
    if idx in (0, 1, 2, 3):  # seed vios, h06, moto_gen, weights, best_iter
        view_parts.append(s[:900] if len(s) > 900 else s)
    else:
        view_parts.append(s[:750] if len(s) > 750 else s)
view = "\n".join(view_parts)
print(f"FULL_LEN={len(full)} VIEW_LEN={len(view)}")
print(view[:3350], flush=True)
