"""Join a physically validated braced climb to a Parkour 1 far-side descent at tabletop double support."""
import json
import os
from pathlib import Path
import pickle
import time
from unittest.mock import patch

import numpy as np
import pinocchio as pin
import ik_eval
import to_eval
import to_segments as ts
import to_warm_start
from _task_loader import load_task
from plan_checks import schedule_errors
from route_reuse import install_kso
from to_contact_projection import project
from trajectory_check import check


def load(path):
    with path.open('rb') as f:
        return pickle.load(f)


def combine(repo,task):
    prefix=Path(repo)/'results/md_astra_campaign/parkour_pick_place_2/job_52363537_7_codex_astra/gen_15/results'
    suffix=Path(repo)/'results/md_astra_experiments/route_reference/parkour_pick_place_1/job_53237404_6_codex_astra/gen_4/results'
    orig=load(prefix/'to_run.pkl'); new=load(suffix/'ik_run.pkl'); rid=task.robot_id
    unloaded = os.environ.get("MOTIONDISCO_UNLOADED_CROSSING") == "1"
    a, b = (17, 20) if unloaded else (23, 15)
    p, s = orig['contact_mode_seq'],new['contact_mode_seq']
    assert all(tuple(p[k][a])==tuple(s[k][b]) for k in s)
    plan={k:list(map(tuple,p[k][:a]))+list(map(tuple,s[k][b:])) for k in s}
    assert not schedule_errors(plan) and len(plan['white_box'])<=50
    assert all(tuple(plan[k][-1])==tuple(v) for k,v in task.discrete_goal.items())
    assert tuple(plan['left_ee'][10])==(2,1) and tuple(plan['right_ee'][10])==(2,1)
    def seeds(source,stride):
        data={};nq=task.scene.robots[rid].nq
        for key,name,dim,state in [('robot_xs',rid,nq,task.resolved_state.robots[rid]),('obj_xs','white_box',7,task.resolved_state.env_objects['white_box'])]:
            previous=np.array(source[key][name][::stride,:dim],copy=True); target=new['results'][key][name][b:,:dim]
            # The low table center moves 0.7 m in x between these two scenes.
            previous[:,:1]-=.7
            if key=='obj_xs':previous[:8,:3]+=np.linspace(1.,0.,8)[:,None]*(state.q[:3]-previous[0,:3])
            if unloaded and key == "obj_xs":
                # Place the box from the near floor at a spot reachable from the far floor.
                # It stays there for the entire crossing and descent.
                placed = next(i for i, contact in enumerate(p["white_box"]) if tuple(contact) == (6,2,1))
                progress = np.clip((np.arange(len(previous))-2) / max(1,placed-2), 0., 1.)
                previous[:,:2] += progress[:,None] * (target[0,:2] - previous[a,:2])
            previous[0]=state.q
            offset=target[0,:2]-previous[a,:2];previous[a-4:a,:2]+=np.linspace(0,1,5)[:-1,None]*offset
            data[key]={name:np.vstack((previous[:a],target))}
        return data
    return plan,orig,seeds(orig['results'],20),seeds(load(prefix/'ik_run.pkl')['results'],1),a


def mix_controls(target,source,weight):
    for key,value in target.items():
        if isinstance(value,dict):
            mix_controls(value,source[key],weight)
        else:
            part=value[:len(weight)];w=weight.reshape((-1,)+(1,)*(part.ndim-1));part[:]=(1-w)*part+w*np.asarray(source[key])[:len(weight)]


def run(repo,dest):
    from refine_contact_route import write_report
    task=load_task(); rid=task.robot_id; grid=20
    assert task.terminal_goal.to==task.terminal_goal.kso=='hard'
    plan,original,physical_seed,kin_seed,cut=combine(repo,task); n=len(plan['white_box'])
    (dest/'contacts.json').write_text(json.dumps(plan)); keys=np.array([0.,n])
    for label,seed in [('dynamic',physical_seed),('kinematic',kin_seed)]:
        def initialize(kso,cms):install_kso(kso,(seed,(keys,keys)),n,ik_eval.KSO_PAD)
        with patch.object(ik_eval.kso_warm_start,'apply',initialize):cost,ks,err=ik_eval._run_ik_once(plan,n,'hard',fresh=True)
        if err:raise RuntimeError(err)
        solver=ik_eval._pools['hard'][1][ik_eval.bucket_length(n)]
        write_report(dest,'kso_'+label,dict(modes=n,feasible=cost is not False,max_violation=float(solver.get_performance_metrics()['max_violation'])))
        if cost is not False:break
    if cost is False:return
    with (dest/'kso.pkl').open('wb') as f:pickle.dump(ks,f)
    begin=time.monotonic();problem=to_eval._build_problem(task,plan,nodes_per_mode=grid,time_per_mode=1.,presolve=0)
    x,u=to_warm_start.build_guess(problem.to_task,ks,plan,n,grid,with_velocities=False)
    project(task,plan,(x,u),grid,problem.to_task.dt_traj)
    xs,us=ts.warm_start_dicts(original['results']);k=cut*grid
    weight=np.clip((k-np.arange(k+1))/(3*grid),0.,1.);model=task.scene.robots[rid].pin_model
    for group,name,dim in [('robots',rid,model.nq),('objects','white_box',7)]:
        old=np.array(xs[group][name][:k+1],copy=True);new=x[group][name];old[:,0]-=.7
        if group=='robots':old[:,model.nq+model.nv]-=.7
        else:old[:8*grid,:3]+=np.linspace(1,0,8*grid)[:,None]*(task.resolved_state.env_objects[name].q[:3]-old[0,:3])
        if cut == 17 and group == 'objects':
            delta = ks["obj_xs"]["white_box"][cut,:2] - old[-1,:2]
            placed = next(i for i, contact in enumerate(plan["white_box"]) if tuple(contact) == (6,2,1))
            amount = np.clip((np.arange(k+1)/grid-2)/max(1,placed-2),0.,1.)
            old[:,:2] += amount[:,None]*delta
        for i,w in enumerate(weight):
            if w<=0:continue
            if group=='robots':new[i,:dim]=pin.interpolate(model,new[i,:dim],old[i,:dim],float(w))
            else:new[i,:dim]=pin.SE3ToXYZQUAT(pin.SE3.Interpolate(pin.XYZQUATToSE3(new[i,:dim]),pin.XYZQUATToSE3(old[i,:dim]),float(w)))
            new[i,dim:]=(1-w)*new[i,dim:]+w*old[i,dim:]
    mix_controls(u,us,weight[:-1]);x['robots'][rid][0]=task.resolved_state.robots[rid].x;x['objects']['white_box'][0]=task.resolved_state.env_objects['white_box'].x
    sol=to_eval._solve_problem(problem,guess=(x,u),max_iters=240);attempt=to_eval._finalize(problem,sol)
    best=sol.best if sol.status!=0 and sol.best is not None else sol.results
    ph=check(task,plan,best,grid)
    with (dest/'trajectory.pkl').open('wb') as f:pickle.dump(dict(contact_mode_seq=plan,results=best),f)
    write_report(dest,'native',dict(full_grid=True,converged=attempt.converged,
                 max_violation=attempt.max_constraint_violation,best_residual=sol.best_prim,
                 goal=to_eval.goal_check(task,best),physical_pass=bool(ph['pass']),failures=ph['fails'],
                 elapsed_s=round(time.monotonic()-begin,1)))
