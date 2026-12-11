"""Summarize one eight-scene Astra job array against MotionDisco Table 1."""
import argparse
import csv
import json
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
PAPER = {
    "banana_real": 70.30, "box_stacking": 63.63, "climb_table_with_box": 53.84,
    "long_dist_pick_place": 70.00, "move_through_clutter": 73.33,
    "parkour_pick_place_1": 38.88, "parkour_pick_place_2": 67.64,
    "under_table_pick_place": 71.42,
}


def summarize(campaign, job_id, selected=None, budget_override=None):
    selected = set(selected) if selected else set(PAPER)
    scenes = {}
    with (ROOT / "scripts/qwen_campaign.tsv").open() as fp:
        entries = list(csv.DictReader(fp, delimiter="\t"))
    for index, row in enumerate(entries):
        name = row["scene"].removeprefix("motiondisco.")
        if name not in selected:
            continue
        budget = int(row["nodes"]) if budget_override is None else budget_override
        if budget < 1:
            raise ValueError("The search budget must include at least the initial node")
        folder = campaign / name / f"job_{job_id}_{index}_codex_astra"
        # Slurm restarts get a new directory. Use the most recent attempt as
        # one run; mixing generations from different attempts changes the tree.
        restart_dirs = [p for p in folder.parent.glob(folder.name.replace("_codex_astra", "_r*_codex_astra"))
                        if p.name.split("_")[-3].removeprefix("r").isdigit()]
        if restart_dirs:
            folder = max(restart_dirs, key=lambda p: int(p.name.split("_")[-3][1:]))
        success, kso, missing, provisional, unreadable = [], [], [], [], []
        modes = set()
        slide_generations = []
        plans_available = 0
        for g in range(budget):
            path = folder / f"gen_{g}/results/metrics.json"
            if not path.is_file():
                missing.append(g)
                continue
            try:
                metrics = json.loads(path.read_text())
                extra_path = path.with_name("extra.json")
                extra = json.loads(extra_path.read_text()) if extra_path.exists() else {}
            except json.JSONDecodeError:
                unreadable.append(g)
                continue
            if extra.get("score_mode"):
                modes.add(extra["score_mode"])
            plan = extra.get("contact_mode_seq") or {}
            if g > 0 and plan:
                plans_available += 1
                if any(entry and entry[-1] == 2 for seq in plan.values() for entry in seq):
                    slide_generations.append(g)
            pub = metrics.get("public", {})
            passed = pub.get("ik_feasible") is True
            if passed:
                kso.append(g)
            if passed and pub.get("to_converged") is True:
                success.append(g)
            elif (pub.get("to_status") == "pending" or "provisional" in str(extra.get("to_status")).lower()
                  or (extra.get("ik_diagnosis") or {}).get("kind") == "pending"
                  or (passed and pub.get("to_converged") is None)):
                provisional.append(g)
        scenes[name] = dict(path=str(folder), budget=budget, kso_pass=kso, strict=success,
                            missing=missing, unreadable=unreadable, provisional=provisional,
                            recorded_score_modes=sorted(modes), generated_plans_available=plans_available,
                            sliding_generations=slide_generations, paper_pct=PAPER[name],
                            strict_pct=100 * len(success) / budget)
    if set(scenes) != selected:
        raise ValueError("Missing selected tasks in the scene table")
    pct = mean(s["strict_pct"] for s in scenes.values())
    target = mean(PAPER[name] for name in scenes)
    unresolved = sum(len(s[k]) for s in scenes.values() for k in ("missing", "unreadable", "provisional"))
    return dict(job_id=job_id, scope="Table 1" if selected == set(PAPER) else "selected scenes only",
                budget=sum(s["budget"] for s in scenes.values()),
                strict=sum(len(s["strict"]) for s in scenes.values()), macro_strict_pct=pct,
                unresolved_nodes=unresolved, all_node_outcomes_final=(unresolved == 0),
                paper_macro_pct=target, gap_to_paper_pp=target-pct, scenes=scenes)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("job_id", type=int)
    parser.add_argument("--campaign", type=Path, default=ROOT / "results/md_astra_experiments/strict_progress")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--scenes", nargs="+", choices=sorted(PAPER))
    parser.add_argument("--nodes-per-scene", type=int, help="Actual budget for a short targeted search")
    args = parser.parse_args()
    result = json.dumps(summarize(args.campaign, args.job_id, args.scenes, args.nodes_per_scene), indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(exist_ok=True, parents=True)
        tmp = args.output.with_suffix(".tmp")
        tmp.write_text(result)
        tmp.replace(args.output)
    else:
        print(result, end="")
