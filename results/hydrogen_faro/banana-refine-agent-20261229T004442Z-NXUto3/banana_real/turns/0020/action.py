import inspect, json, os, pickle, traceback
import lab, to_eval
from faro.cost.state_ctrl_cost import make_ocp_weights

parts = []

# 1. History submission check (all turns)
try:
    h_info = []
    for td in sorted(os.listdir("/history")):
        tp = f"/history/{td}"
        if not os.path.isdir(tp):
            continue
        subs = [d for d in sorted(os.listdir(tp)) if os.path.isdir(f"{tp}/{d}")]
        if subs:
            for s in subs:
                rp = f"{tp}/{s}/report.json"
                st = "no_rep"
                if os.path.exists(rp):
                    with open(rp) as f:
                        r = json.load(f)
                    to = r.get("to", {})
                    st = f"st={to.get('status')} bp={to.get('best_prim'):.3f} mv={to.get('max_violation'):.3f} t={to.get('seconds'):.0f}" if to else f"kso={r.get('kso',{}).get('passed')}"
                h_info.append(f"{td}/{s}:{st}")
    parts.append("HIST_SUBS: " + " | ".join(h_info))
except Exception as e:
    parts.append(f"ERR_HIST: {e}")

# 2. lab.submit and to_eval warm-start/solve core
def slim(obj, max_l=40):
    lines = []
    for ln in inspect.getsource(obj).splitlines():
        st = ln.strip()
        if st and not st.startswith("#") and not st.startswith(('"""', "'''")):
            lines.append(ln.rstrip()[:115])
        if len(lines) >= max_l:
            break
    return "\n".join(lines)

try:
    parts.append("=== lab.submit ===\n" + slim(lab.submit, 22))
    parts.append("=== _set_warm_start ===\n" + slim(to_eval._set_warm_start, 35))
    parts.append("=== _solve_problem ===\n" + slim(to_eval._solve_problem, 32))
except Exception as e:
    parts.append(f"ERR_SRC: {e}")

# 3. make_ocp_weights defaults
try:
    w = make_ocp_weights(lab.task.scene.robots)
    parts.append("=== make_ocp_weights ===\n" + slim(make_ocp_weights, 20))
    parts.append("DEF_W: " + json.dumps(w, default=lambda x: x.tolist() if hasattr(x, "tolist") else str(x))[:600])
except Exception as e:
    parts.append(f"ERR_W: {e}")

# 4. Unseen tail of /lab/t19_out.txt (best_run/to_run wrenches, fcf, best_iterate)
try:
    with open("/lab/t19_out.txt") as f:
        t19 = f.read()
    i0 = t19.find("=== best_run")
    i1 = t19.find("=== SEC B ===")
    if i0 != -1 and i1 != -1:
        parts.append("=== T19_WRENCHES_FCF ===\n" + t19[i0:i1].strip()[:1500])
    i2 = t19.find("best_iterate")
    if i2 != -1:
        parts.append("=== BEST_ITER ===\n" + t19[i2:].strip()[:400])
except Exception as e:
    parts.append(f"ERR_T19: {e}")

out = "\n".join(parts)
with open("/lab/t20_out.txt", "w") as f:
    f.write(out)
print(f"LEN={len(out)}")
print(out[:3400], flush=True)
