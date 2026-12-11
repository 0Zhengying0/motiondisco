"""Refine a physically tested release under a full-horizon target, then recheck the native task."""
from dataclasses import replace
import pickle
import os
from pathlib import Path

import numpy as np
import to_eval
import to_segments as ts
from _task_loader import load_task
from trajectory_check import check


def load(path):
    with path.open("rb") as file:
        return pickle.load(file)


def save(path,plan,result):
    with path.open("wb") as file:
        pickle.dump(dict(contact_mode_seq=plan,results=result),file)


def certificate(problem, guess):
    """Evaluate Moto's initial full KKT residual without moving the primal variables."""
    import moto
    x,u = guess
    to_eval._set_warm_start(problem,x,u)
    task = problem.to_task
    solver = task.sqp_coll
    results = task.moto_wrap.get_results(solver)
    task.resolve_collisions(results["robot_xs"],results["obj_xs"])
    solver.settings.ipm.warm_start = False
    res = solver.update(0,verbose=False)
    assert res.result == moto.sqp.iter_result_exceed_max_iter
    return dict(inf_prim=float(res.inf_prim_res),finite=bool(np.isfinite(res.inf_prim_res)),
                max_constraint_violation=float(task.max_constraint_violation()))


def same_plan(left,right):
    return left.keys()==right.keys() and all(
        list(map(tuple,left[key]))==list(map(tuple,right[key])) for key in left)


def run(repo,dest):
    from refine_contact_route import write_report
    supplied=os.environ.get("MOTIONDISCO_FULL_PLACEMENT_CANDIDATE")
    if supplied:
        candidate=load(Path(supplied))
        reference=load(Path(os.environ["MOTIONDISCO_FULL_PLACEMENT_REFERENCE"]))
        if not same_plan(candidate["contact_mode_seq"],reference["contact_mode_seq"]):
            raise ValueError("A full placement and its reference must have the same schedule")
        return verify_full_placement(load_task(),candidate["contact_mode_seq"],candidate["results"],
                                     dest,reference["results"])
    source = Path(repo)/"results/diagnostics/refine_53240304_2"
    seed = Path(repo)/"results/md_astra_campaign/parkour_pick_place_2/job_52363537_7_codex_astra/gen_15/results"
    native = load(source/"native_trajectory.pkl")
    segment = load(source/"release_trajectory.pkl")
    task = load_task()
    plan = native["contact_mode_seq"]
    n, grid = len(plan["white_box"]),20
    cut = n - len(segment["contact_mode_seq"]["white_box"])
    prefix = ts.truncate_results(load(seed/"to_run.pkl")["results"],cut*grid)
    start = ts.start_from_results(prefix,task.robot_id,task.scene.robots[task.robot_id].nq)
    joined = ts.stitch_results([ts.with_end_state(prefix,start,task.robot_id),segment["results"]])
    save(dest/"stitched_trajectory.pkl",plan,joined)
    checked = check(task,plan,joined,grid)
    write_report(dest,"stitched",dict(modes=n,physical_pass=bool(checked["pass"]),fails=checked["fails"],
                 worst=checked["worst"],where=checked["where"],goal=to_eval.goal_check(task,joined)))
    verify_full_placement(task,plan,joined,dest,native["results"])


def verify_full_placement(task,plan,joined,dest,reference):
    """Solve the exact placement over the full horizon and replay the default objective."""
    from refine_contact_route import write_report
    grid, remainder = divmod(len(joined["t_scale"]),len(plan["white_box"]))
    if remainder or grid != 20:
        raise ValueError("Placement verification requires the complete native 20-node grid")
    # Use the original solver for both stages. The first stage adds the real
    # position target to every other original full-horizon constraint.
    precise = replace(task,terminal_goal=replace(task.terminal_goal,to="hard"))
    full = to_eval._build_problem(precise,plan,nodes_per_mode=grid,time_per_mode=1.,presolve=0)
    solution = to_eval._solve_problem(full,guess=ts.warm_start_dicts(joined),max_iters=185)
    attempt = to_eval._finalize(full,solution)
    best = solution.best if solution.status!=0 and solution.best is not None else solution.results
    ph = check(task,plan,best,grid)
    save(dest/"hard_full_trajectory.pkl",plan,best)
    write_report(dest,"hard_full",dict(converged=attempt.converged,max_violation=attempt.max_constraint_violation,
                 best=solution.best_prim,goal=to_eval.goal_check(task,best),physical_pass=bool(ph["pass"]),
                 fails=ph["fails"],worst=ph["worst"],where=ph["where"]))
    del full,solution,attempt
    original = to_eval._build_problem(task,plan,nodes_per_mode=grid,time_per_mode=1.,presolve=0)
    # A wrong mid-trajectory object position must be detected. The unmodified
    # original native result gives a second reference for interpreting IPM slack.
    broken = ts.warm_start_dicts(reference)
    broken[0]["objects"]["white_box"][grid*4,2] += .35
    observed = {}
    for label,guess in [("broken_control",broken),("reference",ts.warm_start_dicts(reference)),
                        ("stitched",ts.warm_start_dicts(joined)),("hard_full",ts.warm_start_dicts(best))]:
        observed[label] = certificate(original,guess)
    assert observed["broken_control"]["inf_prim"] > .05
    write_report(dest,"canonical_initial_residuals",observed)
    solution = to_eval._solve_problem(original,guess=ts.warm_start_dicts(best),max_iters=190)
    attempt = to_eval._finalize(original,solution)
    trajectory = solution.best if solution.status!=0 and solution.best is not None else solution.results
    ph = check(task,plan,trajectory,grid)
    save(dest/"native_trajectory.pkl",plan,trajectory)
    write_report(dest,"native",dict(full_grid=True,converged=attempt.converged,
                 max_violation=attempt.max_constraint_violation,goal=to_eval.goal_check(task,trajectory),
                 physical_pass=bool(ph["pass"]),fails=ph["fails"],worst=ph["worst"],where=ph["where"]))


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trajectory",type=Path,help="Complete trajectory after placement correction")
    parser.add_argument("--reference",type=Path,required=True,help="Original full trajectory on the same contact schedule")
    parser.add_argument("--output",type=Path,required=True)
    args = parser.parse_args()
    candidate,reference = load(args.trajectory), load(args.reference)
    if not same_plan(candidate["contact_mode_seq"],reference["contact_mode_seq"]):
        raise ValueError("The reference and candidate must have the same contact schedule")
    args.output.mkdir(parents=True,exist_ok=False)
    task=load_task("motiondisco.parkour_pick_place_2","default","place_box_on_table")
    verify_full_placement(task,candidate["contact_mode_seq"],candidate["results"],args.output,reference["results"])
