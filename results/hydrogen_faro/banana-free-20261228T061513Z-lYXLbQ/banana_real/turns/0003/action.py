import inspect
import pickle
import numpy as np
import ik_eval
import to_eval
from lab import *

# Compact inspection of solver configuration & goal handling
print("=== IK_EVAL SUMMARY ===")
for fn in ["_make_kso_task", "_solve_kso"]:
    if hasattr(ik_eval, fn):
        src = inspect.getsource(getattr(ik_eval, fn))
        print(f"--- {fn} ({len(src.splitlines())} lines) ---")
        print("\n".join(src.splitlines()[:45]))

print("\n=== TO_EVAL SUMMARY ===")
for fn in ["_build_problem", "_solve_problem"]:
    if hasattr(to_eval, fn):
        src = inspect.getsource(getattr(to_eval, fn))
        print(f"--- {fn} ({len(src.splitlines())} lines) ---")
        print("\n".join(src.splitlines()[:55]))

def build_full_plan(first_foot="right_sole", second_foot="left_sole"):
    p = get_initial_mode()
    # 1-4: floor -> crate
    append_mode(p, **{first_foot: ()})
    append_mode(p, **{first_foot: (14, 1)})
    append_mode(p, **{second_foot: ()})
    append_mode(p, **{second_foot: (14, 1)})
    # 5-8: crate -> table_short
    append_mode(p, **{first_foot: ()})
    append_mode(p, **{first_foot: (2, 1)})
    append_mode(p, **{second_foot: ()})
    append_mode(p, **{second_foot: (2, 1)})
    # 9-12: grasp crate on floor, lift, place on table_short, release
    append_mode(p, left_ee=(15, 1), right_ee=(17, 1))
    append_mode(p, crate=())
    append_mode(p, crate=(6, 2, 1))
    append_mode(p, left_ee=(), right_ee=())
    # 13-16: table_short -> crate (now on table_short)
    append_mode(p, **{first_foot: ()})
    append_mode(p, **{first_foot: (14, 1)})
    append_mode(p, **{second_foot: ()})
    append_mode(p, **{second_foot: (14, 1)})
    # 17: grasp banana
    append_mode(p, left_ee=(9, 1), right_ee=(11, 1))
    return p

p_full = build_full_plan()
print(f"\n=== PROBING FULL PLAN ({len(p_full['left_sole'])} modes) ===")
ok, kin, metrics, solver = probe(p_full, terminal=True)
print(f"p_full KSO: ok={ok}, max_violation={metrics['max_violation']:.6f}")
for k, v in metrics.items():
    if k != "max_violation":
        print(f"  metric {k}: {v}")

if kin and "robot_xs" in kin:
    rxs = np.array(kin["robot_xs"][task.robot_id])
    cxs = np.array(kin["obj_xs"]["crate"])
    print(f"Keyframes ({len(rxs)}):")
    for i in range(len(rxs)):
        print(f"  k={i:2d}: rob_xyz={np.round(rxs[i, :3], 4)}, crate_xyz={np.round(cxs[i, :3], 4)}")
    with open("/lab/kin_full.pkl", "wb") as f:
        pickle.dump(kin, f)

if ok:
    submit(p_full, kso=kin, warm="pose", seconds=1.0, iterations=300, hard_to=True)
else:
    print("p_full failed KSO; testing left-first and 18+mode variants...")
    p_left = build_full_plan("left_sole", "right_sole")
    ok2, kin2, m2, _ = probe(p_left, terminal=True, solver=solver)
    print(f"p_left KSO: ok={ok2}, max_violation={m2['max_violation']:.6f}")
    if ok2:
        with open("/lab/kin_left.pkl", "wb") as f:
            pickle.dump(kin2, f)
        submit(p_left, kso=kin2, warm="pose", seconds=1.0, iterations=300, hard_to=True)
    else:
        best_p, best_kin, best_m = (p_full, kin, metrics) if metrics["max_violation"] <= m2["max_violation"] else (p_left, kin2, m2)
        print(f"Submitting best attempt (viol={best_m['max_violation']:.6f}) to inspect or try seeding next turn.")
        submit(best_p, kso=best_kin, warm="pose", seconds=1.0, iterations=300, hard_to=True)
