"""Astra's optional FARO helpers. No search policy or program templates."""
from dataclasses import replace
import json
import os
from pathlib import Path
import numpy as np
from _task_loader import load_task, scene_faces, to_faro_plan
from env import append_mode, walk, get_initial_mode
from shinka.performance import event

task = load_task()
goal = task.terminal_goal
hard = replace(task, terminal_goal=replace(goal, to="hard")) if goal else task


def brief():
    bodies = {}
    for states in (task.resolved_state.fixed_env_objects, task.resolved_state.env_objects):
        for name, state in states.items():
            body = task.scene.objects[name]
            bodies[name] = dict(xyz_quat=np.round(state.q, 6).tolist(),
                                movable=name in task.scene.env_objects,
                                half_extents=getattr(body, "half_extents", None),
                                mass=getattr(body, "mass", None))
    targets = {}
    if goal:
        for name, target in {**(goal.robots or {}), **(goal.objects or {})}.items():
            targets[name] = dict(xyz=target.xyz, tolerance=target.tolerance("to"))
    return dict(scene=task.scene.name, task=task.description, bodies=bodies,
                faces=scene_faces(task.scene), initial=get_initial_mode(),
                robot_initial_q=task.resolved_state.robots[task.robot_id].q,
                discrete_goal=task.discrete_goal, final_targets=targets,
                native_kso=getattr(goal, "kso", None), native_to=getattr(goal, "to", None))


def encode(a):
    if isinstance(a, (np.ndarray, np.generic)):
        return a.tolist()
    raise TypeError(type(a).__name__)


def submit(plan, *, kso=None, to=None, warm="pose", seconds=1., presolve=None,
           iterations=300, hard_to=True, weights=None):
    """Queue for independent solution & certification after this action.
    kso/to are optional FARO get_results() dicts for initialisation only.
    """
    folder = Path(os.environ["ASTRA_OUTBOX"])
    path = folder / f"{len(list(folder.glob('*.json'))):04d}.json"
    # Keep only numeric state/control blocks, excluding solver-specific keys.
    states = ("robot_xs", "obj_xs")
    controls = ("vdot_rob", "rob_Ws", "obj_Vdots", "obj_Ws", "t_scale")
    if kso is not None:
        kso = {key: kso.get(key, {}) for key in states}
    if to is not None:
        to = {key: to.get(key, {}) for key in states+controls}
    req = dict(plan=plan, kso=kso, to=to, warm=warm, seconds=seconds,
               presolve=presolve, iterations=iterations, hard_to=hard_to, weights=weights)
    path.write_text(json.dumps(req, default=encode, allow_nan=False))
    print("Queued", path.name, flush=True)


def previous(turn, candidate=0, stage="ik"):
    """Read trusted solver results, including unsuccessful attempts, in the lab."""
    import pickle
    path = Path("/history") / f"{turn:04d}" / f"{candidate:04d}" / (stage + "_run.pkl")
    with path.open("rb") as f:
        return pickle.load(f)["results"]


def reference(data, n, terminal):
    if data is None:
        return None
    size = len(data["robot_xs"][task.robot_id])
    return ((data, ([0, n - 1 + int(terminal)], [0, size - 1])), n)


def probe(plan, kso=None, terminal=True, solver=None):
    """Run full-length FARO KSO. Returns ok, results, metrics, solver. Can reuse solver at same horizon."""
    import ik_eval
    n = len(next(iter(plan.values())))
    event("probe_start", plan=json.loads(json.dumps(plan, default=encode)), seed=kso is not None,
          terminal=terminal, reuse=solver is not None)
    target = goal if terminal else None
    solver = solver or ik_eval._make_kso_task(task, target, n)
    ref = reference(kso, n, solver.has_terminal_goal)
    cost = ik_eval._solve_kso(solver, to_faro_plan(task.scene, plan), None, reference=ref)
    metrics = solver.get_performance_metrics()
    event("probe_result", max_violation=float(metrics["max_violation"]))
    return (cost is not False and float(metrics["max_violation"]) <= 0.01,
            solver.get_results(), metrics, solver)


def optimize(plan, kin, *, to=None, warm="pose", seconds=1., presolve=None,
             iterations=300, hard_to=True, weights=None, configure=None):
    """Full FARO TO. Optional initial trajectories are resampled with the original start pinned."""
    import to_eval
    import route_reuse
    event("optimize_start", plan=json.loads(json.dumps(plan, default=encode)), warm=warm,
          to_guess=to is not None, hard_to=hard_to, mode_seconds=seconds, iterations=iterations)
    if warm not in ("pose", "contacts", "velocities", "cold"):
        raise ValueError("warm must be pose, contacts, velocities or cold")
    if presolve is None and (to is not None or warm != "cold"):
        presolve = 0
    prob = to_eval._build_problem(hard if hard_to else task, plan, nodes_per_mode=20,
                                  time_per_mode=float(seconds), presolve=presolve, weight_scale=weights)
    if configure is not None:
        configure(prob)
    guess = None
    if to is not None:
        n = prob.num_modes
        guess = route_reuse.to_guess(prob, (to, ([0, n], [0, n])))
    original = to_eval.TO_WARM_START
    try:
        to_eval.TO_WARM_START = warm
        solved = to_eval._solve_problem(prob, guess=guess, max_iters=int(iterations),
                                        kso_results=None if warm == "cold" else kin, force_seed=True)
        event("optimize_result", status=solved.status, max_violation=solved.max_violation,
              iterations=solved.outer_iters)
        return to_eval._finalize(prob, solved), solved, prob
    finally:
        to_eval.TO_WARM_START = original


if __name__ == "__main__":
    print(json.dumps(brief(), default=encode, allow_nan=False))
