"""Extend a physically verified table climb with a controlled release and a centered placement."""
from dataclasses import replace
import json
from pathlib import Path
import pickle
import time
from unittest.mock import patch

import numpy as np
import ik_eval
import to_eval
import to_segments as ts
from _task_loader import load_task
from env import append_mode
from plan_checks import schedule_errors
from route_reuse import install_kso, mode_alignment, to_guess
from trajectory_check import check


def run(repo,dest):
    from refine_contact_route import write_report
    from refine_grasp_window import slice_tree
    task=load_task(); rid=task.robot_id
    src=Path(repo)/'results/md_astra_campaign/parkour_pick_place_2/job_52363537_7_codex_astra/gen_15/results'
    assert task.terminal_goal.to=='off' and task.terminal_goal.kso=='hard'
    with (src/'ik_run.pkl').open('rb') as f:kin=pickle.load(f)
    with (src/'to_run.pkl').open('rb') as f:dyn=pickle.load(f)
    old=kin['contact_mode_seq']; assert tuple(old['white_box'][-1])==(6,8,1) and old['left_ee'][-2] and old['right_ee'][-2]
    plan={k:list(map(tuple,v[:-1])) for k,v in old.items()}
    append_mode(plan,right_ee=());append_mode(plan,left_ee=())
    assert not schedule_errors(plan)
    n=len(plan['white_box']);grid=20;align=mode_alignment(old,plan)
    (dest/'contacts.json').write_text(json.dumps(plan))
    def initialize(kso,cms):install_kso(kso,(kin['results'],align),n,ik_eval.KSO_PAD)
    with patch.object(ik_eval.kso_warm_start,'apply',initialize):cost,ks,err=ik_eval._run_ik_once(plan,n,'hard',fresh=True)
    if err:raise RuntimeError(err)
    solver=ik_eval._pools['hard'][1][ik_eval.bucket_length(n)]
    write_report(dest,'kso',dict(source=str(src),modes=n,feasible=cost is not False,max_violation=float(solver.get_performance_metrics()['max_violation'])))
    if cost is False:return
    with (dest/'kso.pkl').open('wb') as f:pickle.dump(ks,f)
    cut=n-8;offset=cut*grid
    prefix=ts.truncate_results(dyn['results'],offset)
    start=ts.start_from_results(prefix,rid,task.scene.robots[rid].nq)
    prefix=ts.with_end_state(prefix,start,rid)
    # Alignment before the last two modes is the identity. Interpolate only the
    # altered release to preserve the successful climb and its incoming velocity.
    full=to_eval._build_problem(task,plan,nodes_per_mode=grid,time_per_mode=1.,presolve=0)
    x,u=to_guess(full,(dyn['results'],align)); gx,gu=slice_tree(x,offset),slice_tree(u,offset)
    ts.inject_start(gx,start,rid);box=gx['objects']['white_box'];rob=gx['robots'][rid]
    shift=np.interp(np.arange(len(box))/grid,[0,1.2,5,8],[0.,0.,1.,1.])[:,None]*(np.asarray(task.terminal_goal.objects['white_box'].value)[:2]-box[-1,:2])
    box[:,:2]+=shift;rob[:,:2]+=shift
    model=task.scene.robots[rid].pin_model;rob[:,model.nq+model.nv:model.nq+model.nv+2]+=shift
    subplan=ts.slice_plan(plan,cut,n);guided=to_eval._segment_task(task,start,replace(task.terminal_goal,to='hard'))
    segment=to_eval._build_problem(guided,subplan,nodes_per_mode=grid,time_per_mode=1.,presolve=0)
    guess=(gx,gu)
    for phase,problem,context,sequence in [('release',segment,guided,subplan),('native',full,task,plan)]:
        begin=time.monotonic();sol=to_eval._solve_problem(problem,guess=guess,max_iters=185)
        attempt=to_eval._finalize(problem,sol);physical=check(context,sequence,attempt.results,grid)
        best=sol.best if sol.status!=0 and sol.best is not None else sol.results
        with (dest/(phase+'_trajectory.pkl')).open('wb') as f:pickle.dump(dict(contact_mode_seq=sequence,results=best),f)
        write_report(dest,phase,dict(full_horizon=phase=='native',full_grid=True,converged=attempt.converged,
                     max_violation=attempt.max_constraint_violation,goal=to_eval.goal_check(task,attempt.results),
                     physical_pass=bool(physical['pass']),failures=physical['fails'],elapsed_s=round(time.monotonic()-begin,1)))
        if phase=='release':guess=ts.warm_start_dicts(ts.stitch_results([prefix,best]))
