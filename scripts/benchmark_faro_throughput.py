"""Replay a fixed batch of independent G1 candidates on one GPU per Slurm job."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import queue
import shutil
import statistics
import subprocess
import sys
import time

# Four successive contact modes each. Every plan starts in the resolved state.
CHANGES = {
    "hold": (),
    "left-early": ("left_sole", (1,)),
    "right-early": ("right_sole", (1,)),
    "left-late": ("left_sole", (2,)),
    "right-late": ("right_sole", (2,)),
    "left-long": ("left_sole", (1, 2)),
    "right-long": ("right_sole", (1, 2)),
    "reach-box": ("left_ee", (2, 3)),
}
SCRIPT = Path(__file__).resolve()


def evaluate(name, seed_cache):
    import numpy as np
    import ik_eval
    import to_eval
    from _task_loader import flat_contact_mode, load_task
    from faro.search.goal import PositionTarget, TerminalGoal

    np.random.seed(0)
    task = load_task("example_scene", "default")
    rid = task.robot_id
    target = task.resolved_state.robots[rid].q[:3] + [0., 0., -.02]
    goal = TerminalGoal(kso="hard", to="hard", robots={rid: PositionTarget(target)})
    task = replace(task, terminal_goal=goal)
    plan = {key: [contact] * 4 for key, contact in
            flat_contact_mode(task.resolved_state.contact_mode).items()}
    if CHANGES[name]:
        channel, modes = CHANGES[name]
        for mode in modes:
            plan[channel][mode] = (task.scene.face_id("box1", "left"), 1) if channel == "left_ee" else ()
    if seed_cache:
        # check_plan can use the soft formulation after a failed hard solve.
        native = ik_eval._make_kso_task(task, replace(goal, kso="soft"), 4)
        if not hasattr(native.collision_mgr, "cuda_queries"):
            raise RuntimeError("The scene did not activate GPU geometry")
    started = time.monotonic()
    cost, trajectory, error = ik_eval.check_plan(task, plan, attempts=1)
    if error:
        raise RuntimeError(error)
    kso = cost is not False
    row = dict(candidate=name, plan=plan, kso=kso, kso_s=time.monotonic()-started,
               to_status=None, valid=False, goal_met=None, max_violation=None)
    if kso:
        if trajectory is None:
            raise RuntimeError("Missing feasible KSO trajectory")
        started = time.monotonic()
        result = to_eval.solve_to(task, plan, nodes_per_mode=4, time_per_mode=.4,
                                  kso_results=trajectory, segment_modes=0)
        if not np.isfinite(result.max_constraint_violation):
            raise RuntimeError("Nonfinite TO residual")
        row.update(to_s=time.monotonic()-started, to_status=int(result.status),
                   valid=bool(result.valid), goal_met=bool(result.goal_met),
                   max_violation=float(result.max_constraint_violation))
    return row


def physical_cores():
    cores = {}
    for cpu in sorted(os.sched_getaffinity(0)):
        topology = Path(f"/sys/devices/system/cpu/cpu{cpu}/topology")
        cores.setdefault((topology.joinpath("physical_package_id").read_text(),
                          topology.joinpath("core_id").read_text()), cpu)
    selected = list(cores.values())[:4]
    if len(selected) < 4:
        raise RuntimeError(f"Four distinct physical cores required; available logical CPUs "
                           f"{sorted(os.sched_getaffinity(0))} cover {len(selected)} physical cores")
    return selected


def launch(directory, cpu, name, seed_cache=False):
    dest = directory / "candidate.json"
    cmd = ["taskset", "-c", str(cpu), sys.executable, str(SCRIPT),
           "--candidate", name, "--output", str(dest)]
    if seed_cache:
        cmd.append("--seed-cache")
    start = time.monotonic()
    with (directory / "candidate.log").open("w") as log:
        proc = subprocess.run(cmd, cwd=directory, stdout=log, stderr=subprocess.STDOUT)
    end = time.monotonic()
    if proc.returncode:
        tail = (directory / "candidate.log").read_bytes()[-6000:].decode(errors="replace")
        raise RuntimeError(f"{name} exited with {proc.returncode}\n{tail}")
    row = json.loads(dest.read_text())
    row.update(cpu=cpu, start=start, end=end, latency_s=end-start)
    return row


def batch(names, slots):
    available = queue.Queue()
    for slot in slots:
        available.put(slot)

    def run(name):
        slot = available.get()
        try:
            return launch(*slot, name)
        finally:
            available.put(slot)

    started = time.monotonic()
    with ThreadPoolExecutor(max_workers=len(slots)) as pool:
        rows = list(pool.map(run, names))
    elapsed = time.monotonic()-started
    for row in rows:
        row["start"] -= started
        row["end"] -= started
    return dict(workers=len(slots), elapsed_s=elapsed, candidates_per_min=60*len(names)/elapsed,
                rows=rows)


def save(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")
    tmp.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--check-cores", action="store_true",
                        help="Check the current CPU allocation and exit before staging the environment")
    parser.add_argument("--candidate", choices=CHANGES)
    parser.add_argument("--seed-cache", action="store_true")
    args = parser.parse_args()
    if args.check_cores:
        print(f"Four physical cores available; worker CPU IDs: {physical_cores()}", flush=True)
        return
    if args.output is None:
        parser.error("--output is required for a benchmark run")
    if args.candidate:
        save(args.output, evaluate(args.candidate, args.seed_cache))
        return
    cores = physical_cores()
    settings = dict(MOTIONDISCO_SOLVER_DEVICE="geometry", SHINKA_KSO_BUCKET="0",
                    SHINKA_TO_MAX_ITERS="30", SHINKA_TO_WARM_START="0", SHINKA_TO_N_JOB="1",
                    SHINKA_TO_SEGMENT_WORKERS="1", MKL_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1",
                    OMP_NUM_THREADS="1", PYTHONHASHSEED="0", SHINKA_TO_PHYSICAL_CHECK="1")
    if "libmotiondisco_cuda.so" in os.environ.get("LD_PRELOAD", ""):
        raise RuntimeError("Geometry benchmark requires the original CPU linear solvers")
    os.environ.update(settings)
    cwd = Path.cwd()
    gpu = subprocess.check_output(["nvidia-smi", "--query-gpu=name,uuid,driver_version",
                                   "--format=csv,noheader"], text=True).strip()
    data = dict(job=os.environ.get("SLURM_JOB_ID"), host=os.uname().nodename, gpu=gpu,
                visible_devices=os.environ.get("CUDA_VISIBLE_DEVICES"), cores=cores, settings=settings,
                script_sha256=hashlib.sha256(SCRIPT.read_bytes()).hexdigest(), batches=[])
    print(f"Prebuilding hard/soft KSO and TO, assigned CPUs {cores}", flush=True)
    warm = launch(cwd, cores[0], "hold", seed_cache=True)
    if not warm["valid"]:
        raise RuntimeError(f"Baseline warm-up failed: {warm}")
    slots = []
    for i, cpu in enumerate(cores):
        directory = cwd / f"slot-{i}"
        directory.mkdir()
        for cache in ("moto_gen", "solvers"):
            shutil.copytree(cwd / cache, directory / cache)
        slots.append((directory, cpu))
    ref = {}
    names = list(CHANGES)
    for repeat, order in enumerate(((1, 2, 4), (2, 4, 1), (4, 1, 2))):
        for workers in order:
            print(f"Starting repeat {repeat+1}, workers {workers}", flush=True)
            result = batch(names, slots[:workers])
            result["repeat"] = repeat+1
            mismatches = []
            for row in result["rows"]:
                signature = [row[k] for k in ("plan", "kso", "to_status", "goal_met", "valid")]
                if ref.setdefault(row["candidate"], signature) != signature:
                    mismatches.append(row["candidate"])
            result["mismatches"] = mismatches
            data["batches"].append(result)
            save(args.output, data)
            print(f"{workers} workers: {result['elapsed_s']:.2f} s, mismatches={mismatches}", flush=True)
    data["median_s"] = {w: statistics.median(b["elapsed_s"] for b in data["batches"]
                                             if b["workers"] == w) for w in (1, 2, 4)}
    save(args.output, data)
    if any(b["mismatches"] for b in data["batches"]):
        raise SystemExit("Candidate outcomes differed; inspect per-batch results")


if __name__ == "__main__":
    main()
