"""Re-solve the complete contact plan with one original position target at a time."""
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
from plan_checks import schedule_errors
from shinka.performance import configured_seed, derive_seed, seed_python_numpy


def run(arm, output):
    inputs = output / "inputs"
    dest = output / arm
    dest.mkdir()
    original = load_task()
    goal = original.terminal_goal
    if arm == "box_only":
        selected = replace(goal, robots={})
    elif arm == "pelvis_only":
        selected = replace(goal, objects={})
    else:
        raise ValueError(f"Unknown arm {arm}")
    if selected.kso != "hard" or len(selected.objects) + len(selected.robots) != 1:
        raise ValueError("Expected one original hard target")
    raw = json.loads((inputs / "table.json").read_text())
    plan = {key: [tuple(v) for v in seq] for key, seq in raw.items()}
    if ({len(seq) for seq in plan.values()} != {27} or schedule_errors(plan)
            or any(plan[k][-1] != tuple(v) for k, v in original.discrete_goal.items())):
        raise ValueError("Expected the archived complete contact plan")
    with (inputs / "mode26_trajectory.pkl").open("rb") as f:
        states = pickle.load(f)
    previous = {"robots": states["robot_xs"], "objects": states["obj_xs"]}
    if any(len(qs) != 27 for group in previous.values() for qs in group.values()):
        raise ValueError("Expected a complete 27-mode warm start")
    seed = derive_seed(configured_seed(), "evaluation", 21)
    seed_python_numpy(seed)

    def initialize(kso, cms):
        if not kso.has_terminal_goal or kso.terminal_goal is not selected:
            raise ValueError("Unexpected terminal formulation")
        apply_prefix(kso, previous, 27)

    with patch.object(ik_eval, "load_task", return_value=replace(original, terminal_goal=selected)), \
         patch.object(ik_eval.kso_warm_start, "apply", initialize):
        cost, solved, err = ik_eval._solve_with_retries(plan, 27, "hard", 3)
    record = {"arm": arm, "init_job": 53143957, "seed": seed, "attempt_limit": 3,
              "status": "error" if err else "infeasible" if cost is False else "feasible",
              "solver_error": err, "failed_solves": ik_eval._pooled(ik_eval._failed_attempts[(27, "hard")])}
    if cost is not False:
        if solved is None:
            raise RuntimeError("Feasible solve returned no trajectory")
        with (dest / "trajectory.pkl").open("wb") as f:
            pickle.dump(solved, f)
        record["distance_to_original_target_m"] = {
            name: float(np.linalg.norm(solved[key][name][-1, :3] - target.value))
            for key, goals in (("robot_xs", goal.robots), ("obj_xs", goal.objects))
            for name, target in goals.items()
        }
    (dest / "summary.json").write_text(json.dumps(record, indent=2) + "\n")
    print(f"{arm}: {record['status']}", flush=True)
    if err:
        raise RuntimeError(err)


if __name__ == "__main__":
    run(sys.argv[1], Path(sys.argv[2]).resolve())
