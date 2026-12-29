"""Fixed Banana warm start, low-barrier retry, then local grasp repair and full replay."""
import json
import os
from pathlib import Path
import pickle
import resource
import shutil
import subprocess
import sys
import time
import traceback

import numpy as np
import gate
import lab
import to_eval
import to_segments as ts
from shinka.performance import capture
from violation_feedback import NameResolver, translate_to

GRID = 20
MU = .01
SCENE = "motiondisco.banana_real"


def setup(prob, report, mu):
    cfg = prob.to_task.moto_wrap.build_cfg
    ipm = prob.to_task.sqp_coll.settings.ipm
    old = float(ipm.mu0)
    if mu is not None:
        ipm.mu0 = mu
    report["solver"] = dict(mu0=float(ipm.mu0), default_mu0=old, nodes=prob.num_nodes,
                            feasibility_tol=float(cfg.feasibility_tol), presolve=int(cfg.presolve_max_iters))
    print("Solver settings", report["solver"], flush=True)


def suffix_inputs(req, cut):
    plan = {key: list(map(tuple, values)) for key, values in req["plan"].items()}
    n = len(plan["left_ee"])
    if not 0 < cut < n or any(len(modes) != n for modes in plan.values()):
        raise ValueError("Invalid suffix")
    seed = gate.seed(req["to"])
    offset = GRID * cut
    rid = lab.task.robot_id
    boundary = {k: {name: x[offset:offset+1] for name, x in seed[k].items()}
                for k in ("robot_xs", "obj_xs")}
    start = ts.start_from_results(boundary, rid, lab.task.scene.robots[rid].nq)
    task = to_eval._segment_task(lab.hard, start, lab.hard.terminal_goal)

    def tail(x):
        if isinstance(x, dict):
            return {k: tail(v) for k, v in x.items()}
        return x[offset:].copy()

    guess = tuple(tail(block) for block in ts.warm_start_dicts(seed))
    ts.inject_start(guess[0], start, rid)
    return task, ts.slice_plan(plan, cut, n), guess, seed


def stitch(seed, local, cut):
    """Match the entire junction state, including velocities and momentum."""
    offset = cut * GRID
    def merge(before, after, state):
        if isinstance(before, dict):
            return {k: merge(v, after[k], state) for k, v in before.items()}
        after = np.asarray(after, dtype=float)
        if before[offset:].shape != after.shape or not np.isfinite(after).all():
            raise ValueError("Invalid suffix dimensions or nonfinite values")
        if state and not np.allclose(before[offset], after[0], atol=1e-5, rtol=0):
            raise ValueError("Discontinuous junction")
        return np.concatenate([before[:offset], after])
    merged = {k: merge(x, local[k], k in ("robot_xs", "obj_xs")) for k, x in seed.items()}
    if np.min(merged["t_scale"]) <= 0:
        raise ValueError("Nonpositive time step")
    return merged


