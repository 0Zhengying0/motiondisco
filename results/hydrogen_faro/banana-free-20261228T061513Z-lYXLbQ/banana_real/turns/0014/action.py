import json, os, pickle, inspect
import numpy as np
import faro, to_eval, lab

print("=== 1. LAB.PY (1..105) ===")
with open(lab.__file__) as f:
    for i, l in enumerate(f.read().splitlines()[:105], 1):
        print(f"lab:{i:3d}: {l}")

print("\n=== 2. ROB_CONSTR_FACTORY WRENCH CONE ===")
rcf_py = os.path.join(os.path.dirname(faro.__file__), "ocp", "moto_contact", "rob_constr_factory.py")
with open(rcf_py) as f:
    lines = f.read().splitlines()
for i, l in enumerate(lines[:145], 1):
    if l.strip():
        print(f"rcf:{i:3d}: {l}")

print("\n=== 3. TO_EVAL KEY FUNCTIONS (170..390) ===")
with open(to_eval.__file__) as f:
    tlines = f.read().splitlines()
for i, l in enumerate(tlines, 1):
    if 170 <= i <= 390 and (
        "def " in l or "cache" in l.lower() or "build" in l.lower()
        or "warm" in l.lower() or "presolve" in l.lower()
        or "kso" in l.lower() or "guess" in l.lower()
        or "segment" in l.lower() or "repair" in l.lower()
        or "Acados" in l or "compile" in l.lower()
    ):
        print(f"te:{i:3d}: {l}")

print("\n=== 4. 0006/0000 PLAN + KSO POSES (ALL MODES) ===")
h6 = "/history/0006/0000"
with open(os.path.join(h6, "plan.json")) as f:
    p6 = json.load(f)
with open(os.path.join(h6, "ik_run.pkl"), "rb") as f:
    ik6 = pickle.load(f)["results"]
with open(os.path.join(h6, "report.json")) as f:
    rep6 = json.load(f)
print("rep6 summary:", {k: rep6.get(k) for k in ("accepted", "stage", "modes", "kso", "physics", "final_targets", "error")})
if "to" in rep6:
    print("rep6 to keys:", {k: v for k, v in rep6["to"].items() if k != "violations"})

k_rxs = np.array(ik6["robot_xs"][lab.task.robot_id])
k_cxs = np.array(ik6["obj_xs"]["crate"])
print(f"k_rxs shape={k_rxs.shape} k_cxs shape={k_cxs.shape}")
print(f"k0: r={np.round(k_rxs[0,:7],3).tolist()} c={np.round(k_cxs[0,:7],3).tolist()}")
for m in range(len(p6["left_sole"])):
    km = min(m + 1, len(k_rxs) - 1)
    print(
        f"m={m:2d} LS={str(p6['left_sole'][m]):6s} RS={str(p6['right_sole'][m]):6s} "
        f"LE={str(p6['left_ee'][m]):6s} RE={str(p6['right_ee'][m]):6s} C={str(p6['crate'][m]):9s} | "
        f"Kr={np.round(k_rxs[km,:7],3).tolist()} KC={np.round(k_cxs[km,:7],3).tolist()}"
    )

print("\n=== 5. HISTORY & LAB FILES ===")
for t in sorted(os.listdir("/history")):
    p = os.path.join("/history", t)
    if os.path.isdir(p):
        subs = [s for s in sorted(os.listdir(p)) if os.path.isdir(os.path.join(p, s))]
        print(f"history/{t}: {subs}")
print("lab:", sorted(os.listdir("/lab")) if os.path.exists("/lab") else "none")
