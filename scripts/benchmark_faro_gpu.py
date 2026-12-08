"""Compare original CPU, batched GPU geometry, and batched geometry + CUDA linear solves."""
import argparse
from dataclasses import replace
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
DEVICES = ("cpu", "geometry", "cuda")


def solve_cases(args):
    cases = []
    if "kso" in args.stages:
        cases.append(("kso", 0))
    if "to" in args.stages:
        cases.extend(("to", n) for n in args.nodes_per_mode)
    return cases


def run_device(args):
    import numpy as np
    sys.path.insert(0, str(ROOT / "examples/loco_manipulation"))
    import ik_eval
    import to_eval
    from _task_loader import channel_name, load_task
    from faro.search.goal import PositionTarget, TerminalGoal

    device = os.environ["MOTIONDISCO_SOLVER_DEVICE"]
    task = load_task("example_scene", "default")
    rid = task.robot_id
    initial = task.resolved_state.robots[rid]
    goal = TerminalGoal(kso="hard", to="hard", robots={rid: PositionTarget(initial.q[:3] + [0., 0., -.02])})
    task = replace(task, terminal_goal=goal)
    kso_schedule = {key: [contact] * args.kso_modes for key, contact in task.resolved_state.contact_mode.items()}
    schedule = {key: [contact, contact] for key, contact in task.resolved_state.contact_mode.items()}
    plan = {channel_name(key): value for key, value in schedule.items()}

    if args.collision_only:
        from faro.collision.collision_index import CollisionIndex
        from faro.collision.collision_manager import CollisionManager
        cls = CollisionManager
        if device != "cpu":
            from cuda_geometry import BatchedCollisionManager
            cls = BatchedCollisionManager
        samples = []
        for n in args.nodes_per_mode:
            mgr = cls(task.scene, CollisionIndex.from_scene(task.scene))
            mgr.allocate(n-1)
            mgr.set_fixed_env_qs(task.resolved_state)
            robots = {k: np.tile(v.q, (n, 1)) for k, v in task.resolved_state.robots.items()}
            objects = {k: np.tile(v.q[:7], (n, 1)) for k, v in task.resolved_state.env_objects.items()}
            # Distinct states, including small relative translations along the horizon.
            robots[rid][:, 0] += np.linspace(0, .02, n)
            for i in range(-1, args.repeats):
                completed = getattr(mgr, "cuda_queries", 0)
                fallbacks = getattr(mgr, "coal_queries", 0)
                t0 = time.perf_counter()
                mgr.set_robot_trajectories(robots)
                mgr.set_movable_poses(objects)
                mgr.resolve_all()
                elapsed = time.perf_counter() - t0
                finite = all(np.isfinite(v).all() for v in mgr.buffers.coll_pair_vals.values())
                row = dict(stage="collision", nodes_per_mode=n, device=device, trial=i,
                           solve_s=elapsed, build_and_solve_s=elapsed, valid=bool(finite),
                           cuda_distance_queries=getattr(mgr, "cuda_queries", 0)-completed,
                           coal_fallback_queries=getattr(mgr, "coal_queries", 0)-fallbacks)
                print(json.dumps(row), flush=True)
                if i >= 0:
                    samples.append(row)
        args.worker.write_text(json.dumps(samples, indent=2))
        return

    rows = []
    for stage, npm in solve_cases(args):
        for i in range(-1, args.repeats):
            # Build a fresh problem with the same initial guess on every trial.
            t0 = time.perf_counter()
            if stage == "kso":
                native = ik_eval._make_kso_task(task, goal, args.kso_modes)
            else:
                problem = to_eval._build_problem(task, plan, nodes_per_mode=npm, time_per_mode=.4)
                native = problem.to_task
            mgr = native.collision_mgr
            assert device == "cpu" or hasattr(mgr, "cuda_queries")
            t1 = time.perf_counter()
            if stage == "kso":
                score = ik_eval._solve_kso(native, kso_schedule, None)
                t2 = time.perf_counter()
                violation = float(native.get_performance_metrics()["max_violation"])
                valid = score is not False and violation <= ik_eval._FEASIBILITY_TOL
            else:
                traj = to_eval._solve_problem(problem, max_iters=30)
                t2 = time.perf_counter()
                violation = float(traj.max_violation)
                valid = (traj.status == 0 and traj.best_prim < to_eval.TO_FEASIBILITY_TOL and
                         np.isfinite(traj.results["robot_xs"][rid]).all() and
                         np.allclose(traj.results["robot_xs"][rid][0], initial.x, atol=1.e-8) and
                         to_eval.goal_check(task, traj.results)["met"])
            row = dict(stage=stage, modes=args.kso_modes if stage == "kso" else 2,
                       nodes_per_mode=npm, device=device, trial=i, solve_s=t2-t1,
                       build_and_solve_s=t2-t0, max_violation=violation, valid=bool(valid),
                       cuda_distance_queries=getattr(mgr, "cuda_queries", 0),
                       coal_fallback_queries=getattr(mgr, "coal_queries", 0))
            print(json.dumps(row), flush=True)
            if i >= 0:
                rows.append(row)
            del native, mgr
            if stage == "to":
                del problem, traj
    args.worker.write_text(json.dumps(rows, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kso-modes", type=int, default=2)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--nodes-per-mode", type=int, nargs="+", default=[2, 10])
    parser.add_argument("--collision-only", action="store_true",
                        help="Measure the collision update alone, using nodes-per-mode as total nodes")
    parser.add_argument("--stages", nargs="+", choices=("kso", "to"), default=["kso", "to"])
    parser.add_argument("--devices", nargs="+", choices=DEVICES, default=list(DEVICES))
    parser.add_argument("--output", type=Path, default=Path("faro-benchmark.json"))
    parser.add_argument("--worker", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if min(args.kso_modes, args.repeats, *args.nodes_per_mode) < 1:
        parser.error("KSO modes, repeats and nodes per mode must be positive")
    if args.worker:
        run_device(args)
        return
    if "libmotiondisco_cuda.so" in os.environ.get("LD_PRELOAD", ""):
        parser.error("Run from an ordinary shell so that the CPU baseline gets the original BLASFEO")
    records = []
    with tempfile.TemporaryDirectory() as temp:
        for device in args.devices:
            dest = Path(temp) / (device + ".json")
            env = dict(os.environ, MOTIONDISCO_SOLVER_DEVICE=device)
            cmd = [str(ROOT/"scripts/with_faro_solver.sh"), sys.prefix, sys.executable, __file__,
                   "--worker", str(dest), "--repeats", str(args.repeats), "--kso-modes", str(args.kso_modes),
                   "--nodes-per-mode", *map(str, args.nodes_per_mode), "--stages", *args.stages]
            if args.collision_only:
                cmd.append("--collision-only")
            subprocess.run(cmd, env=env, check=True)
            records.extend(json.loads(dest.read_text()))
            args.output.write_text(json.dumps(records, indent=2))
    print("stage nodes/mode device  median solve(s)  median build+solve(s)  CPU/solve  feasible")
    stages = ([("collision", n) for n in args.nodes_per_mode] if args.collision_only else
              solve_cases(args))
    for stage, npm in stages:
        trials = [r for r in records if r["stage"] == stage and r["nodes_per_mode"] == npm]
        baseline = [r for r in trials if r["device"] == "cpu"]
        for device in args.devices:
            sample = [r for r in trials if r["device"] == device]
            solve = statistics.median(r["solve_s"] for r in sample)
            total = statistics.median(r["build_and_solve_s"] for r in sample)
            valid = sum(r["valid"] for r in sample)
            ratio = "n/a"
            if valid == len(sample) and baseline and all(r["valid"] for r in baseline):
                ratio = f'{statistics.median(r["solve_s"] for r in baseline)/solve:.2f}x'
            print(f"{stage:5} {npm:9} {device:8} {solve:15.4f} {total:21.4f} {ratio:>10} {valid}/{len(sample)}")
    if not all(r["valid"] for r in records):
        raise SystemExit("Some solves missed feasibility. See per-trial results before comparing speed.")


if __name__ == "__main__":
    main()
