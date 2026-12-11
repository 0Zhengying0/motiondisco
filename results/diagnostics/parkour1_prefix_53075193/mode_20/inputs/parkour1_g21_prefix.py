"""Probe a specific prefix of an archived Parkour 1 plan with the g21 prefix solver."""

import json
import sys
from pathlib import Path

from ik_eval import PREFIX_ATTEMPTS, _failed_attempts, _pooled, _prefix_feasible
from plan_checks import schedule_errors
from shinka.performance import capture, configured_seed, derive_seed, seed_python_numpy


def evaluate_prefix(arm, output, endpoint):
    source = output / "inputs" / f"{arm}.json"
    raw = json.loads(source.read_text())
    plan = {key: [tuple(entry) for entry in seq] for key, seq in raw.items()}
    if {len(seq) for seq in plan.values()} != {27} or schedule_errors(plan):
        raise ValueError(f"Unexpected archived plan in {source}")
    if endpoint not in (16, 18, 20, 21):
        raise ValueError(f"Unexpected last mode {endpoint}")

    dest = output / arm
    dest.mkdir()
    length = endpoint + 1
    seed = derive_seed(configured_seed(), "evaluation", 21)
    seed_python_numpy(seed)
    trials = []
    with capture(dest / "performance.jsonl", scene="motiondisco.parkour_pick_place_1",
                 generation=21, arm=arm, last_mode=endpoint):
        # Identical to a single probe in the historical prefix walk: truncate
        # every channel at length and solve without imposing the final task goal.
        feasible, error = _prefix_feasible(plan, length, 27, PREFIX_ATTEMPTS, trials)
    failures = _pooled(_failed_attempts[(length, "none")])
    summary = {
        "arm": arm, "last_mode": endpoint, "num_modes": length,
        "status": "error" if error else ("feasible" if feasible else "infeasible"),
        "error": error, "evaluation_seed": seed, "attempt_limit": PREFIX_ATTEMPTS,
        "trials": trials, "failed_solve_diagnostics": failures,
    }
    (dest / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(f"{arm} modes 0–{endpoint}: {summary['status']}", flush=True)
    if error:
        raise RuntimeError(error)


if __name__ == "__main__":
    evaluate_prefix(sys.argv[1], Path(sys.argv[2]).resolve(), int(sys.argv[3]))
