"""Continue the accepted far-side trajectory through placement, release and TO."""
import json
import pickle
import sys
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pinocchio as pin

import ik_eval
from _task_loader import load_task
from plan_checks import schedule_errors
from shinka.performance import configured_seed, derive_seed, seed_python_numpy
from to_eval import solve_to


def apply_prefix(kso, previous, mode_count):
    # The archived prefix has no terminal-goal state. Align its physical
    # states after the start padding, then hold its last pose for the suffix.
    seed = {"robots": {}, "objects": {}}
    physical = {"robots": {}, "objects": {}}
    pad = kso.num_modes - mode_count
    if not kso.hard_initial or ik_eval.KSO_PAD != "start" or pad < 1:
        raise ValueError("Unexpected KSO padding or initial-state convention")
    for group, trajectories in previous.items():
        initial = kso.resolved.robots if group == "robots" else kso.resolved.env_objects
        for name, prefix in trajectories.items():
            q0 = np.asarray(initial[name].q)
            rest = kso.num_states - pad - len(prefix)
            if rest < 0:
                raise ValueError("Prefix exceeds target horizon")
            qs = np.vstack((np.tile(q0, (pad, 1)), prefix, np.tile(prefix[-1], (rest, 1))))
            delta = [pin.liegroups.SE3().difference(q0[:7], q[:7]) for q in qs]
            seed[group][name] = np.column_stack((delta, qs[:, 7:]))
            physical[group][name] = qs
    controls = {
        "robots": {rid: {"next_configuration": xs[1:]} for rid, xs in seed["robots"].items()},
        "objects": {name: xs[1:] for name, xs in seed["objects"].items()},
    }
    kso.solver.set_initial_guess(seed, controls)
    kso.resolve_collisions(physical["robots"], physical["objects"])
    kso.apply_params()


def run(output):
    inputs = output / "inputs"
    dest = output / "target_side"
    dest.mkdir()
    plan = {key: [tuple(v) for v in seq] for key, seq in json.loads((inputs / "table.json").read_text()).items()}
    task = load_task()
    if ({len(seq) for seq in plan.values()} != {27} or schedule_errors(plan)
            or (task.terminal_goal.kso, task.terminal_goal.to) != ("hard", "hard")
            or any(plan[k][-1] != tuple(v) for k, v in task.discrete_goal.items())):
        raise ValueError("Expected the complete Parkour 1 plan with its original goals")
    seed = derive_seed(configured_seed(), "evaluation", 21)
    with np.load(inputs / "mode20_trajectory.npz") as archive:
        previous = {"robots": {task.robot_id: archive["robot_q"]},
                    "objects": {"white_box": archive["white_box_q"]}}
    if any(len(qs) != 21 for bodies in previous.values() for qs in bodies.values()):
        raise ValueError("Expected a complete saved mode-20 prefix")
    summary = {"seed": seed, "mode21": "pending", "full_kso": "not_run", "to": "not_run"}
    report = dest / "summary.json"

    def save():
        tmp = report.with_suffix(".tmp")
        tmp.write_text(json.dumps(summary, indent=2) + "\n")
        tmp.replace(report)

    save()
    for stage, count, kind, attempts in (("mode21", 22, "none", 4), ("full_kso", 27, "hard", 3)):
        seed_python_numpy(seed)
        def initialize(kso, cms):
            apply_prefix(kso, previous, count)
        with patch.object(ik_eval.kso_warm_start, "apply", initialize):
            cost, states, err = ik_eval._solve_with_retries(ik_eval._truncate_plan(plan, count), count, kind, attempts)
        summary[stage] = "error" if err else ("infeasible" if cost is False else "feasible")
        if cost is False:
            summary["failed_attempts"] = ik_eval._pooled(ik_eval._failed_attempts[(count, kind)])
            summary["solver_error"] = err
            save()
            if err:
                raise RuntimeError(err)
            return
        if states is None:
            raise RuntimeError(f"No trajectory returned at {stage}")
        with (dest / f"{stage}_trajectory.pkl").open("wb") as f:
            pickle.dump(states, f)
        previous = {"robots": states["robot_xs"], "objects": states["obj_xs"]}
        save()

    summary["to"] = "running"
    save()
    try:
        to = solve_to(task, plan, kso_results=states, segment_modes=0)
        with (dest / "to_trajectory.pkl").open("wb") as f:
            pickle.dump(to.results, f)
        summary.update(to="converged" if to.converged else "not_converged",
                       to_status=int(to.status), to_valid=bool(to.valid),
                       goal=to.goal, fail_reason=to.fail_reason)
        save()
    except Exception as exc:
        summary.update(to="error", error=str(exc))
        save()
        raise


if __name__ == "__main__":
    run(Path(sys.argv[2]).resolve())
