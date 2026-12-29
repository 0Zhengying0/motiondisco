"""Free-form Astra/FARO experiment. A new lab per scene and a separate trusted verifier."""
import collections
import importlib.metadata
import json
import os
from pathlib import Path
import re
import resource
import shutil
import stat
import sys
import time
import traceback

from client import MODEL, ask, dump, run
from isolation import command

HERE = Path(__file__).resolve().parent
SCRATCH = Path(os.environ["ASTRA_SCRATCH"])
OUT = Path(os.environ["ASTRA_DIR"])
HISTORY = OUT / "turns"
START = float(os.environ["ASTRA_START"])
END = float(os.environ.get("SLURM_JOB_END_TIME", START+8*3600)) - 120
PROBE = "--probe" in sys.argv
SCENE = os.environ["SHINKA_LOCOMANIP_SCENE"]


def remaining():
    return END-time.time()


def tail(path, limit=5000):
    if not path.exists():
        return ""
    with path.open("rb") as stream:
        stream.seek(max(0, path.stat().st_size-limit))
        return stream.read().decode(errors="replace")


def copy_data(path, dest):
    if path.exists() and stat.S_ISREG(path.lstat().st_mode):
        shutil.copyfile(path, dest)
        return True
    return False


def execute(folder, code, gpu):
    program = folder / "action.py"
    program.write_text(code)
    box = SCRATCH / ("send-"+folder.name)
    box.mkdir()
    args = command(SCRATCH, HISTORY, box, program, gpu)
    log = folder / "action.log"
    dump(folder / "sandbox.json", args)
    stats = run(args, SCRATCH, log, remaining())
    copy_data(box / "probes.jsonl", folder / "probes.jsonl")
    msg = f"Python exit {stats['exit']} after {stats['seconds']:.1f}s (124=timeout)\n"
    msg += tail(log, 10000) + "\n" + tail(log.with_suffix(".stderr"), 3500)
    # Copy all submissions even if the first one succeeds.
    queue = []
    files = (p for p in box.iterdir() if re.fullmatch(r"[0-9]+\.json", p.name))
    for path in sorted(files, key=lambda p: (len(p.stem.lstrip("0")), p.stem.lstrip("0"), p.name)):
        target = folder / path.stem
        target.mkdir()
        if copy_data(path, target / "request.json"):
            queue.append(target)
        else:
            msg += f"\nSkipped {path.name}: expected a regular JSON file."
    return msg, queue


def certify(target):
    log = target / "solver.log"
    stats = run([sys.executable, "-P", str(HERE / "gate.py"), str(target)],
                SCRATCH / "gate", log, remaining())
    path = target / "report.json"
    data = json.loads(path.read_text()) if path.exists() else {}
    if stats["exit"] or "end_unix" not in data:
        data.update(accepted=False, process_exit=stats["exit"], log=tail(log, 1500))
    if not data.get("accepted"):
        data["stderr"] = tail(log.with_suffix(".stderr"), 1500)
    return data


def prepare():
    from lab import brief, encode
    info = json.loads(json.dumps(brief(), default=encode, allow_nan=False))
    dump(OUT / "scene.json", info)
    print("Scene loaded", info["scene"], flush=True)
    gpu = not PROBE
    for test in ("gpu", "cpu") if gpu else ("cpu",):
        folder = OUT / ("check-"+test)
        folder.mkdir()
        check = ("import ctypes,sys,os\n"
                 "if os.environ['MOTIONDISCO_SOLVER_DEVICE']=='geometry':\n"
                 "    assert ctypes.CDLL(sys.prefix+'/lib/libmotiondisco_geometry.so').md_geometry_probe()\n"
                 "from lab import *\nprint(task.scene.name, 'lab ready', os.environ['MOTIONDISCO_SOLVER_DEVICE'])\n")
        msg, _ = execute(folder, check, gpu)
        print(msg, flush=True)
        if SCENE+" lab ready" in msg:
            return info, SCENE+" lab ready geometry" in msg
        gpu = False
    raise RuntimeError("Python sandbox failed self-check")


def preflight():
    info, _ = prepare()
    folder = HISTORY / "0001"
    folder.mkdir()
    # Independent negative control, never a benchmark candidate.
    code = "from lab import *\np=get_initial_mode()\nappend_mode(p)\nsubmit(p,iterations=8)\n"
    msg, queue = execute(folder, code, False)
    print(msg, flush=True)
    assert queue
    ret = certify(queue[0])
    print("Negative control:", ret, flush=True)
    if ret.get("accepted") or not ret.get("kso", {}).get("passed") or "to" not in ret:
        raise RuntimeError("Check negative control")

