"""Independent FARO solve from data-only requests. Never executes code or unpickles data from the lab."""
import json
import math
import os
from pathlib import Path
import pickle
import sys
import time
import traceback

import numpy as np
from shinka.performance import capture
from lab import task, encode, get_initial_mode, probe, optimize
from violation_feedback import NameResolver, translate_kso
from verify_route_trajectory import verify
from faro.search.goal import _target_error
from trajectory_check import THRESHOLDS


def clean(x):
    if isinstance(x, dict):
        return {str(k): clean(v) for k, v in x.items()}
    if isinstance(x, (tuple, list)):
        return [clean(v) for v in x]
    if isinstance(x, (np.ndarray, np.generic)):
        return clean(encode(x))
    if isinstance(x, float) and not math.isfinite(x):
        return str(x)
    return x


def save(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(clean(data), indent=2, allow_nan=False, default=str) + "\n")
    tmp.replace(path)


def finite(x):
    if isinstance(x, dict):
        return all(finite(a) for a in x.values())
    if isinstance(x, (tuple, list)):
        return all(finite(a) for a in x)
    return not isinstance(x, (np.ndarray, np.number, float)) or np.isfinite(x).all()


def seed(data):
    if data is None:
        return None
    if isinstance(data, dict):
        return {k: seed(v) for k, v in data.items()}
    a = np.asarray(data, dtype=float)
    if not np.isfinite(a).all():
        raise ValueError("Nonfinite initial guess")
    return a


def check_stack(ctx, plan, results):
    """Require a released, supported stack in the final mode, with an actual height gain."""
    import pinocchio as pin
    states = ctx.resolved_state
    boxes = set(states.env_objects)
    fixed = states.fixed_env_objects
    halves = {k: np.array(ctx.scene.objects[k].half_extents) for k in boxes | {"table_short"}}
    start = max(states.env_objects[k].q[2] + halves[k][2] for k in boxes)
    final = {k: np.asarray(results["obj_xs"][k][-1]) for k in boxes}
    pose = {k: pin.XYZQUATToSE3(x[:7]) for k, x in final.items()}
    pose["table_short"] = pin.XYZQUATToSE3(fixed["table_short"].q)
    top = {k: final[k][2] + np.abs(pose[k].rotation[2]) @ halves[k] for k in boxes}
    supports = {}
    diagnostics = {}
    for k in sorted(boxes):
        contact = plan[k][-1]
        if not contact:
            continue
        own, face, _ = contact
        parent, local = ctx.scene.faces.by_id[face]
        if parent not in pose or own != 6 or local != 1 or parent == k:
            continue
        rel = pose[parent].actInv(pose[k])
        gap = float(rel.translation[2] - halves[parent][2] - halves[k][2])
        inside = bool(np.all(np.abs(rel.translation[:2]) <= halves[parent][:2]))
        velocity = float(np.linalg.norm(final[k][7:10]))
        diagnostics[k] = dict(parent=parent, gap_m=gap, center_supported=inside, speed_m_s=velocity)
        if inside and abs(gap) <= .02 and rel.rotation[2, 2] > .99 and velocity <= .05:
            supports[k] = parent
    held = {ctx.scene.faces.by_id[plan[ee][-1][0]][0]
            for ee in ("left_ee", "right_ee") if plan[ee][-1]}
    stacks = []
    for k in sorted(boxes):
        chain = []
        current = k
        while current in supports and current not in chain:
            chain.append(current)
            current = supports[current]
        if current == "table_short" and len(chain) >= 2 and not held.intersection(chain) and top[k] > start:
            stacks.append(chain)
    return dict(met=bool(stacks), stacks=stacks, initial_max_m=start, heights_m=top,
                held=sorted(held), contacts=diagnostics)


def terminal(ctx, plan, results):
    if ctx.scene.name == "motiondisco.box_stacking":
        return check_stack(ctx, plan, results)
    goal = ctx.terminal_goal
    residuals = {}
    for key, group in (("robot_xs", goal.robots), ("obj_xs", goal.objects)):
        for name, target in (group or {}).items():
            err = np.asarray(_target_error(target, results[key][name][-1])).ravel()
            tol = np.asarray(target.tolerance("to")).ravel()
            residuals[name] = dict(residual=err, tolerance=tol,
                                   met=bool(np.all(np.abs(err) <= tol + .05)))
    return dict(met=bool(residuals) and all(t["met"] for t in residuals.values()),
                targets=residuals, solver_slack=.05)


