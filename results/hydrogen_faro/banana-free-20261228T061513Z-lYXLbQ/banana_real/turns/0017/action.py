import os, json, pickle, inspect
import numpy as np
import pinocchio as pin
import faro, lab, to_eval
from faro.ocp.moto_contact import rob_constr_factory as rcf

print("=== 1. LAB.PY SOURCE (COMPACT) ===")
with open(lab.__file__) as f:
    for i, l in enumerate(f.read().splitlines(), 1):
        s = l.strip()
        if s and not s.startswith("#") and not s.startswith('"""'):
            if any(k in l for k in ("def ", "os.environ", "solve_to", "check_plan", "warm", "presolve", "return ")):
                print(f"L{i}: {l[:115]}")

print("=== 2. EFC & STICK_FRIC ===")
print("EFC:", " | ".join(l.strip() for l in inspect.getsource(rcf.ee_patch_env_force_constr).splitlines() if l.strip()))
for fn_name in ("stick_fric_func", "sliding_fric_func"):
    if hasattr(rcf.RobConstrFactory, fn_name):
        pass
print("RobConstrFactory methods:", [m for m in dir(rcf.RobConstrFactory) if "fric" in m or "ee" in m or "wrench" in m])

print("=== 3. 0006/0000 REPORT VIOLATIONS ===")
with open("/history/0006/0000/report.json") as f:
    r6 = json.load(f)
to6 = r6.get("to") or {}
print("to6 summary:", {k: v for k, v in to6.items() if k != "violations"})
for v in (to6.get("violations") or [])[:15]:
    print("  V:", v)

print("=== 4. ROBOT LIMITS & FRAMES ===")
rob = lab.task.scene.robots[lab.task.robot_id]
print(f"nq={rob.nq} nv={rob.nv} nj={rob.nj} mass={rob.mass:.2f} standing_h={rob.default_standing_height:.3f}")
print("joints:", list(zip(rob.joint_names, np.round(rob.tau_max, 1).tolist(), np.round(rob.vel_max, 1).tolist())))
pm = rob.pin_model
pd = pm.createData()
q0 = np.array(lab.task.scene.robots[lab.task.robot_id].pin_model.referenceConfigurations["half_sitting"]) if False else np.array(lab.task.raw_scene["robot_initial_q"] if hasattr(lab.task, "raw_scene") else lab.task.scene.robot_initial_q if hasattr(lab.task.scene, "robot_initial_q") else [0.0]*rob.nq)
try:
    with open("/history/0006/0000/to_run.pkl", "rb") as f:
        res6 = pickle.load(f)["results"]
    q0 = np.array(res6["robot_xs"][lab.task.robot_id])[0]
except Exception as e:
    print("q0 load err:", e)
pin.framesForwardKinematics(pm, pd, q0)
fnames = [fr.name for fr in pm.frames if any(k in fr.name for k in ("foot", "sole", "wrist", "ee", "hand", "shoulder", "pelvis", "torso"))]
for fn in fnames:
    fid = pm.getFrameId(fn)
    p = pd.oMf[fid].translation
    print(f"  frame {fn}: pos={np.round(p, 3).tolist()}")

print("=== 5. LAB FILES & SCENE MU ===")
print("/lab:", os.listdir("/lab"))
if os.path.exists("/lab/kin_full.pkl"):
    with open("/lab/kin_full.pkl", "rb") as f:
        kf = pickle.load(f)
    print("kin_full keys:", list(kf.keys()) if isinstance(kf, dict) else type(kf))
for bname, bobj in lab.task.scene.bodies.items():
    print(f"  body {bname}: attrs={ {a: getattr(bobj, a) for a in dir(bobj) if not a.startswith('_') and a in ('mu', 'friction', 'mass', 'half_extents', 'movable')} }")
