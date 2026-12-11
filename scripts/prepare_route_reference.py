"""Freeze scene-specific solver trajectories and matching contact programs for reuse."""
import argparse
import hashlib
import json
from pathlib import Path
import pickle
import shutil


def record_checksums(directory):
    lines = [f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.name}\n"
             for f in sorted(directory.iterdir())]
    (directory / "sha256.txt").write_text("".join(lines))


def prepare_parkour2(repo, output):
    """Keep the original known success identifiable when scoring novel descendants."""
    relative = Path("results/md_astra_experiments/sticking_prompt/parkour_pick_place_2/"
                    "job_53183996_7_codex_astra/gen_21")
    archived = repo / relative
    metrics = json.loads((archived / "results/metrics.json").read_text())["public"]
    assert metrics["ik_feasible"] and metrics["to_converged"] and metrics["kso_goal_mode"] == "hard"
    directory = output / "parkour_pick_place_2"
    directory.mkdir(parents=True, exist_ok=False)
    for name in ("ik_run.pkl", "to_run.pkl"):
        shutil.copyfile(archived / "results" / name, directory / name)
    shutil.copyfile(archived / "main.py", directory / "initial.py")
    (directory / "provenance.json").write_text(json.dumps(
        {"source": str(relative), "previously_successful": True, "metrics": metrics}, indent=2))
    record_checksums(directory)


def prepare_replayed_parent(run, output):
    """Choose one complete native success using its saved trajectory and the original scene."""
    from _task_loader import load_task
    from verify_route_trajectory import verify

    scene = run.parent.name
    descriptions = {
        "banana_real": "grasp",
        "parkour_pick_place_1": "place_box_on_table",
        "parkour_pick_place_2": "place_box_on_table",
    }
    if scene not in descriptions:
        raise ValueError(f"Expected a run under one of {', '.join(descriptions)}")
    task = load_task("motiondisco." + scene, "default", descriptions[scene])
    candidates = []
    for path in run.glob("gen_*/results/metrics.json"):
        metrics = json.loads(path.read_text())
        public = metrics["public"]
        if ("execution_time_mean" not in metrics or public.get("ik_feasible") is not True
                or public.get("to_converged") is not True):
            continue
        generation = path.parent.parent
        trajectory = path.parent / "to_run.pkl"
        if not trajectory.is_file() or not (generation / "main.py").is_file():
            continue
        checked = verify(task, trajectory)
        if not (checked["original_start"] and checked["discrete_goal"] and checked["physical_pass"]):
            continue
        errors = checked["final_position_error_m"]
        if not errors:
            continue
        rank = (max(errors.values()), checked["modes"], int(generation.name.split("_")[1]))
        candidates.append((rank, generation, checked, public))
    if not candidates:
        raise ValueError(f"No physically verified native success with the original start in {run}")
    _, parent, checked, public = min(candidates, key=lambda candidate: candidate[0])
    directory = output / scene
    directory.mkdir(parents=True, exist_ok=False)
    shutil.copyfile(parent / "main.py", directory / "initial.py")
    shutil.copyfile(parent / "results/to_run.pkl", directory / "to_run.pkl")
    ik = parent / "results/ik_run.pkl"
    if public.get("kso_goal_mode") == "hard" and ik.is_file():
        shutil.copyfile(ik, directory / "ik_run.pkl")
    provenance = {
        "source": str(parent),
        "previously_successful": True,
        "eligible_candidates": len(candidates),
        "selection": "Minimum worst final position error among native successes passing replay",
        "independent_verification": checked,
    }
    (directory / "provenance.json").write_text(json.dumps(provenance, indent=2) + "\n")
    record_checksums(directory)
    return parent


def prepare_push(repo, output, solved):
    metrics = json.loads((solved / "kso.json").read_text())
    assert metrics["feasible"] and metrics["max_violation"] < 0.01
    plan = json.loads((solved / "contacts.json").read_text())
    with (solved / "kso.pkl").open("rb") as f:
        trajectory = pickle.load(f)
    directory = output / "parkour_pick_place_1"
    directory.mkdir(parents=True, exist_ok=False)
    with (directory / "ik_run.pkl").open("wb") as f:
        pickle.dump(dict(results=trajectory, contact_mode_seq=plan), f)
    shutil.copyfile(repo / "examples/loco_manipulation/initial_parkour_push.py", directory / "initial.py")
    (directory / "provenance.json").write_text(json.dumps(
        {"source": str(solved), "full_task_kso": metrics, "previously_to_converged": False}, indent=2))
    record_checksums(directory)


def prepare(repo, output):
    output.mkdir(parents=True, exist_ok=False)
    banana = output / "banana_real"
    banana.mkdir()
    archived = repo / "results/md_astra_campaign/banana_real/job_52346082_0_codex_astra/gen_18"
    metrics = json.loads((archived / "results/metrics.json").read_text())["public"]
    assert metrics["kso_goal_mode"] == "hard" and not metrics["to_converged"]
    for name in ("ik_run.pkl", "to_run.pkl"):
        shutil.copyfile(archived / "results" / name, banana / name)
    shutil.copyfile(archived / "main.py", banana / "initial.py")
    parkour = output / "parkour_pick_place_1"
    parkour.mkdir()
    archived = repo / "results/diagnostics/parkour1_goal_path_53183594"
    plan = json.loads((archived / "inputs/table.json").read_text())
    with (archived / "staged/kso_25.pkl").open("rb") as f:
        solved = pickle.load(f)
    with (parkour / "ik_run.pkl").open("wb") as f:
        pickle.dump(dict(results=solved, contact_mode_seq=plan), f)
    original = repo / "results/md_astra_campaign/parkour_pick_place_1/job_52686782_6_codex_astra/gen_21/main.py"
    source = original.read_text()
    start = source.index("    # Retain")
    end = source.index("    # Guide", start)
    source = source[:start] + """    append_mode(plan, **grasp)
    append_mode(plan, white_box=())
    # Carry over the short table before approaching the high table.
    for step in range(12):
        surface = (1, 1) if step < 5 else (2, 1)
        if step % 2:
            append_mode(plan, left_sole=(), right_sole=surface)
        else:
            append_mode(plan, left_sole=surface, right_sole=())
    append_mode(plan, left_sole=(2, 1), right_sole=(2, 1))
    # Descend on the side facing the high table.
    append_mode(plan, right_sole=())
    append_mode(plan, right_sole=(1, 1), left_sole=())
    append_mode(plan, left_sole=(1, 1), right_sole=())
    append_mode(plan, right_sole=(1, 1), left_sole=())
    append_mode(plan, left_sole=(1, 1))

""" + source[end:]
    (parkour/"initial.py").write_text(source)
    for d in (banana, parkour):
        record_checksums(d)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--parkour2", action="store_true")
    mode.add_argument("--replay-parent", type=Path, metavar="RUN",
                      help="Select a previous native success by replaying the run's saved trajectories")
    mode.add_argument("--push-solve", type=Path)
    args = parser.parse_args()
    repo = Path(__file__).resolve().parents[1]
    if args.replay_parent:
        print(prepare_replayed_parent(args.replay_parent, args.output))
    elif args.push_solve:
        prepare_push(repo, args.output, args.push_solve)
    else:
        (prepare_parkour2 if args.parkour2 else prepare)(repo, args.output)