def solve(folder, report, *, configure=None):
    banana_search = os.environ.get("ASTRA_BANANA_SEARCH") == "1"
    req = json.loads((folder / "request.json").read_text())
    plan = {k: list(map(tuple, values)) for k, values in req.pop("plan").items()}
    start = get_initial_mode()
    if (set(plan) != set(start) or len({len(v) for v in plan.values()}) != 1
            or any(not v or v[0] != start[k][0] for k, v in plan.items())
            or any(type(i) is not int for seq in plan.values() for mode in seq for i in mode)):
        raise ValueError("Need equal-length contact channels beginning at the original mode")
    n = len(next(iter(plan.values())))
    report.update(modes=n, discrete=all(plan[k][-1] == v for k, v in task.discrete_goal.items()))
    if not report["discrete"]:
        raise ValueError(f"Final contacts must include {task.discrete_goal}")
    save(folder / "plan.json", plan)
    kso = seed(req.pop("kso", None))
    req["to"] = seed(req.get("to"))
    if not math.isfinite(float(req.get("seconds", 1))) or float(req.get("seconds", 1)) <= 0:
        raise ValueError("Invalid mode duration")
    if req.get("weights") and not all(math.isfinite(v) and v > 0 for v in req["weights"].values()):
        raise ValueError("Cost weight scales must be finite and positive")

    # Existing replay_ik_run.py and replay_to_run.py discover scenes here.
    (folder / ".hydra").mkdir(exist_ok=True)
    save(folder / ".hydra/config.yaml", {"task": dict(scene=task.scene.name,
         initial_condition=task.ic_name, description=task.description)})

    def snapshot(stage, data, **metadata):
        with (folder / f"{stage}_run.pkl").open("wb") as stream:
            pickle.dump(dict(contact_mode_seq=plan, results=data, scene=task.scene.name,
                             nodes_per_mode=1 if stage == "ik" else 20, **metadata), stream)

    report["stage"] = "KSO"
    save(folder / "report.json", report)
    t = time.monotonic()
    ok, kin, metrics, solver = probe(plan, kso)
    if banana_search and kso is not None and not (ok and finite(kin)):
        report["seeded_kso_max"] = float(metrics["max_violation"])
        ok, kin, metrics, solver = probe(plan)
    snapshot("ik", kin, ik_cost=metrics.get("cost"))
    save(folder / "kso_metrics.json", metrics)
    report["kso"] = dict(passed=bool(ok and finite(kin)), max_violation=float(metrics["max_violation"]),
                         seconds=time.monotonic()-t)
    try:
        resolver = NameResolver(task.scene, plan, solver.collision_index, resolved_state=solver.resolved)
        violations = translate_kso(metrics, resolver)
        report["kso"]["violations"] = [v.to_dict() for v in violations[:12]]
    except Exception:
        traceback.print_exc()
    print("KSO", report["kso"], flush=True)
    if not report["kso"]["passed"]:
        return
    if banana_search:
        save(folder / "keyframes.json", {k: kin[k] for k in ("robot_xs", "obj_xs")})
    report["stage"] = "TO"
    save(folder / "report.json", report)
    t = time.monotonic()
    attempt, info, prob = optimize(plan, kin, configure=configure, **req)
    results = attempt.results
    snapshot("to", results, to_cost=attempt.cost, to_converged=attempt.converged, to_iterate=info.iterate)
    if info.best is not None:
        snapshot("best", info.best)
    save(folder / "to_constraints.json", info.rows)
    report["to"] = dict(status=info.status, fail_reason=info.fail_reason, outer_iters=info.outer_iters,
                        stalled=info.stalled,
                        best_outer_iter=results.get("best_iterate", {}).get("outer_iter"),
                        rescues=info.rescues, best_prim=info.best_prim, max_violation=info.max_violation,
                        total_violation=info.constraint_violation, cost=attempt.cost,
                        build_s=prob.build_time_s, solve_s=info.solve_time_s, seconds=time.monotonic()-t,
                        violations=(attempt.violations or [])[:12],
                        passed=bool(attempt.converged and info.iterate == "final"
                                    and 0 <= info.max_violation <= .05 and finite(results)
                                    and np.isfinite(attempt.cost) and np.all(np.asarray(results["step_ts"]) > 0)))
    print("TO", report["to"], flush=True)
    if not report["to"]["passed"]:
        if banana_search and info.best is not None:
            save(folder / "report.json", report)
            try:
                report["best_replay"] = verify(prob.task, folder / "best_run.pkl", grid=20)
            except Exception as exc:
                report["replay_error"] = repr(exc)
        return
    report["stage"] = "verification"
    save(folder / "report.json", report)
    t = time.monotonic()
    replay = verify(prob.task, folder / "to_run.pkl", grid=20)
    end = terminal(task, plan, results)
    report.update(verification=replay, thresholds=THRESHOLDS, terminal=end,
                  verification_s=time.monotonic()-t)
    report["accepted"] = bool(replay["original_start"] and replay["discrete_goal"] and end["met"]
                              and replay["physical_pass"] and finite(replay["worst_physical"]))
    report["stage"] = "accepted" if report["accepted"] else "verification"


if __name__ == "__main__":
    folder = Path(sys.argv[1]).resolve()
    report = dict(accepted=False, scene=task.scene.name, stage="input", start_unix=time.time())
    np.random.seed(42)
    try:
        with capture(folder / "performance.jsonl", scene=task.scene.name):
            solve(folder, report)
    except Exception as error:
        report["error"] = f"{type(error).__name__}: {error}"
        traceback.print_exc()
    finally:
        report["end_unix"] = time.time()
        save(folder / "report.json", report)
        print(json.dumps(clean(report), default=str), flush=True)
