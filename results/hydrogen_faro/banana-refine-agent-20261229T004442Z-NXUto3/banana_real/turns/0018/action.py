import inspect, json, os, pickle, signal, traceback
import numpy as np
import lab, to_eval, to_segments
import faro.ocp.moto_contact.force_constr_funcs as fcf

out = []
full = []
def add(s=""):
    out.append(str(s))
    full.append(str(s))

def slim_src(fn, max_lines=45):
    src = inspect.getsource(fn).splitlines()
    res, in_doc = [], False
    for ln in src:
        st = ln.strip()
        if not st or st.startswith("#"):
            continue
        if st.startswith(('"""', "'''")):
            q = '"""' if st.startswith('"""') else "'''"
            if st.count(q) == 1:
                in_doc = not in_doc
            continue
        if in_doc:
            continue
        res.append(ln)
    if len(res) > max_lines:
        return res[:max_lines] + [f"  ...({len(res)-max_lines} more)"]
    return res

# 1. Module APIs & key source
try:
    te_fns = [k for k in dir(to_eval) if callable(getattr(to_eval, k)) and not k.startswith("__")]
    ts_fns = [k for k in dir(to_segments) if callable(getattr(to_segments, k)) and not k.startswith("__")]
    fcf_fns = [k for k in dir(fcf) if callable(getattr(fcf, k)) and not k.startswith("__")]
    add(f"to_eval fns: {te_fns}")
    add(f"to_segments fns: {ts_fns}")
    add(f"fcf fns: {fcf_fns}")

    full.append("=== FULL TO_EVAL ===")
    full.append(inspect.getsource(to_eval))
    full.append("=== FULL TO_SEGMENTS ===")
    full.append(inspect.getsource(to_segments))

    for name in ("scale_weights", "_build_problem", "_solve_problem", "evaluate", "solve", "warm_start", "_warm_start"):
        if hasattr(to_eval, name):
            add(f"--- to_eval.{name} ---")
            for ln in slim_src(getattr(to_eval, name), 28):
                add(ln[:130])

    # Any warm-start helper in to_eval or to_segments
    for mod, mname in [(to_eval, "to_eval"), (to_segments, "to_segments")]:
        for k in dir(mod):
            if ("warm" in k or "guess" in k or "init" in k or "viol" in k or "eval" in k) and k not in ("evaluate", "warm_start", "_warm_start") and callable(getattr(mod, k)):
                add(f"--- {mname}.{k} ---")
                for ln in slim_src(getattr(mod, k), 18):
                    add(ln[:130])

    for k in fcf_fns:
        if any(w in k for w in ("ee_", "sole", "patch", "fric", "cone", "wrench")):
            add(f"--- fcf.{k} ---")
            for ln in slim_src(getattr(fcf, k), 22):
                add(ln[:130])
except Exception:
    add("ERR1: " + traceback.format_exc())

# 2. Inspect best_run & to_run torques, t_scale, wrenches
def load_res(p):
    with open(p, "rb") as f:
        d = pickle.load(f)
    return d["results"] if isinstance(d, dict) and "results" in d else d

try:
    with open("/lab/seed/plan.json") as f:
        plan = json.load(f)
    n_modes = len(next(iter(plan.values())))

    for lbl, path in [("best_run", "/lab/seed/best_run.pkl"), ("to_run", "/lab/seed/to_run.pkl")]:
        r = load_res(path)
        npm = len(next(iter(r["robot_xs"].values()))) // n_modes
        ts = np.asarray(r["t_scale"])
        ts_mean = [round(float(np.mean(ts[m*npm:(m+1)*npm])), 3) for m in range(n_modes)]
        add(f"=== {lbl} t_scale_mean={ts_mean} ===")

        # Torques
        tau = r.get("torques")
        tlim = r.get("torque_limit")
        if isinstance(tau, dict):
            add(f"  torques dict keys={list(tau.keys())}")
            tau_arr = np.asarray(next(iter(tau.values())))
        else:
            tau_arr = np.asarray(tau)
        lim_arr = np.asarray(next(iter(tlim.values()))) if isinstance(tlim, dict) else np.asarray(tlim)
        add(f"  tau shape={tau_arr.shape}, lim shape={lim_arr.shape}, lim[:6]={np.round(lim_arr[:6],1).tolist()}")
        if tau_arr.ndim == 2 and lim_arr.ndim == 1 and tau_arr.shape[1] == lim_arr.shape[0]:
            ratio = np.abs(tau_arr) / np.maximum(lim_arr[None, :], 1e-6)
            rmax = [round(float(np.max(ratio[m*npm:(m+1)*npm])), 3) for m in range(n_modes)]
            tmax = [round(float(np.max(np.abs(tau_arr[m*npm:(m+1)*npm]))), 1) for m in range(n_modes)]
            add(f"  tau_ratio_max/m={rmax}")
            add(f"  tau_abs_max/m={tmax}")

        # Sample M00 midpoint & key modes wrenches
        rws = r["rob_Ws"]["robot"]
        m0_ls = np.round(rws["left_sole"][10], 2).tolist()
        m0_rs = np.round(rws["right_sole"][10], 2).tolist()
        add(f"  M00_n10 LS={m0_ls} RS={m0_rs}")
        for m in (5, 6, 7, 10, 11, 13):
            sl = slice(m*npm, (m+1)*npm)
            parts = []
            for ch in ("left_sole", "right_sole", "left_ee", "right_ee"):
                w = np.asarray(rws[ch])[sl]
                if np.max(np.abs(w)) > 1e-3:
                    # print min/max of each of 6 components
                    mn = np.round(w.min(axis=0), 1).tolist()
                    mx = np.round(w.max(axis=0), 1).tolist()
                    parts.append(f"{ch}:mn={mn},mx={mx}")
            add(f"  M{m:02d}: " + " ; ".join(parts))
except Exception:
    add("ERR2: " + traceback.format_exc())

# 3. Check trajectory_check
try:
    def _alarm(sig, frm): raise TimeoutError("tc timeout")
    signal.signal(signal.SIGALRM, _alarm)
    signal.alarm(15)
    import trajectory_check
    add(f"tc fns: {[k for k in dir(trajectory_check) if not k.startswith('_')]}")
    if hasattr(trajectory_check, "check"):
        add(f"tc.check sig: {inspect.signature(trajectory_check.check)}")
    for lbl, path in [("best_run", "/lab/seed/best_run.pkl"), ("to_run", "/lab/seed/to_run.pkl")]:
        r = load_res(path)
        res_tc = trajectory_check.check(lab.task, plan, r)
        add(f"TC {lbl}: {res_tc}")
    signal.alarm(0)
except Exception:
    signal.alarm(0)
    add("ERR3: " + traceback.format_exc().splitlines()[-1])

with open("/lab/t18_out.txt", "w") as f:
    f.write("\n".join(out))
with open("/lab/t18_full.txt", "w") as f:
    f.write("\n".join(full))

txt = "\n".join(out)
print(f"OUT_LEN={len(txt)}")
if len(txt) <= 3350:
    print(txt, flush=True)
else:
    print(txt[:3350], flush=True)
