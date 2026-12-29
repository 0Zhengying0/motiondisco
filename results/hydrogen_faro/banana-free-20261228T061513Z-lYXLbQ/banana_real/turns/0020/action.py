import os, json, pickle
from collections import defaultdict
import numpy as np
import pinocchio as pin
import lab, faro, to_eval

rob = lab.task.scene.robots[lab.task.robot_id]
scene = lab.task.scene
print("SCENE:", [a for a in dir(scene) if not a.startswith("_")])
for attr in ("env_objects", "statics", "objects", "obstacles"):
    if hasattr(scene, attr):
        d = getattr(scene, attr)
        if isinstance(d, dict):
            for k, v in d.items():
                mu = getattr(v, "mu", getattr(v, "friction", None))
                print(f" {attr}.{k}: mu={mu} mass={getattr(v,'mass',None)} he={getattr(v,'half_extents',None)}")
for a in ("mu", "friction", "default_mu", "contact_mu"):
    if hasattr(scene, a):
        print(f" scene.{a}={getattr(scene, a)}")
print("ROB attrs:", {a: getattr(rob, a) for a in dir(rob) if any(k in a for k in ("mu", "fric", "patch", "ee", "sole")) and not a.startswith("_")})

with open("/history/0006/0000/report.json") as f:
    r6 = json.load(f)
vg = defaultdict(list)
for v in (r6.get("to") or {}).get("violations", []):
    vg[(v.get("mode"), v.get("subject"), v.get("family"), v.get("other", ""))].append(v.get("value", 0.0))
print(f"ALL 0006/0000 TO VIOLATIONS ({len(vg)} groups, total={len((r6.get('to') or {}).get('violations', []))}):")
for k, vals in sorted(vg.items()):
    print(f" m{k[0]:02d} {k[1]} {k[2]}({k[3]}): n={len(vals)} max={max(vals):.4f}")

ik6 = lab.previous(6, 0, "ik")
with open("/history/0006/0000/to_run.pkl", "rb") as f:
    tr6 = pickle.load(f)
to6 = tr6["results"]
cms6 = tr6["contact_mode_seq"]
rk = np.array(ik6["robot_xs"][lab.task.robot_id])
ck = np.array(ik6["obj_xs"]["crate"])
rt = np.array(to6["robot_xs"][lab.task.robot_id])
ct = np.array(to6["obj_xs"]["crate"])
tau6 = np.array(to6["torques"][lab.task.robot_id])
tscale = np.array(to6["t_scale"])
tlim = np.array(rob.tau_max)
vlim = np.array(rob.vel_max)
slope = tlim / vlim
nm = len(next(iter(cms6.values())))
print(f"0006 MODES (nm={nm}, rk={rk.shape}, rt={rt.shape}, tau={tau6.shape}):")
for m in range(nm):
    row = {k: cms6[k][m] for k in cms6}
    ki = min(m + 1, len(rk) - 1)
    ti = min((m + 1) * 20, len(rt) - 1)
    seg_tau = tau6[m*20:(m+1)*20]
    seg_v = rt[m*20:(m+1)*20, rob.nq + 6 : rob.nq + 6 + rob.nj]
    p_pos = np.max(np.abs(seg_tau + slope * seg_v) / tlim, axis=0)
    p_neg = np.max(np.abs(seg_tau - slope * seg_v) / tlim, axis=0)
    pmax = np.maximum(p_pos, p_neg)
    jmax = int(np.argmax(pmax))
    ts = tscale[m*20:(m+1)*20]
    print(f" m{m:02d} pwr={pmax[jmax]:.2f}({rob.joint_names[jmax]}) ts=[{ts.min():.2f},{ts.max():.2f}] rk={np.round(rk[ki,:3],2).tolist()} rt={np.round(rt[ti,:3],2).tolist()} ck={np.round(ck[ki,:3],2).tolist()} ct={np.round(ct[ti,:3],2).tolist()} {row}")

pm, pd = rob.pin_model, rob.pin_model.createData()
pin.framesForwardKinematics(pm, pd, rt[0, :rob.nq])
for fr in pm.frames:
    if any(k in fr.name for k in ("pelvis", "torso", "sole", "ee", "wrist", "shoulder", "ankle", "knee", "hip")):
        p = pd.oMf[pm.getFrameId(fr.name)].translation
        print(f" F {fr.name}: {np.round(p, 3).tolist()}")
print("/lab/solvers:", os.listdir("/lab/solvers") if os.path.exists("/lab/solvers") else None)
if os.path.exists("/lab/kin_full.pkl"):
    with open("/lab/kin_full.pkl", "rb") as f:
        kf = pickle.load(f)
    print("kin_full:", type(kf).__name__, list(kf.keys()) if isinstance(kf, dict) else len(kf))
