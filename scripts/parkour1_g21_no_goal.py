"""Remove terminal targets and probe the suffix from the archived mode-21 solution."""
import json
import pickle
import sys
from pathlib import Path
from unittest.mock import patch

import numpy as np
import ik_eval
from _task_loader import load_task
from parkour1_g21_placement import apply_prefix
from plan_checks import schedule_errors
from shinka.performance import configured_seed, derive_seed, seed_python_numpy


def run(output):
    inputs = output / "inputs"
    dest = output / "target_side"
    dest.mkdir()
    raw = json.loads((inputs / "table.json").read_text())
    plan = {key: [tuple(v) for v in seq] for key, seq in raw.items()}
    task = load_task()
    if ({len(seq) for seq in plan.values()} != {27} or schedule_errors(plan)
            or any(plan[k][-1] != tuple(v) for k, v in task.discrete_goal.items())):
        raise ValueError("Unexpected archived plan or discrete goal")
    with (inputs / "mode21_trajectory.pkl").open("rb") as f:
        states = pickle.load(f)
    previous = {"robots": states["robot_xs"], "objects": states["obj_xs"]}
    if any(len(qs) != 22 for group in previous.values() for qs in group.values()):
        raise ValueError("Expected states through mode 21")
    seed = derive_seed(configured_seed(), "evaluation", 21)
    summary = {"init_job": 53134145, "seed": seed, "terminal_goal": "none", "probes": {}}
    for last in (26, 24, 25):
        n = last + 1
        seed_python_numpy(seed)
        ik_eval._pools["none"] = None

        def initialize(kso, cms):
            if kso.has_terminal_goal:
                raise ValueError("Unexpected terminal goal in diagnostic")
            apply_prefix(kso, previous, n)

        with patch.object(ik_eval.kso_warm_start, "apply", initialize):
            cost, solved, err = ik_eval._solve_with_retries(ik_eval._truncate_plan(plan, n), n, "none", 3)
        info = {"status": "error" if err else "infeasible" if cost is False else "feasible",
                "solver_error": err,
                "failed_solves": ik_eval._pooled(ik_eval._failed_attempts[(n, "none")])}
        summary["probes"][str(last)] = info
        if cost is not False:
            if solved is None:
                raise RuntimeError(f"No trajectory for accepted mode {last}")
            with (dest / f"mode{last}_trajectory.pkl").open("wb") as f:
                pickle.dump(solved, f)
            info["distance_to_original_target_m"] = {
                name: float(np.linalg.norm(solved[key][name][-1, :3] - target.value))
                for key, goals in (("robot_xs", task.terminal_goal.robots),
                                   ("obj_xs", task.terminal_goal.objects))
                for name, target in goals.items()
            }
        tmp = dest / "summary.tmp"
        tmp.write_text(json.dumps(summary, indent=2) + "\n")
        tmp.replace(dest / "summary.json")
        if err:
            raise RuntimeError(err)
        if last == 26 and cost is not False:
            break


if __name__ == "__main__":
    run(Path(sys.argv[2]).resolve())
