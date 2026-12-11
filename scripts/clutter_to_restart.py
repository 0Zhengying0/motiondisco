"""Compare two equally bounded TO attempts on each archived, nonconverged plan."""
import json
import pickle
import sys
import time
from pathlib import Path

from _task_loader import load_task
from shinka.performance import configured_seed, derive_seed, seed_python_numpy
import to_eval
import to_segments
from trajectory_check import check


def run(output, archive):
    task = load_task(scene="motiondisco.move_through_clutter", initial_condition="default")
    for generation in (7, 8, 10, 13, 14):
        path = archive / f"gen_{generation}" / "results"
        metrics = json.loads((path / "metrics.json").read_text())["public"]
        config, = (event for line in (path / "evaluation_performance.jsonl").read_text().splitlines()
                   if (event := json.loads(line)).get("event") == "to_config")
        if not (metrics["ik_feasible"] and metrics["to_valid"] and metrics["to_converged"] is False
                and config["segment_modes"] == 0 and config["warm_start"] == "0"
                and config["feasibility_tolerance"] == to_eval.TO_FEASIBILITY_TOL):
            raise ValueError(f"Unexpected archived solver configuration for g{generation}")
        with (path / "to_run.pkl").open("rb") as f:
            saved = pickle.load(f)
        plan = {k: [tuple(v) for v in vs] for k, vs in saved["contact_mode_seq"].items()}
        results = saved["results"]
        # Alternate order between generations to avoid always charging cold codegen to one arm.
        arms = ("cold", "trajectory") if generation % 2 else ("trajectory", "cold")
        for arm in arms:
            dest = output / f"gen_{generation}" / arm
            dest.mkdir(parents=True)
            seed_python_numpy(derive_seed(configured_seed(), "evaluation", generation))
            prob = to_eval._build_problem(task, plan, nodes_per_mode=config["nodes_per_mode"],
                                          time_per_mode=config["time_per_mode"])
            guess = None
            if arm == "trajectory":
                x0, u0 = to_segments.warm_start_dicts(results)
                u0["t_scale"] = to_segments.polish_t_scale(results["step_ts"], prob.to_task.dt_traj)
                guess = (x0, u0)
            start = time.monotonic()
            solved = to_eval._solve_problem(prob, guess=guess, max_iters=100)
            elapsed = time.monotonic() - start
            attempt = to_eval._finalize(prob, solved)
            physical = check(task, plan, attempt.results)
            report = dict(generation=generation, arm=arm, outer_iter_limit=100,
                          outer_iters=solved.outer_iters, solve_seconds=elapsed, build_seconds=prob.build_time_s,
                          status=attempt.status, converged=bool(attempt.converged), goal=attempt.goal,
                          physical_pass=bool(physical["pass"]), physical_failures=physical["fails"],
                          max_violation=attempt.max_violation, fail_reason=attempt.fail_reason)
            if attempt.converged:
                with (dest / "to_run.pkl").open("wb") as f:
                    pickle.dump(dict(contact_mode_seq=plan, results=attempt.results), f)
            (dest / "summary.json").write_text(json.dumps(report, indent=2) + "\n")
            print(json.dumps(report), flush=True)
            del prob, solved, attempt


if __name__ == "__main__":
    run(Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve())
