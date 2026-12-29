import inspect, json, pickle, traceback
import numpy as np

sec_a, sec_b, sec_c = [], [], []

# Part A: unread tail of /lab/t18_out.txt (TC, best_run/to_run wrenches/torques, fcf)
try:
    with open("/lab/t18_out.txt") as f:
        t18 = f.read()
    if "TC best_run:" in t18:
        sec_a.append(t18[t18.find("TC best_run:"):])
    if "=== best_run" in t18:
        i0 = t18.find("=== best_run")
        i1 = t18.find("tc fns:") if "tc fns:" in t18 else (t18.find("TC best_run:") if "TC best_run:" in t18 else len(t18))
        sec_a.append(t18[i0:i1].strip())
    if "--- fcf." in t18:
        i0 = t18.find("--- fcf.")
        i1 = t18.find("=== best_run", i0)
        fcf_txt = t18[i0:i1 if i1 != -1 else len(t18)]
        for ln in fcf_txt.splitlines():
            if ln.startswith("--- fcf.") or any(k in ln for k in ("def ", "mu", "force", "normal", "cone", "tau", "cop", "return", "constr", "abs", "sqrt", "<=", ">=")):
                sec_a.append(ln[:105])
except Exception:
    sec_a.append("ERR_A: " + traceback.format_exc())

# Part B: key functions from to_eval (warm-start, solve, weights, routing)
try:
    import to_eval
    def dump_fn(name, max_l=30):
        fn = getattr(to_eval, name)
        lines = inspect.getsource(fn).splitlines()
        out, in_doc = [f"FN {name}:"], False
        for ln in lines:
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
            out.append(ln.rstrip()[:115])
            if len(out) >= max_l:
                out.append(" ...")
                break
        return out
    for fn_name, ml in [("_set_warm_start", 35), ("_solve_problem", 25), ("_route_seeded", 22), ("solve_to", 25)]:
        if hasattr(to_eval, fn_name):
            sec_b.extend(dump_fn(fn_name, ml))
except Exception:
    sec_b.append("ERR_B: " + traceback.format_exc())

# Part C: make_ocp_weights & best_iterate inspection
try:
    from faro.cost.state_ctrl_cost import make_ocp_weights
    import lab
    sec_c.append(f"make_ocp_weights sig={inspect.signature(make_ocp_weights)}")
    try:
        w = make_ocp_weights(lab.task.scene)
        sec_c.append(f"default_weights={json.dumps(w, default=str)}")
    except Exception as e:
        sec_c.append(f"weights_call_err={e}")
        sec_c.append(inspect.getsource(make_ocp_weights)[:600])
    with open("/lab/seed/to_run.pkl", "rb") as f:
        tr = pickle.load(f)
    res = tr["results"] if isinstance(tr, dict) and "results" in tr else tr
    bi = res.get("best_iterate")
    if isinstance(bi, dict):
        sec_c.append(f"best_iterate keys={list(bi.keys())}")
        for k in ("prim_inf", "dual_inf", "cost", "iter", "max_violation", "status"):
            if k in bi:
                sec_c.append(f"  bi.{k}={bi[k]}")
    else:
        sec_c.append(f"best_iterate type={type(bi)}")
except Exception:
    sec_c.append("ERR_C: " + traceback.format_exc())

full_txt = "\n".join(["=== SEC A ==="] + sec_a + ["=== SEC B ==="] + sec_b + ["=== SEC C ==="] + sec_c)
with open("/lab/t19_out.txt", "w") as f:
    f.write(full_txt)

a_str = "\n".join(sec_a)
b_str = "\n".join(sec_b)
c_str = "\n".join(sec_c)
print(f"LENS A={len(a_str)} B={len(b_str)} C={len(c_str)}")
print("---A---\n" + a_str[:1450])
print("---B---\n" + b_str[:1350])
print("---C---\n" + c_str[:500], flush=True)
