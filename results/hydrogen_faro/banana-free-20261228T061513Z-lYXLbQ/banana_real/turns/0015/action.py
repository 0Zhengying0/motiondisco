import os, json, pickle, inspect
import numpy as np
import faro, lab, ik_eval, to_eval

out = []
def p(s=""):
    print(s)
    out.append(s)

p("=== 1. LAB.PY (1..100 non-empty) ===")
with open(lab.__file__) as f:
    for i, l in enumerate(f.read().splitlines()[:100], 1):
        if l.strip():
            p(f"lab:{i}: {l}")

p("=== 2. EE_PATCH_ENV_FORCE_CONSTR ===")
from faro.ocp.moto_contact import rob_constr_factory as rcf
src = inspect.getsource(rcf.ee_patch_env_force_constr)
for l in src.splitlines():
    if l.strip():
        p("efc: " + l)

p("=== 3. IK_EVAL SOLVE / SEED ===")
with open(ik_eval.__file__) as f:
    ilines = f.read().splitlines()
for i, l in enumerate(ilines, 1):
    if any(k in l for k in ["def ", "kso", "seed", "guess", "init", "max_violation", "solve"]):
        if l.strip() and not l.strip().startswith("#"):
            p(f"ik:{i}: {l[:110]}")

p("=== 4. TO_EVAL (343..490 compact) ===")
with open(to_eval.__file__) as f:
    tlines = f.read().splitlines()
for i in range(342, min(len(tlines), 490)):
    l = tlines[i]
    if l.strip() and not l.strip().startswith("#"):
        if any(k in l for k in ["def ", "codegen", "seed", "MOTO_GEN", "guess", "WARM", "warm", "presolve", "kso", "build", "solve("]):
            p(f"te:{i+1}: {l[:110]}")

p("=== 5. EE CONFIG & 0006 MODE 4 VIOL ===")
rob = lab.task.scene.robots[lab.task.robot_id]
for name, ee in rob.ee_dict.items():
    p(f"EE {name}: frame={getattr(ee,'frame_name',None)} bnds={getattr(ee,'p_bnds',None)} mu={getattr(ee,'mu',None)}")
p(f"crate mu? scene attrs: {[a for a in dir(lab.task.scene) if 'mu' in a.lower() or 'fric' in a.lower()]}")
with open("/history/0006/0000/to_run.pkl", "rb") as f:
    res6 = pickle.load(f)["results"]
for ee in ["left_ee", "right_ee"]:
    W = np.array(res6["rob_Ws"][lab.task.robot_id][ee])
    for m in [4, 5, 6, 7]:
        wm = W[m*20:(m+1)*20]
        p(f"m={m} {ee} min={np.round(wm.min(0),1).tolist()} max={np.round(wm.max(0),1).tolist()}")

if os.path.exists("/lab/kin_full.pkl"):
    with open("/lab/kin_full.pkl", "rb") as f:
        kf = pickle.load(f)
    p(f"kin_full: keys={list(kf.keys()) if isinstance(kf,dict) else type(kf)} len_rxs={len(kf['robot_xs'][lab.task.robot_id]) if isinstance(kf,dict) and 'robot_xs' in kf else None}")
if os.path.exists("/history/0003/0000/report.json"):
    with open("/history/0003/0000/report.json") as f:
        r3 = json.load(f)
    p(f"0003/0000: stage={r3.get('stage')} modes={r3.get('modes')} kso={r3.get('kso',{}).get('max_violation')} to={r3.get('to',{}).get('max_violation') if r3.get('to') else None}")

with open("/lab/diag_t15.txt", "w") as f:
    f.write("\n".join(out))
