"""Refine archived near-feasible routes. Only full-grid solves count as TO successes."""
import json
import os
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
        results = solved.best if solved.status != 0 and solved.best is not None else solved.results
        physical = check(task, plan, results, grid)
        write_report(dest, f"to_{grid}", dict(full_grid=grid == 20, status=attempt.status,
                     converged=attempt.converged, max_violation=attempt.max_constraint_violation,
                     goal=to_eval.goal_check(task, results), best_residual=solved.best_prim,
                     physical_pass=bool(physical["pass"]), failures=physical["fails"],
                     outer_iters=solved.outer_iters, fail_reason=attempt.fail_reason,
                     elapsed_s=round(time.monotonic()-start,1)))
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


def repair_placement(repo, dest):
    """Add room for the approach and final stance; solve against the original double goal."""
    from env import append_mode, walk
    from plan_checks import schedule_errors
    from route_reuse import install_kso, interp_states

    archive = repo / "results/diagnostics/parkour1_goal_path_53183594"
    old = json.loads((archive / "inputs/table.json").read_text())
    with (archive / "staged/kso_25.pkl").open("rb") as f:
        base = pickle.load(f)
    task = load_task()
    assert task.terminal_goal.kso == task.terminal_goal.to == "hard"
    robot = base["robot_xs"][task.robot_id]
    box = base["obj_xs"]["white_box"]
    goal = np.asarray(task.terminal_goal.objects["white_box"].value)
    pelvis = np.asarray(task.terminal_goal.robots[task.robot_id].value)
    for approach_steps, finish_steps, arm in ((4, 3, "both"), (6, 2, "left"), (3, 4, "right"), (6, 4, "both")):
        case = dest / f"walk_{approach_steps}_{finish_steps}_{arm}"
        case.mkdir()
        plan = {key: list(map(tuple, values[:21])) for key, values in old.items()}
        walk(plan, approach_steps)
        append_mode(plan, white_box=tuple(task.discrete_goal["white_box"]))
        placement = len(plan["white_box"])-1
        if arm != "both":
            append_mode(plan, **{arm + "_ee": ()})
        append_mode(plan, left_ee=(), right_ee=())
        release = len(plan["white_box"])-1
        walk(plan, finish_steps)
        n = len(plan["white_box"])
        assert not schedule_errors(plan) and n <= 50
        (case/"contacts.json").write_text(json.dumps(plan))
        ticks = np.arange(n+1)
        old_times = np.interp(ticks,[0,20,placement,release,n],[0,20,21,26,27])
        rs, bs = interp_states(robot,old_times), interp_states(box,old_times)
        weight = np.interp(ticks,[0,10,19,placement,n],[0,0,.8,1,1])
        shift = weight[:,None]*(goal[:2]-box[21,:2])
        rs[:,:2] += shift
        bs[:,:2] += shift
        # The new plan first sticks at the intended location and releases before
        # re-positioning the feet. Build a seed that respects that ordering.
        bs[placement:,:3] = goal
        rs[release:,:3] = np.linspace(rs[release,:3],pelvis,n-release+1)
        data = {"robot_xs": {task.robot_id: rs}, "obj_xs": {"white_box": bs}}
        key = np.array([0., n])
        def initialize(kso, cms):
            install_kso(kso,(data,(key,key)),n,ik_eval.KSO_PAD)
        seed_python_numpy(derive_seed(configured_seed(),"approach",n))
        with patch.object(ik_eval.kso_warm_start, "apply", initialize):
            cost, solved, err = ik_eval._run_ik_once(plan,n,"hard",fresh=True)
        if err:
            raise RuntimeError(err)
        kso = ik_eval._pools["hard"][1][ik_eval.bucket_length(n)]
        residual = float(kso.get_performance_metrics()["max_violation"])
        reasons = ik_eval._violations_of(n,"hard",plan) if cost is False else {}
        details = [] if not reasons else reasons.get("violations",[])[:4]
        write_report(case,"kso",dict(modes=n,feasible=cost is not False,max_violation=residual,
                     violations=[v.to_dict() if hasattr(v,"to_dict") else str(v) for v in details]))
        if cost is not False:
            with (case/"kso.pkl").open("wb") as file:
                pickle.dump(solved,file)
            refine_to(task,plan,case,kso=solved)
            if json.loads((case/"to_20.json").read_text())["converged"]:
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
    if os.environ.get("MOTIONDISCO_PROJECT_CONTACTS") == "1":
        from refine_projected_route import run as fn
    elif name == "parkour2" and os.environ.get("MOTIONDISCO_RELEASE_ROUTE") == "certify":
        from certify_full_placement import run as fn
    elif name == "parkour2" and os.environ.get("MOTIONDISCO_RELEASE_ROUTE") == "window":
        from refine_placement_window import run as fn
    elif name == "parkour2" and os.environ.get("MOTIONDISCO_RELEASE_ROUTE") == "1":
        from parkour2_release_route import run as fn
    elif name == "parkour2":
        from parkour2_goal_route import run as fn
    elif name == "banana" and os.environ.get("MOTIONDISCO_FORCE_BALANCE") == "native":
        from refine_native_wrenches import run as fn
    elif name == "banana" and os.environ.get("MOTIONDISCO_FORCE_BALANCE") == "track":
        from refine_tracking_reference import run as fn
    elif name == "banana" and os.environ.get("MOTIONDISCO_FORCE_BALANCE") == "1":
        from rebalance_route_forces import run as fn
    elif name == "banana" and os.environ.get("MOTIONDISCO_CLIMB_GRASP") == "compose":
        from compose_banana_route import run as fn
    elif name == "banana" and os.environ.get("MOTIONDISCO_CLIMB_GRASP") == "1":
        from banana_climb_grasp import run as fn
    elif name == "banana" and os.environ.get("MOTIONDISCO_BARRIER_START") == "collision_batches":
        from refine_collision_batches import run as fn
    elif name == "banana" and os.environ.get("MOTIONDISCO_BARRIER_START") == "window":
        from refine_grasp_window import run as fn
    elif name == "banana" and os.environ.get("MOTIONDISCO_BARRIER_START") == "1":
        from refine_banana_barrier import run as fn
    elif name == "parkour" and os.environ.get("MOTIONDISCO_REPAIR_PLACEMENT") == "descent":
        from reverse_supported_descent import run as fn
    elif name == "parkour" and os.environ.get("MOTIONDISCO_REPAIR_PLACEMENT") == "compose":
        from compose_parkour_route import run as fn
    elif name == "parkour" and os.environ.get("MOTIONDISCO_REPAIR_PLACEMENT") == "push":
        from parkour_push_route import run as fn
    elif name == "parkour" and os.environ.get("MOTIONDISCO_REPAIR_PLACEMENT") == "1":
        fn = repair_placement
    else:
        fn = parkour if name == "parkour" else banana
    fn(Path(repo), Path(dest))
