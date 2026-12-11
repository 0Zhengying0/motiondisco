"""Close the first palm before the trailing foot lands, then test the native trajectory."""
import json
import pickle
from unittest.mock import patch

import numpy as np

import ik_eval
import to_eval
import to_warm_start
from _task_loader import load_task
from plan_checks import schedule_errors
from route_reuse import install_kso, mode_alignment, to_guess
from to_contact_projection import project
from trajectory_check import check


def load(path):
    with path.open("rb") as file:
        return pickle.load(file)


def copy_prefix(target, source, length):
    """Reuse the matched physical trajectory up to the last unchanged support phase."""
    for key, value in target.items():
        if isinstance(value, dict):
            copy_prefix(value, source[key], length)
        else:
            value[:length] = source[key][:length]


def run(repo, dest):
    from refine_contact_route import write_report
    source = repo / "results/md_astra_campaign/banana_real/job_52346082_0_codex_astra/gen_18/results"
    task = load_task()
    archived_ik = load(source / "ik_run.pkl")
    archived_to = load(source / "to_run.pkl")
    original = archived_ik["contact_mode_seq"]
    # The right sole is already planted on the crate. Keep the left sole moving
    # until the right hand finds the banana, then add left support and the left palm.
    plan = {key: [tuple(entry) for entry in series] for key, series in original.items()}
    assert plan["left_sole"][23:26] == [(), (14, 1), (14, 1)]
    assert plan["right_ee"][23:26] == [(), (), (11, 1)]
    plan["left_sole"][24] = ()
    plan["right_ee"][24] = (11, 1)
    n = len(plan["crate"])
    assert not schedule_errors(plan)
    assert all(plan[key][-1] == tuple(value) for key, value in task.discrete_goal.items())
    (dest / "contacts.json").write_text(json.dumps(plan))
    alignment = mode_alignment(original, plan)
    assert alignment is not None
    def initialize(kso, cms):
        install_kso(kso, (archived_ik["results"], alignment), n, ik_eval.KSO_PAD)
    with patch.object(ik_eval.kso_warm_start, "apply", initialize):
        cost, kso_result, error = ik_eval._run_ik_once(plan, n, "hard", fresh=True)
    if error:
        raise RuntimeError(error)
    solver = ik_eval._pools["hard"][1][ik_eval.bucket_length(n)]
    write_report(dest, "kso", dict(modes=n, feasible=cost is not False,
                 max_violation=float(solver.get_performance_metrics()["max_violation"])))
    if cost is False:
        return
    with (dest / "kso.pkl").open("wb") as file:
        pickle.dump(kso_result, file)
    grid = 20
    problem = to_eval._build_problem(task, plan, nodes_per_mode=grid, time_per_mode=1., presolve=0)
    x, u = to_warm_start.build_guess(problem.to_task, kso_result, plan, n, grid, with_velocities=False)
    project(task, plan, (x, u), grid, problem.to_task.dt_traj)
    previous_x, previous_u = to_guess(problem, (archived_to["results"], alignment))
    # End the archive prefix before the affected step so the solver can adjust
    # the robot posture while its left foot is still free.
    join = 22 * grid
    copy_prefix(x, previous_x, join)
    copy_prefix(u, previous_u, join)
    for group, owners in [("robots", task.resolved_state.robots), ("objects", task.resolved_state.env_objects)]:
        for name, state in owners.items():
            np.testing.assert_allclose(x[group][name][0], state.x, atol=1e-8, rtol=0.)
    sol = to_eval._solve_problem(problem, guess=(x, u), max_iters=220)
    attempt = to_eval._finalize(problem, sol)
    best = sol.best if sol.status != 0 and sol.best is not None else sol.results
    physics = check(task, plan, best, grid)
    with (dest / "trajectory.pkl").open("wb") as file:
        pickle.dump(dict(contact_mode_seq=plan, results=best), file)
    write_report(dest, "native", dict(full_grid=True, converged=attempt.converged,
                 max_violation=attempt.max_constraint_violation, best_residual=sol.best_prim,
                 goal=to_eval.goal_check(task, best),
                 physical_pass=bool(physics["pass"]), failures=physics["fails"]))
