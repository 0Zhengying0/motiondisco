"""Evaluate the archived g21 and a matched tabletop crossing on Vega."""

import json
import sys
from pathlib import Path


def run_planning():
    """Treatment: change the contacted surface only, keeping g21's swing timing."""
    from parkour_g21 import run_planning as floor_route

    plan, scene = floor_route()
    for sole in ("left_sole", "right_sole"):
        for mode in range(8, 17):
            if plan[sole][mode]:
                assert plan[sole][mode] == (1, 1)
                plan[sole][mode] = (2, 1)
    return plan, scene


def evaluate_arm(arm, output):
    import parkour_g21
    from evaluate import main as evaluate
    from plan_checks import schedule_errors

    inputs = Path(__file__).resolve().parent
    original = json.loads((inputs / "historical_contacts.json").read_text())
    baseline, _ = parkour_g21.run_planning()
    if json.loads(json.dumps(baseline)) != original:
        raise ValueError("The live g21 generator no longer matches its archived evaluation.")
    variants = {"floor": parkour_g21, "table": sys.modules[__name__]}
    program = variants[arm]
    plan, _ = program.run_planning()
    if schedule_errors(plan) or {len(seq) for seq in plan.values()} != {27}:
        raise ValueError(f"Unexpected {arm} schedule: {schedule_errors(plan)}")

    results = output / arm / "gen_21" / "results"
    results.mkdir(parents=True)
    (results.parent / "input_contacts.json").write_text(json.dumps(plan, indent=2))
    evaluate(str(Path(program.__file__).resolve()), str(results),
             scene="motiondisco.parkour_pick_place_1", initial_condition="default",
             score_mode="legacy", diversity=False)
    correct = json.loads((results / "correct.json").read_text())
    extra = json.loads((results / "extra.json").read_text())
    metrics = json.loads((results / "metrics.json").read_text())
    diag = extra.get("ik_diagnosis") or {}
    public = metrics["public"]
    if (not correct["correct"] or extra.get("ik_import_error") or diag.get("solver_error")
            or public.get("ik_feasible") is None or diag.get("kind") == "pending"):
        raise RuntimeError(f"Incomplete evaluation: see {results}")
    # A time-limited prefix search can return a bracket. Its upper bound
    # identifies a failing prefix, but not necessarily the first bad mode.
    break_mode = public.get("kso_first_infeasible_mode")
    break_range = None
    if diag.get("kind") == "prefix" and diag.get("first_infeasible_modes") is not None:
        lower = diag.get("last_feasible_modes") or 0
        upper = diag["first_infeasible_modes"] - 1
        break_range = [lower, upper]
        break_mode = upper if lower == upper else None
    summary = {
        "arm": arm, "ik_feasible": public["ik_feasible"],
        "kso_goal_mode": public.get("kso_goal_mode"),
        "first_break_mode": break_mode, "first_break_mode_range": break_range,
        "break_event": diag.get("break_event") if break_mode is not None else None,
        "diagnosis": diag.get("kind"),
        "diagnosis_timed_out": bool(diag.get("timed_out")),
        "feedback": metrics.get("text_feedback"),
    }
    # Keep full-plan and first-failing-prefix residuals distinct. An unreported
    # gap is missing data, including when a different prefix broke first.
    for key, details in (("prefix", diag.get("prefix_violation_details")),
                         ("full", extra.get("kso_violations"))):
        gaps = {}
        for v in details or []:
            sole = v.get("subject")
            if (v.get("mode") == 21 and sole in ("left_sole", "right_sole")
                    and v.get("family") == "gap" and v.get("other") == "floor surface"):
                gaps[sole] = max(gaps.get(sole, 0), v["value"])
        summary[key + "_mode21_max_floor_gap_m"] = gaps
    report = json.dumps(summary, indent=2, ensure_ascii=False)
    (output / arm / "summary.json").write_text(report + "\n")
    print(report, flush=True)


if __name__ == "__main__":
    evaluate_arm(sys.argv[1], Path(sys.argv[2]).resolve())
