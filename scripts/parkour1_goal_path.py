"""Compare direct and staged box targets; keep the original pelvis target throughout."""
from dataclasses import replace
import json
import pickle
import sys
from pathlib import Path
from unittest.mock import patch

import numpy as np
import ik_eval
from _task_loader import load_task
from parkour1_g21_placement import apply_prefix
from shinka.performance import configured_seed, derive_seed, seed_python_numpy
from to_eval import solve_to


def run(arm, output):
    fractions = {"direct": [1.0], "staged": [0.25, 0.5, 0.75, 1.0]}[arm]
    dest = output / arm
    dest.mkdir()
    inputs = output / "inputs"
    plan = {key: [tuple(v) for v in values] for key, values in json.loads(
        (inputs / "table.json").read_text()).items()}
    task = load_task()
    original = task.terminal_goal
    assert original.kso == original.to == "hard" and all(len(seq) == 27 for seq in plan.values())
    assert all(plan[key][-1] == tuple(value) for key, value in task.discrete_goal.items())
    target = original.objects["white_box"]
    with (inputs / "trajectory.pkl").open("rb") as f:
        last = pickle.load(f)
    start = np.array(last["obj_xs"]["white_box"][-1, :3])
    seed = derive_seed(configured_seed(), "evaluation", 21)
    record = dict(arm=arm, seed=seed, max_kso_attempts=8, steps=[], full_kso=False, to="not_run")
    def save():
        tmp = dest / "summary.tmp"
        tmp.write_text(json.dumps(record, indent=2) + "\n")
        tmp.replace(dest / "summary.json")
    save()
    used = 0
    for frac in fractions:
        xyz = (1 - frac) * start + frac * target.value
        goal = original if frac == 1 else replace(original, objects={"white_box": replace(target, xyz=xyz)})
        selected = replace(task, terminal_goal=goal)
        seed_python_numpy(seed)
        ik_eval._pools["hard"] = None
        previous = {"robots": last["robot_xs"], "objects": last["obj_xs"]}
        def initialize(kso, cms):
            assert kso.terminal_goal is goal
            apply_prefix(kso, previous, 27)
        limit = 8 - used if frac == 1 else 2
        with patch.object(ik_eval, "load_task", return_value=selected), \
             patch.object(ik_eval.kso_warm_start, "apply", initialize), \
             patch.object(ik_eval, "_run_ik_once", wraps=ik_eval._run_ik_once) as counter:
            cost, solved, err = ik_eval._solve_with_retries(plan, 27, "hard", limit)
        used += counter.call_count
        ok = cost is not False and err is None
        step = dict(fraction=frac, target_xyz=xyz.tolist(), feasible=ok, attempts=counter.call_count,
                    error=err, failed_solves=ik_eval._pooled(ik_eval._failed_attempts[(27,"hard")]))
        record["steps"].append(step)
        save()
        if err or (ok and solved is None):
            raise RuntimeError(err or "Feasible KSO returned no trajectory")
        if not ok:
            return
        last = solved
        step["achieved_xyz"] = np.asarray(last["obj_xs"]["white_box"][-1,:3]).tolist()
        with (dest / f"kso_{int(100*frac)}.pkl").open("wb") as f:
            pickle.dump(last, f)
        save()
    record.update(full_kso=True, to="running")
    save()
    try:
        to = solve_to(task, plan, kso_results=last, segment_modes=0)
        record.update(to="converged" if to.converged else "not_converged",
                      to_status=int(to.status), goal=to.goal, to_valid=bool(to.valid))
        with (dest / "to_run.pkl").open("wb") as f:
            pickle.dump({"results": to.results, "contact_mode_seq":plan}, f)
    except Exception as exc:
        record.update(to="error", error=str(exc))
        raise
    finally:
        save()


if __name__ == "__main__":
    run(sys.argv[1], Path(sys.argv[2]).resolve())