def prompt_for(scene, turn, recent, notebook, stop_on_to=False):
    stop = ("Stop on the first independent full TO pass. Replay is reported separately."
            if stop_on_to else "The run continues until full independent acceptance or the deadline.")
    seed_hint = ""
    if os.environ.get("HYDROGEN_SEED_DIR"):
        seed_hint = (
            "\n\nTARGETED TO-REPAIR ANCHOR (DO NOT START FROM SCRATCH):\n"
            "Prior Astra runs passed KSO 51 times on banana_real, but TO passed 0/51 times.\n"
            "The best prior candidate is preloaded in /lab/seed/ (plan.json, request.json, report.json, "
            "ik_run.pkl, best_run.pkl, to_run.pkl):\n"
            "- 14 modes, KSO PASS (max_violation=0.0092), TO 900 iters, best_prim=0.5414, final_max=3.9595.\n"
            "- Dominant TO bottlenecks across all prior runs:\n"
            "  1. Hand friction cone at final banana grasp (left_ee/right_ee on banana left/right, 3.3-14.9 N).\n"
            "  2. Robot torque/power limits during climb & final grasp (4.0-37.3 N*m).\n"
            "  3. Foot friction cone during stepping/transition & crate-top stance (0003/0000 worst: mode 6 "
            "left_sole on floor surface = 3.96 N).\n"
            "STRATEGY (ACT FAST — DO NOT WASTE TURNS INSPECTING SOURCE CODE):\n"
            "Prior run 54893398_0 tested 14-mode seed with warm='pose', seconds=1.5, presolve=15, hard_to=False, "
            "iterations=900 and achieved best_prim=0.6251 at iter 888/900 (STILL IMPROVING! build_s=6.25s).\n"
            "1. On Turn 1, IMMEDIATELY load /lab/seed/plan.json, ik_run.pkl, and best_run.pkl and submit a small "
            "batch of warm-started candidates directly with submit(p, kso=ik, to=best, ...):\n"
            "   - Try iterations=1500 (or 1800) with warm='pose', seconds=1.5/2.0/2.5, presolve=15/30.\n"
            "   - Try adjusting weights (positive multipliers) to prioritize feasibility over smoothness/effort.\n"
            "   - Try small bottleneck edits (e.g. extending mode 13 duration or inserting a double-support buffer).\n"
            "2. Only inspect diagnostics in /lab if fast (<10s). Never spend whole turns reading solver source code.\n"
        )
    return ((HERE / "instructions.txt").read_text()
            + "\n" + stop
            + seed_hint
            + "\nScene (SI units)\n" + json.dumps(scene) +
            f"\nTurn {turn}. About {int(remaining())} seconds remain, including model and solver runtime.\n"
            + "Recent experiment notes\n" + "\n".join(notebook)[-5000:]
            + "\nRecent actions and observations, oldest to newest\n" + "\n".join(recent)[-35000:])


def metrics(start, calls, completed, metered, usage, submitted, phase_times):
    now = time.time()
    children = resource.getrusage(resource.RUSAGE_CHILDREN)
    this = resource.getrusage(resource.RUSAGE_SELF)
    elapsed = now-START
    return dict(elapsed_s=elapsed, experiment_s=now-start, setup_s=start-START,
                model_calls=calls, completed_calls=completed, calls_with_usage=metered,
                usage=dict(usage), unmetered_calls=calls-metered, currency_cost=None,
                wall_s_by_phase=dict(phase_times), attempted_validations=submitted,
                allocated_gpu_hours=elapsed/3600, allocated_cpu_hours=elapsed*int(os.environ["SLURM_CPUS_PER_TASK"])/3600,
                runner_and_children_cpu_s=sum(x.ru_utime+x.ru_stime for x in (children, this)),
                max_process_rss_kib=max(this.ru_maxrss, children.ru_maxrss), as_of_unix=now)


