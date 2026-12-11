"""Transfer a solver initial guess across related contact schedules."""
from difflib import SequenceMatcher
from functools import lru_cache
import json
import os
from pathlib import Path
import pickle

import numpy as np


def mode_alignment(source, target, min_ratio=0.55):
    """Match the support and grasp faces, then interpolate between matched modes."""
    if set(source) != set(target):
        return None
    keys = sorted(source)
    def signatures(plan):
        return [tuple(tuple(entry[:-1]) for entry in row)
                for row in zip(*(plan[k] for k in keys), strict=True)]
    left, right = signatures(source), signatures(target)
    if not left or not right:
        return None
    matcher = SequenceMatcher(None, left, right, autojunk=False)
    if matcher.ratio() < min_ratio:
        return None
    src = [0.0]
    dst = [0.0]
    for a, b, count in matcher.get_matching_blocks():
        src.extend(a + j + 0.5 for j in range(count))
        dst.extend(b + j + 0.5 for j in range(count))
    return np.array(dst + [len(right)]), np.array(src + [len(left)])


@lru_cache(maxsize=2)
def _load(path):
    with open(path, "rb") as f:
        return pickle.load(f)


def reference(plan, stage):
    root = os.environ.get("MOTIONDISCO_ROUTE_REFERENCE")
    run = os.environ.get("MOTIONDISCO_COMPLETED_ROUTES")
    filename = stage + "_run.pkl"
    selected = None
    score = (0., False, False, float("-inf"))

    def similarity(alignment):
        destination, source = alignment
        return 2 * (len(destination)-2) / (destination[-1]+source[-1])

    if root and (Path(root)/filename).is_file():
        path = Path(root)/filename
        alignment = mode_alignment(_load(path)["contact_mode_seq"], plan)
        if alignment is not None:
            selected = path, alignment
            score = (similarity(alignment), False, False, float("-inf"))
    if run:
        # A concurrent evaluation publishes provisional metrics before the TO
        # finishes. KSO poses must meet the hard target. For dynamics, a
        # converged full trajectory is reusable even if its KSO used fallback.
        for metrics_path in sorted(Path(run).glob("gen_*/results/metrics.json")):
            folder = metrics_path.parent
            try:
                metrics = json.loads(metrics_path.read_text())
                public = metrics["public"]
                if "execution_time_mean" not in metrics or public.get("ik_feasible") is not True:
                    continue
                if stage == "ik" and public.get("kso_goal_mode") != "hard":
                    continue
                if stage == "to" and public.get("to_converged") is not True:
                    continue
                extra = json.loads((folder/"extra.json").read_text())
                alignment = mode_alignment(extra["contact_mode_seq"], plan)
            except (OSError, KeyError, ValueError):
                continue
            if alignment is None or not (folder/filename).is_file():
                continue
            goal = extra.get("to_goal") or {}
            error = max((item["position_error"] for item in (goal.get("targets") or {}).values()
                         if isinstance(item.get("position_error"), (int, float))), default=float("inf"))
            rank = (similarity(alignment), (extra.get("to_physical") or {}).get("pass") is True,
                    public.get("to_converged") is True, -error)
            if rank > score:
                selected, score = (folder/filename, alignment), rank
    if selected is None:
        return None
    path, alignment = selected
    print(f"[route_reuse] {stage} source {path}, matched contact modes {score[0]:.1%}", flush=True)
    return _load(path)["results"], alignment


def interp_states(states, times):
    """Linearly interpolate positions and velocities and normalize base quaternions."""
    values = np.asarray(states, dtype=float).copy()
    for i in range(1, len(values)):
        if values[i-1, 3:7] @ values[i, 3:7] < 0:
            values[i, 3:7] *= -1
    rows = np.column_stack([np.interp(times, np.arange(len(values)), col) for col in values.T])
    rows[:, 3:7] /= np.linalg.norm(rows[:, 3:7], axis=1, keepdims=True)
    return rows


def install_kso(kso, reference_data, plan_length, pad_side):
    """Resample physical keyframes, restore the pinned start, and update collision geometry."""
    import pinocchio as pin

    data, (dst, src) = reference_data
    keys = np.interp(np.arange(plan_length + int(kso.has_terminal_goal)), dst, src)
    pad = kso.num_modes - plan_length
    if pad_side == "start":
        keys = np.r_[np.zeros(pad), keys]
    elif pad_side == "end":
        keys = np.r_[keys[:plan_length], np.repeat(keys[plan_length-1], pad), keys[plan_length:]]
    if len(keys) != kso.num_states:
        raise ValueError("Archived and current KSO state conventions disagree")
    physical = {"robots": {}, "objects": {}}
    seed = {"robots": {}, "objects": {}}
    for group, old, initial in (("robots", data["robot_xs"], kso.resolved.robots),
                                ("objects", data["obj_xs"], kso.resolved.env_objects)):
        for name, state in initial.items():
            qs = interp_states(old[name][:, :len(state.q)], keys)
            qs[0] = state.q
            deltas = [pin.liegroups.SE3().difference(state.q[:7], q[:7]) for q in qs]
            seed[group][name] = np.column_stack((deltas, qs[:, 7:]))
            physical[group][name] = qs
    u0 = {"robots": {name: {"next_configuration": xs[1:]} for name, xs in seed["robots"].items()},
          "objects": {name: xs[1:] for name, xs in seed["objects"].items()}}
    kso.solver.set_initial_guess(seed, u0)
    kso.resolve_collisions(physical["robots"], physical["objects"])
    kso.apply_params()


def to_guess(prob, reference_data):
    import to_segments

    data, (dst, src) = reference_data
    old_x, old_u = to_segments.warm_start_dicts(data)
    old_n = len(old_u["t_scale"])
    old_grid = old_n / src[-1]
    times = np.interp(np.arange(prob.num_nodes+1) / prob.nodes_per_mode, dst, src) * old_grid
    controls_at = np.minimum(old_n-1, np.floor(times[:-1]).astype(int))
    def controls(value):
        if isinstance(value, dict):
            return {k: controls(v) for k,v in value.items()}
        return np.asarray(value)[controls_at].copy()
    guessed = {}
    for group, bodies in old_x.items():
        initial = prob.task.resolved_state
        owners = initial.robots if group == "robots" else initial.env_objects
        guessed[group] = {}
        for name, xs in bodies.items():
            qs = interp_states(xs, times)
            qs[0] = owners[name].x
            guessed[group][name] = qs
    return guessed, controls(old_u)
