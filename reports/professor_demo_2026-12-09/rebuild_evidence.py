"""Rebuild evidence.json with the repository FARO Python environment, from the repo root."""
import csv
import json
import pickle
import sqlite3
from collections import Counter
from pathlib import Path
from statistics import mean

import numpy as np
from _task_loader import load_task
from to_eval import goal_check
from trajectory_check import check

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
SCENES = {
    # local node budget including seed, paper Table 1 MD Valid %
    "banana_real": (27, 70.30), "box_stacking": (11, 63.63),
    "climb_table_with_box": (13, 53.84), "long_dist_pick_place": (20, 70.00),
    "move_through_clutter": (15, 73.33), "parkour_pick_place_1": (40, 38.88),
    "parkour_pick_place_2": (34, 67.64), "under_table_pick_place": (14, 71.42),
}


def qwen_outcome(metrics):
    if metrics.get("is_duplicate"):
        return "duplicate"
    if metrics.get("goal_match") is False:
        return "discrete_goal_mismatch"
    if metrics.get("ik_feasible") is False:
        return "kso_false"
    if metrics.get("ik_feasible") is True:
        return "strict" if metrics.get("to_converged") is True else "kso_only"
    return "other_or_missing"


def read_qwen(scene):
    database, = (ROOT / "results/md_qwen_campaign" / scene).glob("job_5456437*/programs.sqlite")
    with sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True) as db:
        records = db.execute("select generation, public_metrics from programs where generation>0")
        outcomes = {}
        for generation, raw in records:
            category = qwen_outcome(json.loads(raw or "{}"))
            if outcomes.setdefault(generation, category) != category:
                raise ValueError(f"Inconsistent generation {generation} in {database}")
    disk_success = []
    for path in database.parent.glob("gen_*/results/metrics.json"):
        if qwen_outcome(json.loads(path.read_text()).get("public", {})) == "strict":
            disk_success.append(int(path.parent.parent.name[4:]))
    assert sorted(disk_success) == sorted(g for g, cat in outcomes.items() if cat == "strict")
    return dict(job=database.parent.name, counts=dict(Counter(outcomes.values())), strict_generations=sorted(disk_success))


def verify_trajectory(row, task):
    path = ROOT / row["run_dir"] / "results"
    extra = json.loads((path / "extra.json").read_text())
    with (path / "to_run.pkl").open("rb") as fp:
        result = pickle.load(fp)["results"]
    plan = {key: [tuple(mode) for mode in sequence] for key, sequence in extra["contact_mode_seq"].items()}
    report = check(task, plan, result)
    goal = goal_check(task, result)
    assert goal["met"] == extra["to_goal"]["met"]
    return dict(scene=row["scene"], generation=int(row["generation"]), path=row["run_dir"],
                modes=len(plan["left_sole"]), nodes=report["nodes"],
                duration_s=float(np.sum(result["step_ts"])), physical_pass=report["pass"],
                failures=report["fails"], worst=report["worst"], goal=goal,
                endpoint_xyz_m={name: xyz[[0, -1], :3].tolist() for group in ("robot_xs", "obj_xs")
                                for name, xyz in result[group].items()})


def main():
    with (ROOT / "reports/astra_contact_plan_audit.csv").open() as fp:
        rows = [r for r in csv.DictReader(fp) if r["scene"] in SCENES and int(r["generation"])]
    scenes = {}
    physics = []
    score_counts = Counter()
    for scene, (budget, paper) in SCENES.items():
        scene_rows = [r for r in rows if r["scene"] == scene]
        qwen = read_qwen(scene)
        by_round = {}
        for config in ("50/50/0", "60/30/10"):
            rr = sorted((r for r in scene_rows if r["config"] == config), key=lambda r: int(r["generation"]))
            counts = dict(Counter(r["outcome"] for r in rr))
            strict = [r for r in rr if r["outcome"] == "TO converged"]
            assert len(rr) == budget - 1
            by_round[config] = dict(counts=counts, passed_kso=sum(r["ik_feasible"] == "True" for r in rr),
                                    strict=len(strict), job=Path(rr[0]["run_dir"]).parent.name)
            if scene == "parkour_pick_place_2":
                raised = [r for r in rr if any(s != "1" for s in r["sole_support_ids"].split())]
                by_round[config]["route_audit"] = dict(raised=len(raised), floor_only=len(rr)-len(raised),
                        raised_success=sum(r in strict for r in raised), floor_success=sum(r not in raised for r in strict),
                        first_success_generation=int(strict[0]["generation"]), first_success_rank_among_raised=raised.index(strict[0])+1)
            if config == "60/30/10":
                task = load_task(scene=f"motiondisco.{scene}", initial_condition="default")
                physics.extend(verify_trajectory(r, task) for r in strict)
                for r in rr:
                    metrics = json.loads((ROOT / r["run_dir"] / "results/metrics.json").read_text())
                    if metrics.get("combined_score", 0) > 0:
                        score_counts[r["outcome"]] += 1
        scenes[scene] = dict(budget=budget, paper_percent=paper, qwen=qwen, astra=by_round)
    def macro(values):
        return 100 * mean(float(n) / s["budget"] for n, s in zip(values, scenes.values()))
    scores = {c: macro(s["astra"][c]["strict"] for s in scenes.values()) for c in ("50/50/0","60/30/10")}
    scores.update(paper_percent=mean(s["paper_percent"] for s in scenes.values()),
                  qwen_percent=macro(s["qwen"]["counts"].get("strict",0) for s in scenes.values()),
                  fixed_pool_kso_ceiling_percent=macro(s["astra"]["60/30/10"]["passed_kso"] for s in scenes.values()))
    data = dict(paper="https://arxiv.org/html/2606.06139#S4.T1", scenes=scenes, macro_percent=scores,
                latest_positive_scores=dict(score_counts), latest_strict_trajectory_checks=physics)
    assert len(physics) == 25
    (OUT / "evidence.json").write_text(json.dumps(data, indent=2, default=lambda v:v.item()) + "\n")


if __name__ == "__main__":
    main()