def experiment(*, stop_on_to=False):
    os.environ["ASTRA_DEADLINE"] = str(END)
    scene, gpu = prepare()
    config = dict(model=MODEL, effort="high", python=sys.version, lab_gpu=gpu, search="free",
                  stop_on="to.passed" if stop_on_to else "accepted",
                  env={k: v for k, v in os.environ.items() if k.startswith("SHINKA_") or k in (
                      "SLURM_JOB_ID", "SLURM_CPUS_PER_TASK", "SLURM_JOB_GPUS", "SLURMD_NODENAME",
                      "SLURM_ARRAY_TASK_ID", "SLURM_JOB_START_TIME", "SLURM_JOB_END_TIME",
                      "MOTIONDISCO_SOLVER_DEVICE", "MOTIONDISCO_SEED", "MOTO_SYNC_CODEGEN",
                      "ACADOS_EXT_FUN_COMPILE_FLAGS", "OMP_NUM_THREADS")})
    config["packages"] = {}
    for package in ("numpy", "scipy", "mujoco", "pin", "casadi", "acados_template", "moto", "faro"):
        try:
            config["packages"][package] = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            pass
    dump(OUT / "config.json", config)
    start = time.time()
    calls = completed = metered = submitted = errors = 0
    tokens = collections.Counter()
    phase_times = collections.Counter()
    recent = collections.deque(maxlen=5)
    notebook = collections.deque(maxlen=15)
    milestones = {}

    def update(state, target=None, to_target=None, **details):
        cost = metrics(start, calls, completed, metered, tokens, submitted, phase_times)
        result = dict(scene=SCENE, state=state, job=os.environ["MOTIONDISCO_JOB_ID"], start_unix=START,
                      spent=cost, first_success=cost if target else None,
                      solution=str(target.relative_to(OUT)) if target else None, **details)
        first_to = to_target is not None and not milestones
        if first_to:
            milestones.update(first_to=cost, to_solution=str(to_target.relative_to(OUT)))
        result.update(milestones)
        if first_to:
            (OUT / "to_solution").symlink_to(to_target.relative_to(OUT), target_is_directory=True)
            dump(OUT / "first_to.json", result)
        if target:
            dump(OUT / "first_success.json", result)
            (OUT / "solution").symlink_to(target.relative_to(OUT), target_is_directory=True)
        dump(OUT / "status.json", result)
        with (OUT / "timeline.jsonl").open("a") as f:
            f.write(json.dumps(result)+"\n")
        print(time.strftime("%FT%TZ", time.gmtime()), state, calls, submitted, int(remaining()), flush=True)

    try:
        while remaining() > 0:
            calls += 1
            folder = HISTORY / f"{calls:04d}"
            folder.mkdir()
            prompt = prompt_for(scene, calls, recent, notebook, stop_on_to)
            update("model")
            action, record = ask(SCRATCH, folder, prompt, remaining())
            phase_times["model"] += record["seconds"]
            if record["usage"]:
                metered += 1
                for usage in record["usage"]:
                    tokens.update({k:v for k,v in usage.items() if isinstance(v, (int, float))})
            if action is None:
                errors += 1
                update("model_error", errors=record["errors"])
                if errors >= 5:
                    update("model_error_limit", errors=record["errors"])
                    return 1
                time.sleep(max(0, min(remaining(), 20 * 2**min(errors-1, 4))))
                continue
            errors = 0
            completed += 1
            notebook.append(f"Turn {calls}: "+action["note"])
            update("action")
            t = time.monotonic()
            msg, queue = execute(folder, action["code"], gpu)
            phase_times["lab"] += time.monotonic()-t
            observation = [msg]
            for target in queue:
                if remaining() <= 0:
                    break
                submitted += 1
                update("validating", candidate=target.name)
                t = time.monotonic()
                report = certify(target)
                phase_times["certification"] += time.monotonic()-t
                dump(target / "feedback.json", report)
                observation.append(f"Candidate {target.name}: "+json.dumps(report, ensure_ascii=False))
                to_passed = (report.get("to", {}).get("passed") is True
                             and not report.get("process_exit"))
                if to_passed or report["accepted"]:
                    done = report["accepted"] or stop_on_to
                    update("success" if report["accepted"] else "to_passed",
                           target if report["accepted"] else None, target if to_passed else None)
                    if not done:
                        continue
                    (folder / "feedback.txt").write_text("\n".join(observation))
                    return 0
            msg = "\n".join(observation)
            (folder / "feedback.txt").write_text(msg)
            recent.append(f"\nTurn {calls}: {action['strategy']}\n{action['code'][-10000:]}\n{msg[-18000:]}"
                          f"\nFull turn: /history/{folder.name}/ (feedback.txt and per-candidate files).")
            update("continue")
        update("budget_exhausted")
        return 0
    except Exception:
        if not (OUT / "first_success.json").exists():
            update("error", traceback=traceback.format_exc())
        raise
    finally:
        # Keep the agent's reusable programs and data, including experiments not submitted to the gate.
        # Codegen products are reproducible and much larger than the evidence.
        run(["tar", "--exclude=./moto_gen", "--exclude=./solvers", "--exclude=__pycache__",
             "-czf", str(OUT / "lab.tar.gz"), "."], SCRATCH / "lab", OUT / "archive.log", 75)


if __name__ == "__main__":
    if PROBE:
        preflight()
    else:
        sys.exit(experiment(stop_on_to="--stop-on-to" in sys.argv))