def tail_report(folder, prob, cut):
    rows = json.loads((folder / "to_constraints.json").read_text())
    resolver = NameResolver(prob.task.scene, prob.plan, getattr(prob.to_task, "collision_index", None),
                            resolved_state=prob.task.resolved_state)
    worst = {}
    for row in rows:
        node = int(row["node"]) + cut * GRID
        if node < 10 * GRID:
            continue
        name = row["name"]
        if not (name.endswith("_distance") or "_kin_" in name or "_ctrl_" in name):
            continue
        key = (node // GRID, name, row["kind"])
        if key not in worst or float(row["violation"]) > float(worst[key]["violation"]):
            worst[key] = row
    detail = []
    for row in sorted(worst.values(), key=lambda r: -float(r["violation"])):
        decoded = translate_to([row], resolver, GRID, tol=0., ineq_tol=0.)
        detail.append(dict(node_full=int(row["node"]) + cut * GRID, row=row,
                           constraint=decoded[0].to_dict() if decoded else None))
    gate.save(folder / "terminal_constraints.json",
              dict(note="Worst reported rows by mode and name. Inequalities include IPM slack.",
                   first_node=max(10, cut)*GRID, rows=detail))


def local_solve(folder, report, req, cut, configure):
    task, plan, guess, seed = suffix_inputs(req, cut)
    gate.save(folder / "plan.json", plan)
    prob = to_eval._build_problem(task, plan, nodes_per_mode=GRID, time_per_mode=req["seconds"], presolve=0)
    configure(prob)
    info = to_eval._solve_problem(prob, guess=guess, max_iters=220)
    gate.save(folder / "to_constraints.json", info.rows)
    report["to"] = dict(status=info.status, best_prim=info.best_prim, max_violation=info.max_violation,
                        outer_iters=info.outer_iters, rescues=info.rescues, fail_reason=info.fail_reason,
                        build_s=prob.build_time_s, solve_s=info.solve_time_s)
    for name, data in [("to", info.results), ("best", info.best)]:
        if data is not None:
            with (folder / f"{name}_run.pkl").open("wb") as stream:
                pickle.dump(dict(scene=SCENE, contact_mode_seq=plan, results=data, nodes_per_mode=GRID), stream)
    # A local iterate is only a numerical guess. The full gate is the sole certifier.
    take_best = info.status != 0 and info.best is not None
    if info.status != 0 and not take_best:
        raise ValueError("No usable suffix iterate")
    merged = stitch(seed, info.best if take_best else info.results, cut)
    report["seed_source"] = "best" if take_best else "final"
    gate.save(folder / "stitched.json", {**req, "to": merged})
    report["stage"] = "warm_start_only"


def stage(folder, cut, low):
    np.random.seed(42)
    report = dict(accepted=False, scene=SCENE, stage="suffix" if cut else "input",
                  cut=cut, start_unix=time.time(), low_barrier=low)
    built = []

    def configure(prob):
        setup(prob, report, MU if low else None)
        built.append(prob)
        gate.save(folder / "report.json", report)

    try:
        req = json.loads((folder / "request.json").read_text())
        if (lab.task.scene.name != SCENE or req["hard_to"] is not True or req["presolve"] != 0
                or len(req["plan"]["left_ee"]) != 14 or req["weights"] is not None):
            raise ValueError("Expected the archived hard-goal Banana problem")
        with capture(folder / "performance.jsonl", scene=SCENE, attempt=folder.name):
            if cut:
                local_solve(folder, report, req, cut, configure)
            else:
                gate.solve(folder, report, configure=configure)
    except Exception as exc:
        report.update(error=repr(exc), accepted=False)
        traceback.print_exc()
    report["end_unix"] = time.time()
    gate.save(folder / "report.json", report)
    if report["accepted"]:
        return
    if built and (folder / "to_constraints.json").exists():
        try:
            tail_report(folder, built[0], cut)
        except Exception:
            traceback.print_exc()
    if not cut:
        for name in ("best", "to"):
            path = folder / f"{name}_run.pkl"
            if path.exists() and not (name == "to" and "verification" in report):
                try:
                    gate.save(folder / f"{name}_diagnostics.json", gate.verify(lab.hard, path, grid=GRID))
                except Exception:
                    traceback.print_exc()


def strategy(request, attempt):
    # Early exit is allowed only after a full accepted solve.
    if attempt("01_native", request):
        return
    if attempt("02_low_mu", request, low=True):
        return
    # Keep both feet fixed first. If more freedom is needed, include the last climb.
    for cut in (12, 10):
        local = attempt(f"local_from_{cut}", request, low=True, cut=cut)
        if local and attempt(f"full_from_{cut}", local, low=True):
            return


def run(request, out):
    start = float(os.environ["ASTRA_START"])
    cpu = int(os.environ["SLURM_CPUS_PER_TASK"])
    job = os.environ["MOTIONDISCO_JOB_ID"]
    history = []
    solution = None

    def update(state, active=None):
        now = time.time()
        elapsed = now - start
        usage = [resource.getrusage(who) for who in (resource.RUSAGE_SELF, resource.RUSAGE_CHILDREN)]
        spent = dict(elapsed_s=elapsed, allocated_gpu_hours=elapsed/3600, allocated_cpu_hours=cpu*elapsed/3600,
                     runner_and_children_cpu_s=sum(x.ru_utime+x.ru_stime for x in usage),
                     model_calls=0, tokens=0, currency_cost=None)
        rec = dict(scene=SCENE, job=job, state=state, active=active, start_unix=start, updated_unix=now,
                   solution=solution, attempts=history, spent=spent, first_success=spent if solution else None,
                   accounting_scope="This FARO retry only. Excludes prior Astra search, offline repair and queue.")
        gate.save(out / "status.json", rec)
        if solution:
            gate.save(out / "first_success.json", rec)
        with (out / "timeline.jsonl").open("a") as f:
            f.write(json.dumps(gate.clean(rec), allow_nan=False) + "\n")
        print(time.strftime("%FT%TZ", time.gmtime()), state, active or solution, elapsed, flush=True)

    def attempt(name, source, low=False, cut=0):
        nonlocal solution
        folder = out / name
        folder.mkdir()
        shutil.copyfile(source, folder / "request.json")
        update("running", name)
        started = time.time()
        # Isolate native solver state while sharing compiled FARO artifacts on this node.
        with (folder / "solver.log").open("wb") as log, (folder / "solver.stderr").open("wb") as err:
            rc = subprocess.run([sys.executable, __file__, "--stage", str(folder), str(cut), str(int(low))],
                                stdout=log, stderr=err).returncode
        path = folder / "report.json"
        report = json.loads(path.read_text()) if path.exists() else {}
        accepted = bool(not cut and rc == 0 and report.get("accepted") and report.get("stage") == "accepted")
        history.append(dict(name=name, returncode=rc, seconds=time.time()-started, accepted=accepted,
                            stage=report.get("stage"), error=report.get("error"),
                            status=report.get("to", {}).get("status"), best_prim=report.get("to", {}).get("best_prim"),
                            max_violation=report.get("to", {}).get("max_violation")))
        print(history[-1], flush=True)
        if cut:
            if rc == 0 and report.get("stage") == "warm_start_only" and (folder / "stitched.json").exists():
                return folder / "stitched.json"
            return None
        if accepted:
            solution = name
            (out / "solution").symlink_to(name, target_is_directory=True)
        return accepted

    strategy(request, attempt)
    update("accepted" if solution else "exhausted")
    if not solution and any(a["returncode"] or a["error"] for a in history):
        raise RuntimeError("One or more stages failed. See status.json and stage logs.")


if __name__ == "__main__":
    if sys.argv[1] == "--stage":
        stage(Path(sys.argv[2]), int(sys.argv[3]), bool(int(sys.argv[4])))
    else:
        run(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
