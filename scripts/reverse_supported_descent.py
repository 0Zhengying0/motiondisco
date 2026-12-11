"""Turn a load-free, braced climb into a forward-verified descent on the far edge."""
import pickle
from dataclasses import replace
from unittest.mock import patch

import numpy as np
import pinocchio as pin

import ik_eval
import to_eval
import to_segments as ts
import to_warm_start
from _task_loader import load_task
from compose_parkour_route import load
from env import append_mode
from plan_checks import schedule_errors
from route_reuse import install_kso
from to_contact_projection import project
from trajectory_check import check


def run(repo,dest):
    from refine_contact_route import write_report
    source = repo/"results/md_astra_campaign/parkour_pick_place_2/job_52363537_7_codex_astra/gen_15/results/to_run.pkl"
    parent = repo/"results/md_astra_experiments/route_reference/parkour_pick_place_1/job_53237404_6_codex_astra/gen_4/results/ik_run.pkl"
    climb,route = load(source),load(parent)
    task = load_task()
    rid,grid = task.robot_id,20
    model = task.scene.robots[rid].pin_model
    data = model.createData()
    r,s = route["contact_mode_seq"],climb["contact_mode_seq"]
    # Reversing the demonstrated ascent while rotating by 180 degrees places
    # its landing outside the opposite edge of the identical low table.
    first,last = 8,15
    local_plan = {k:list(map(tuple,reversed(v[first:last]))) for k,v in s.items()}
    plan = {k:list(map(tuple,v[:21])) for k,v in r.items()}
    for foot in ("right_sole","left_sole"):
        append_mode(plan,**{foot:()})
        append_mode(plan,**{foot:(2,1)})
    offset = len(plan["white_box"])
    for k in plan:
        plan[k].extend(local_plan[k])
    for foot in ("right_sole","left_sole"):
        append_mode(plan,**{foot:()})
        append_mode(plan,**{foot:(1,1)})
    for k in plan:
        plan[k].extend(map(tuple,r[k][27:]))
    assert not schedule_errors(plan) and len(plan["white_box"])<=50
    assert all(plan[k][-1] == tuple(t) for k,t in task.discrete_goal.items())
    rot = np.diag([-1.,-1.,1.])
    placement = pin.SE3(rot,np.array([-.7,0.,0.]))
    original = climb["results"]
    x,u = ts.warm_start_dicts(original)
    def reverse(tree,state):
        if isinstance(tree,dict):return {k:reverse(v,state) for k,v in tree.items()}
        return np.array(tree[first*grid:last*grid+int(state)][::-1],copy=True)
    x,u = reverse(x,True),reverse(u,False)
    rows = x["robots"][rid]
    for row in rows:
        row[:7] = pin.SE3ToXYZQUAT(placement*pin.XYZQUATToSE3(row[:7]))
    box = x["objects"]["white_box"]
    fixed = route["results"]["obj_xs"]["white_box"][20,:7]
    box[:,:7] = fixed
    box[:,7:] = 0.
    u["objects"]["white_box"][:,:6] = 0.
    for forces in u["robots"][rid]["wrenches"].values():
        forces[:,:3] = forces[:,:3] @ rot.T
        forces[:,3:] = forces[:,3:] @ rot.T
    vs = rows[:,model.nq:model.nq+model.nv]
    vs[0] *= -1.
    for j in range(len(rows)):
        q = rows[j,:model.nq]
        rows[j,model.nq+model.nv:model.nq+model.nv+3] = pin.centerOfMass(model,data,q)
    def update_momentum():
        for j,q in enumerate(rows[:,:model.nq]):
            rows[j,-6:] = pin.computeCentroidalMomentum(model,data,q,vs[j]).vector
    update_momentum()
    start = ts.SegmentStart(rows[0].copy(),{"white_box":box[0].copy()})
    part_task = to_eval._segment_task(task,start,replace(task.terminal_goal,to="off"))
    local = to_eval._build_problem(part_task,local_plan,nodes_per_mode=grid,time_per_mode=1.,presolve=0)
    dt = np.asarray(local.to_task.dt_traj).reshape(-1)[:len(vs)-1]*u["t_scale"]
    for j in range(1,len(rows)):
        vs[j] = pin.difference(model,rows[j-1,:model.nq],rows[j,:model.nq])/dt[j-1]
    u["robots"][rid]["acceleration"][:] = np.diff(vs,axis=0)/dt[:,None]
    update_momentum()
    sol = to_eval._solve_problem(local,guess=(x,u),max_iters=150)
    attempt = to_eval._finalize(local,sol)
    best = sol.best if sol.status!=0 and sol.best is not None else sol.results
    ph = check(part_task,local_plan,best,grid)
    write_report(dest,"descent",dict(modes=last-first,converged=attempt.converged,
                 max_violation=attempt.max_constraint_violation,physical_pass=bool(ph["pass"]),
                 failures=ph["fails"],where=ph["where"]))
    with (dest/"descent_trajectory.pkl").open("wb") as file:
        pickle.dump(dict(contact_mode_seq=local_plan,results=best),file)
    old = route["results"]
    # Interpolate the two deliberately added turning steps before and after the
    # verified descent. Every original pickup, placement and terminal phase stays.
    seed = {}
    for key,name,dim in [("robot_xs",rid,model.nq),("obj_xs","white_box",7)]:
        initial = old[key][name][:21,:dim]
        descent = best[key][name][::grid,:dim]
        ending = old[key][name][27:,:dim]
        def between(left,right,count):
            if key=="robot_xs":
                return [pin.interpolate(model,left,right,float(w)) for w in np.linspace(0,1,count+2)[1:-1]]
            return [pin.SE3ToXYZQUAT(pin.SE3.Interpolate(pin.XYZQUATToSE3(left),pin.XYZQUATToSE3(right),float(w)))
                    for w in np.linspace(0,1,count+2)[1:-1]]
        seed[key]={name:np.vstack([initial,between(initial[-1],descent[0],4),descent[:-1],
                                   between(descent[-1],ending[0],4),ending])}
    n=len(plan["white_box"])
    def initialize(kso,cms):
        bounds = np.array([0.,n])
        install_kso(kso,(seed,(bounds,bounds)),n,ik_eval.KSO_PAD)
    with patch.object(ik_eval.kso_warm_start,"apply",initialize):
        cost,kin,err=ik_eval._run_ik_once(plan,n,"hard",fresh=True)
    if err:raise RuntimeError(err)
    solver=ik_eval._pools["hard"][1][ik_eval.bucket_length(n)]
    write_report(dest,"kso",dict(modes=n,feasible=cost is not False,
                 max_violation=float(solver.get_performance_metrics()["max_violation"])))
    if cost is False:return
    with (dest / "ik_run.pkl").open("wb") as file:
        pickle.dump({"contact_mode_seq": plan, "results": kin}, file)
    full=to_eval._build_problem(task,plan,nodes_per_mode=grid,time_per_mode=1.,presolve=0)
    gx,gu=to_warm_start.build_guess(full.to_task,kin,plan,n,grid,with_velocities=False)
    project(task,plan,(gx,gu),grid,full.to_task.dt_traj)
    sx,su=ts.warm_start_dicts(best)
    def install_slice(target,source):
        for k,v in target.items():
            if isinstance(v,dict):install_slice(v,source[k])
            else:v[offset*grid:offset*grid+len(source[k])] = source[k]
    install_slice(gx,sx);install_slice(gu,su)
    sol=to_eval._solve_problem(full,guess=(gx,gu),max_iters=200)
    attempt=to_eval._finalize(full,sol)
    trajectory=sol.best if sol.status!=0 and sol.best is not None else sol.results
    ph=check(task,plan,trajectory,grid)
    with (dest/"native_trajectory.pkl").open("wb") as file:
        pickle.dump(dict(contact_mode_seq=plan,results=trajectory),file)
    write_report(dest,"native",dict(full_grid=True,converged=attempt.converged,
                 max_violation=attempt.max_constraint_violation,physical_pass=bool(ph["pass"]),
                 goal=to_eval.goal_check(task,trajectory),failures=ph["fails"]))
