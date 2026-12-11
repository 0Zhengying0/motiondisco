"""Refine a physically valid Banana trajectory around its poses and recheck the original cost."""
import pickle

import numpy as np
from faro.configs.identifiers import robot_name
import to_eval
import to_segments as ts
from _task_loader import load_task
from certify_full_placement import certificate,save
from rebalance_route_forces import redistribute
from trajectory_check import check


def tracking_cost(weights):
    for robot in weights["robots"].values():
        for key in ("state_cost_W","state_cost_We"):
            w=robot[key]
            w[:3]=60.
            w[3:6]=4.
            # The robot state residual is [base, joints, velocities, CoM, momentum].
            joints=(len(w)-21)//2
            w[6:6+joints]=2.
    for key in ("object_state_cost_W","object_state_cost_We"):
        weights[key][:3]=40.
        weights[key][3:6]=2.


def install_references(problem,states,rid):
    params={robot_name(rid,"x0"):states["robots"][rid],"crate_x0":states["objects"]["crate"]}
    for name,rows in params.items():
        # One parameter vector per interval; the terminal cost uses the last interval's reference.
        values=rows[:-1].copy()
        values[-1]=rows[-1]
        problem.to_task.moto_wrap.update_params_traj(problem.to_task.sqp_coll,{name:values.T})


def run(repo,dest):
    from refine_contact_route import write_report
    source=repo/"results/md_astra_campaign/banana_real/job_52346082_0_codex_astra/gen_18/results/to_run.pkl"
    with source.open("rb") as file:
        archive=pickle.load(file)
    task=load_task()
    plan,old=archive["contact_mode_seq"],archive["results"]
    assert check(task,plan,old,20)["pass"]
    x,u=ts.warm_start_dicts(old)
    for group,owners in [("robots",task.resolved_state.robots),("objects",task.resolved_state.env_objects)]:
        for name,body in owners.items():
            x[group][name][0]=body.x
    changes=redistribute(task,plan,x,u,20)
    write_report(dest,"force_projection",changes)
    for phase in ("tracking","native"):
        problem=to_eval._build_problem(task,plan,nodes_per_mode=20,time_per_mode=1.,presolve=0,
                                      weight_fn=tracking_cost if phase=="tracking" else None)
        if phase=="tracking":
            install_references(problem,x,task.robot_id)
        before=certificate(problem,(x,u))
        rows=sorted(to_eval._violation_rows(problem.to_task),key=lambda r:r["violation"],reverse=True)
        write_report(dest,phase+"_input",dict(**before,worst=rows[:6]))
        solved=to_eval._solve_problem(problem,guess=(x,u),max_iters=160)
        attempt=to_eval._finalize(problem,solved)
        best=solved.best if solved.status!=0 and solved.best is not None else solved.results
        ph=check(task,plan,best,20)
        save(dest/(phase+"_trajectory.pkl"),plan,best)
        write_report(dest,phase,dict(full_grid=True,native_recheck=phase=="native",converged=attempt.converged,
                     max_violation=attempt.max_constraint_violation,best=solved.best_prim,
                     goal=to_eval.goal_check(task,best),physical_pass=bool(ph["pass"]),fails=ph["fails"]))
        x,u=ts.warm_start_dicts(best)
        del problem,solved,attempt
