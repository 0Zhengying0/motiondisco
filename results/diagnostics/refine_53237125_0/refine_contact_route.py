"""Refine archived near-feasible routes. Only full-grid solves count as TO successes."""
import json
import pickle
import sys
import time
from pathlib import Path
from unittest.mock import patch

import numpy as np

import ik_eval
import to_eval
import to_segments
from _task_loader import load_task
from parkour1_g21_placement import apply_prefix
from shinka.performance import configured_seed, derive_seed, seed_python_numpy
from trajectory_check import check


def write_report(dest, key, values):
    path = dest / (key + ".json")
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(values, indent=2) + "\n")
    tmp.replace(path)
    print(key, json.dumps(values), flush=True)


def resample_guess(results, prob, old_grid):
    """Align the endpoints of every mode; keep controls on their own side of a switch."""
    src_x, src_u = to_segments.warm_start_dicts(results)
    n = prob.num_nodes
    n_modes = prob.num_modes
    ratio = old_grid / prob.nodes_per_mode
    at = np.arange(n + 1) * ratio
    # Hold the last source interval of each mode when expanding the grid.
    control_ids = np.minimum((np.arange(n) * ratio).astype(int), n_modes * old_grid - 1)
    def controls(value):
        if isinstance(value, dict):
            return {k: controls(v) for k, v in value.items()}
        return np.asarray(value)[control_ids].copy()
    new_u = controls(src_u)
    new_x = {}
    for group, bodies in src_x.items():
        new_x[group] = {}
        for name, old in bodies.items():
            old = old.copy()
            for row in range(1, len(old)):
                if old[row-1, 3:7] @ old[row, 3:7] < 0:
                    old[row, 3:7] *= -1
            q = np.column_stack([np.interp(at, np.arange(len(old)), v) for v in old.T])
            q[:, 3:7] /= np.linalg.norm(q[:, 3:7], axis=1, keepdims=True)
            fixed = prob.task.resolved_state
            initial = fixed.robots[name] if group == "robots" else fixed.env_objects[name]
            q[0] = initial.x
            new_x[group][name] = q
    return new_x, new_u


def refine_to(task, plan, dest, results=None, initial_grid=20, kso=None):
    old_grid = initial_grid
    for grid, iterations in ((8, 110), (20, 220)):
        prob = to_eval._build_problem(task, plan, nodes_per_mode=grid, time_per_mode=1.0, presolve=0)
        guess = resample_guess(results, prob, old_grid) if results is not None else None
        start = time.monotonic()
        solved = to_eval._solve_problem(prob, guess=guess, kso_results=kso, force_seed=kso is not None,
                                        max_iters=iterations)
        attempt = to_eval._finalize(prob, solved)
        physical = check(task, plan, attempt.results, grid)
        write_report(dest, f"to_{grid}", dict(full_grid=grid == 20, status=attempt.status,
                     converged=attempt.converged, max_violation=attempt.max_constraint_violation,
                     goal=attempt.goal, physical_pass=bool(physical["pass"]), failures=physical["fails"],
                     outer_iters=solved.outer_iters, fail_reason=attempt.fail_reason,
                     elapsed_s=round(time.monotonic()-start,1)))
        results = solved.best if solved.status != 0 and solved.best is not None else solved.results
        with (dest / f"trajectory_{grid}.pkl").open("wb") as file:
            pickle.dump(dict(results=results, contact_mode_seq=plan), file)
        old_grid = grid


def parkour(repo, dest):
    archive = repo / "results/diagnostics/parkour1_goal_path_53183594"
    plan = {key: list(map(tuple, values)) for key, values in json.loads(
        (archive / "inputs/table.json").read_text()).items()}
    task = load_task()
    assert task.terminal_goal.kso == task.terminal_goal.to == "hard"
    assert all(plan[key][-1] == tuple(entry) for key, entry in task.discrete_goal.items())
    with (archive / "staged/kso_25.pkl").open("rb") as f:
        base = pickle.load(f)
    # Translate the box AND the holder in the approach. This preserves relative grasp
    # geometry instead of forcing the hand to move through a box with a fixed torso.
    # After release the pelvis can move independently to its own terminal target.
    robot = base["robot_xs"][task.robot_id]
    box = base["obj_xs"]["white_box"]
    goal = np.asarray(task.terminal_goal.objects["white_box"].value)
    offset = goal[:2] - box[-1,:2]
    for j, (onset, adjust_grasp) in enumerate(((15, True), (10, True), (17, False))):
        robot_seed, box_seed = robot.copy(), box.copy()
        timeline = np.arange(len(box))
        amount = np.clip((timeline - onset) / (21-onset), 0, 1)
        if adjust_grasp:
            # Remove slip-induced drift from the seed at first hard placement.
            shifts = amount[:, None] * (goal[:2] - box[21, :2])
            shifts[21:] = goal[:2] - box[21:, :2]
        else:
            shifts = amount[:, None] * offset
        box_seed[:, :2] += shifts
        robot_seed[:, :2] += shifts
        robot_seed[-1,:3] = task.terminal_goal.robots[task.robot_id].value
        previous = {"robots": {task.robot_id: robot_seed}, "objects": {"white_box": box_seed}}
        def install(kso, cms):
            apply_prefix(kso, previous, 27)
        seed_python_numpy(derive_seed(configured_seed(), "route_refinement", j))
        with patch.object(ik_eval.kso_warm_start, "apply", install):
            cost, solved, err = ik_eval._run_ik_once(plan, 27, "hard", fresh=True)
        if err:
            raise RuntimeError(err)
        metrics = ik_eval._pools["hard"][1][ik_eval.bucket_length(27)].get_performance_metrics()
        report = dict(feasible=cost is not False, max_violation=float(metrics["max_violation"]),
                      onset=onset, box_shift_m=offset.tolist())
        if cost is not False:
            report.update(box_error_m=float(np.linalg.norm(solved["obj_xs"]["white_box"][-1,:3]-goal)),
                          pelvis_error_m=float(np.linalg.norm(solved["robot_xs"][task.robot_id][-1,:3]-
                                                            task.terminal_goal.robots[task.robot_id].value)))
        write_report(dest, f"kso_{j}", report)
        if cost is not False:
            with (dest / "kso.pkl").open("wb") as f:
                pickle.dump(solved,f)
            refine_to(task, plan, dest, kso=solved)
            return


def banana(repo, dest):
    archive = repo / "results/md_astra_campaign/banana_real"
    for job, gen in (("52346082",18),("52346082",22)):
        case = dest / f"g{gen}"
        case.mkdir()
        folder = archive / f"job_{job}_0_codex_astra/gen_{gen}/results"
        metrics = json.loads((folder/"metrics.json").read_text())["public"]
        assert metrics["ik_feasible"] and metrics["kso_goal_mode"] == "hard" and not metrics["to_converged"]
        with (folder / "to_run.pkl").open("rb") as f:
            saved = pickle.load(f)
        task = load_task()
        plan = saved["contact_mode_seq"]
        assert all(tuple(plan[k][-1]) == tuple(v) for k,v in task.discrete_goal.items())
        refine_to(task, plan, case, results=saved["results"])
        if json.loads((case/"to_20.json").read_text())["converged"]:
            return


if __name__ == "__main__":
    name, repo, dest = sys.argv[1:]
    (parkour if name == "parkour" else banana)(Path(repo), Path(dest))
