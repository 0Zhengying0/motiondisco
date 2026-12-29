import os, json, pickle, inspect, glob
import numpy as np
import pinocchio as pin
import faro, lab, to_eval, to_warm_start

rob = lab.task.scene.robots[lab.task.robot_id]
pm, pd = rob.pin_model, rob.pin_model.createData()
print("1. SCENE/ROB:", f"nq={rob.nq} nv={rob.nv} nj={rob.nj} mass={rob.mass:.2f} h={rob.default_standing_height:.3f}")
for i, jn in enumerate(rob.joint_names):
    print(f" j{i:02d} {jn:22s} q=[{rob.q_min[i]:5.2f},{rob.q_max[i]:5.2f}] tau={rob.tau_max[i]:5.1f} vel={rob.vel_max[i]:4.1f}")

print("2. LAB.PY & TO_WARM_START:")
for fn in (lab.append_mode, lab.walk, lab.probe, lab.optimize):
    print(f"--- {fn.__name__} ---\n" + inspect.getsource(fn).strip())
print("--- build_guess ---")
print("\n".join(inspect.getsource(to_warm_start.build_guess).splitlines()[:55]))

print("3. POWER_LIMIT & MU:")
for path in glob.glob(os.path.dirname(faro.__file__) + "/**/*.py", recursive=True):
    with open(path) as f:
        txt = f.read()
    if "Power_limit" in txt or "linearized_friction_cone" in txt:
        lines = txt.splitlines()
        for idx, l in enumerate(lines):
            if "Power_limit" in l or "def linearized_friction_cone" in l:
                s = max(0, idx - 2)
                e = min(len(lines), idx + 10)
                print(f"  {os.path.relpath(path, os.path.dirname(faro.__file__))}:{idx+1}")
                for k in range(s, e):
                    print(f"    {lines[k]}")
for bname, bobj in lab.task.scene.bodies.items():
    print(f"  body {bname}: mu={getattr(bobj, 'mu', getattr(bobj, 'friction', None))}, half_ext={getattr(bobj, 'half_extents', None)}, mass={getattr(bobj, 'mass', None)}")

print("4. 0006/0000 KSO vs TO & ALL VIOLATIONS:")
with open("/history/0006/0000/report.json") as f:
    r6 = json.load(f)
from collections import defaultdict
vg = defaultdict(list)
for v in (r6.get("to") or {}).get("violations", []):
    vg[(v.get("mode"), v.get("subject"), v.get("family"), v.get("other", ""))].append(v.get("value", 0.0))
for k, vals in sorted(vg.items(), key=lambda kv: -max(kv[1])):
    print(f"  viol m{k[0]:02d} {k[1]} {k[2]}({k[3]}): n={len(vals)} max={max(vals):.4f}")

ik6 = lab.previous(6, 0, "ik")
with open("/history/0006/0000/to_run.pkl", "rb") as f:
    tr6 = pickle.load(f)
to6 = tr6["results"]
cms6 = tr6["contact_mode_seq"]
r_kso = np.array(ik6["robot_xs"][lab.task.robot_id])
c_kso = np.array(ik6["obj_xs"]["crate"])
r_to = np.array(to6["robot_xs"][lab.task.robot_id])
c_to = np.array(to6["obj_xs"]["crate"])
tau6 = np.array(to6["torques"][lab.task.robot_id])
tlim = np.array(rob.tau_max)
print(f"  r_kso shape={r_kso.shape} r_to shape={r_to.shape} tau6 shape={tau6.shape}")
nm = len(next(iter(cms6.values())))
for m in range(nm):
    row = {k: cms6[k][m] for k in cms6}
    ki = min(m + 1, len(r_kso) - 1)
    ti = min((m + 1) * 20, len(r_to) - 1)
    seg = tau6[m*20:(m+1)*20]
    rat = float(np.max(np.abs(seg) / np.maximum(tlim, 1e-6))) if len(seg) else 0.0
    print(f"  m{m:02d} tr={rat:.2f} rk={np.round(r_kso[ki,:3],2).tolist()} rt={np.round(r_to[ti,:3],2).tolist()} ck={np.round(c_kso[ki,:3],2).tolist()} ct={np.round(c_to[ti,:3],2).tolist()} {row}")

print("5. KINEMATICS & CACHES:")
q0 = r_to[0]
pin.framesForwardKinematics(pm, pd, q0)
for fn in ("pelvis", "torso_link", "l_foot", "r_foot", "l_wrist", "r_wrist", "left_sole", "right_sole", "left_ee", "right_ee", "left_shoulder_pitch_link", "right_shoulder_pitch_link"):
    if pm.existFrame(fn):
        print(f"  {fn}: p={np.round(pd.oMf[pm.getFrameId(fn)].translation, 3).tolist()}")
print("  /lab/moto_gen:", os.listdir("/lab/moto_gen") if os.path.exists("/lab/moto_gen") else None)
print("  /lab/solvers:", os.listdir("/lab/solvers") if os.path.exists("/lab/solvers") else None)
