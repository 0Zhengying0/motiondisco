import os, json, pickle, glob, inspect
import numpy as np
import pinocchio as pin
import faro, lab, to_eval, to_warm_start

print("=== 1. LAB & HISTORY ===")
print("/lab:", sorted(os.listdir("/lab")))
for d in sorted(glob.glob("/history/*/*")):
    rp = os.path.join(d, "report.json")
    if os.path.exists(rp):
        with open(rp) as f:
            r = json.load(f)
        kv = (r.get("kso") or {}).get("max_violation")
        tv = (r.get("to") or {}).get("max_violation")
        print(f"{d[9:]}: acc={r.get('accepted')} stg={r.get('stage')} m={r.get('modes')} kso={kv} to={tv}")

print("=== 2. 0006/0000 REPORT & MODES ===")
with open("/history/0006/0000/report.json") as f:
    r6 = json.load(f)
to6 = r6.get("to") or {}
print("to6:", {k: v for k, v in to6.items() if k != "violations"})
for v in (to6.get("violations") or [])[:12]:
    print(" V:", v.get("mode"), v.get("subject"), v.get("family"), round(v.get("value", 0), 4), v.get("unit"), v.get("other"), v.get("raw"))

with open("/history/0006/0000/to_run.pkl", "rb") as f:
    tr6 = pickle.load(f)
res6 = tr6["results"]
cms6 = tr6["contact_mode_seq"]
print("t_scale:", np.round(res6.get("t_scale", []), 3).tolist())
tau_all = res6.get("torques")
tlim = np.array(res6.get("torque_limit", []))
print("tau type/shape:", type(tau_all).__name__, np.shape(tau_all) if not isinstance(tau_all, dict) else {k: np.shape(v) for k, v in tau_all.items()}, "tlim:", tlim.shape)
if isinstance(tau_all, dict):
    tau_arr = np.array(tau_all[lab.task.robot_id])
else:
    tau_arr = np.array(tau_all)
if isinstance(cms6, dict):
    nm = len(next(iter(cms6.values())))
    for m in range(nm):
        row = {k: cms6[k][m] for k in cms6}
        seg = tau_arr[m*20:(m+1)*20] if tau_arr.shape[0] >= nm*20 else tau_arr[:, m*20:(m+1)*20].T
        rat = float(np.max(np.abs(seg) / np.maximum(tlim, 1e-6))) if len(tlim) else 0.0
        print(f" m{m:02d} tr={rat:.2f} {row}")

print("=== 3. ROBOT FRAMES & LIMITS ===")
rob = lab.task.scene.robots[lab.task.robot_id]
pm, pd = rob.pin_model, rob.pin_model.createData()
q0 = np.array(res6["robot_xs"][lab.task.robot_id])[0]
pin.framesForwardKinematics(pm, pd, q0)
for fn in ("pelvis", "torso_link", "l_foot", "r_foot", "l_wrist", "r_wrist", "left_sole", "right_sole", "left_ee", "right_ee"):
    if pm.existFrame(fn):
        print(f" {fn}: {np.round(pd.oMf[pm.getFrameId(fn)].translation, 3).tolist()}")
print("q_min:", np.round(rob.q_min, 2).tolist())
print("q_max:", np.round(rob.q_max, 2).tolist())
print("tau_max:", np.round(rob.tau_max, 1).tolist())

print("=== 4. LAB.SUBMIT & TO_WARM_START ===")
print(inspect.getsource(lab.submit).strip())
print("build_guess:", inspect.signature(to_warm_start.build_guess))
print("\n".join(inspect.getsource(to_warm_start.build_guess).splitlines()[:25]))
