import os, json, pickle, inspect
import numpy as np
import faro, lab, to_eval
from faro.ocp.moto_contact import rob_constr_factory as rcf

print("=== 1. LAB.PY HELPERS ===")
for fn in (lab.get_initial_mode, lab.append_mode, lab.walk, lab.submit, lab.probe):
    print(inspect.getsource(fn).rstrip())

print("=== 2. EFC & ROB PATCH/FRIC CONFIG ===")
print(inspect.getsource(rcf.ee_patch_env_force_constr).rstrip())
rob = lab.task.scene.robots[lab.task.robot_id]
attrs = [a for a in dir(rob) if not a.startswith("_")]
print("rob attrs:", attrs)
for a in attrs:
    if any(k in a.lower() for k in ("ee", "sole", "foot", "patch", "bnd", "mu", "fric", "contact", "frame")):
        v = getattr(rob, a)
        if not callable(v):
            print(f"  rob.{a} = {v}")

print("=== 3. TO_EVAL CONFIG & SOLVE_PROBLEM ===")
with open(to_eval.__file__) as f:
    tlines = f.read().splitlines()
cfg = [l.strip() for l in tlines[:165] if l.strip() and not l.strip().startswith("#") and "=" in l and not l.startswith(" ")]
print("to_eval cfg:", " | ".join(cfg))
print(inspect.getsource(to_eval._solve_problem).splitlines()[:35])

print("=== 4. 0006/0000 TO_RUN.PKL & 0003/0000 ===")
with open("/history/0006/0000/to_run.pkl", "rb") as f:
    tr6 = pickle.load(f)
print("tr6 keys:", list(tr6.keys()), "info:", tr6.get("info"))
res6 = tr6["results"]
print("res6 keys:", list(res6.keys()))
rxs6 = np.array(res6["robot_xs"][lab.task.robot_id])
cxs6 = np.array(res6["obj_xs"]["crate"])
Ws6 = res6["rob_Ws"][lab.task.robot_id]
print("Ws6 keys:", list(Ws6.keys()))
for m in range(20):
    i0, i1 = m * 20, (m + 1) * 20
    re_w = np.array(Ws6["right_ee"])[i0:i1]
    le_w = np.array(Ws6["left_ee"])[i0:i1]
    ls_w = np.array(Ws6["left_sole"])[i0:i1]
    rs_w = np.array(Ws6["right_sole"])[i0:i1]
    print(
        f"m{m:02d} r={np.round(rxs6[i1,:3],2).tolist()} c={np.round(cxs6[i1,:3],2).tolist()} "
        f"RE={np.round(re_w.min(0)[:3],1).tolist()}..{np.round(re_w.max(0)[:3],1).tolist()} "
        f"LE={np.round(le_w.min(0)[:3],1).tolist()}..{np.round(le_w.max(0)[:3],1).tolist()} "
        f"LSz=[{ls_w[:,2].min():.0f},{ls_w[:,2].max():.0f}] RSz=[{rs_w[:,2].min():.0f},{rs_w[:,2].max():.0f}]"
    )
if os.path.exists("/history/0003/0000/report.json"):
    with open("/history/0003/0000/report.json") as f:
        r3 = json.load(f)
    print("0003 report:", {k: r3.get(k) for k in ("accepted", "stage", "modes", "error")}, "kso:", r3.get("kso"), "to:", {k: v for k, v in (r3.get("to") or {}).items() if k != "violations"})
