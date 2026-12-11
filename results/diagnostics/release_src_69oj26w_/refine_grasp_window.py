"""Solve the final contact transfer in isolation, then reoptimize the complete Banana route."""
import json
import os
from pathlib import Path
import pickle
import time

import numpy as np
import to_eval
import to_segments as ts
from _task_loader import load_task
from pinch_warm_start import preload
from trajectory_check import check


def slice_tree(data,start):
    if isinstance(data,dict):
        return {key:slice_tree(value,start) for key,value in data.items()}
    return np.asarray(data)[start:].copy()


def run(repo,dest):
    from refine_contact_route import write_report
    archived=Path(os.environ.get('MOTIONDISCO_BANANA_PARENT',Path(repo)/
                  'results/md_astra_campaign/banana_real/job_52346082_0_codex_astra/gen_18/results'))
    metrics=json.loads((archived/'metrics.json').read_text())['public']
    assert metrics['ik_feasible'] and metrics['kso_goal_mode']=='hard' and not metrics['to_converged']
    with (archived/'to_run.pkl').open('rb') as f:
        record=pickle.load(f)
    task=load_task(); rid=task.robot_id; plan=record['contact_mode_seq']; traj=record['results']; grid=20
    assert all(tuple(plan[k][-1])==tuple(v) for k,v in task.discrete_goal.items())
    n=len(plan['left_ee']); assert len(traj['t_scale'])==grid*n
    touching=[i for i in range(n) if any(plan[hand][i] and tuple(plan[hand][i])==tuple(face)
              for hand,face in task.discrete_goal.items())]
    cut=max(1,min(touching)-2); offset=cut*grid
    prefix=ts.truncate_results(traj,offset)
    start=ts.start_from_results(prefix,rid,task.scene.robots[rid].nq)
    prefix=ts.with_end_state(prefix,start,rid)
    subplan=ts.slice_plan(plan,cut,n); context=to_eval._segment_task(task,start,task.terminal_goal)
    # Preload forces at the real contact centers before slicing. No net force or net
    # moment is added to the robot. The exact boundary velocity is retained.
    full_x,full_u=ts.warm_start_dicts(traj); init=preload(task,plan,traj,(full_x,full_u))
    guess=slice_tree(full_x,offset),slice_tree(full_u,offset); ts.inject_start(guess[0],start,rid)
    write_report(dest,'source',dict(source=str(archived),cut_mode=cut,window_modes=n-cut,**init))
    for phase in ('grasp_window','native'):
        begin=time.monotonic()
        problem=to_eval._build_problem(context,subplan,nodes_per_mode=grid,time_per_mode=1.,presolve=0)
        solved=to_eval._solve_problem(problem,guess=guess,max_iters=160 if phase=='grasp_window' else 220)
        attempt=to_eval._finalize(problem,solved); physical=check(context,subplan,attempt.results,grid)
        write_report(dest,phase,dict(full_horizon=phase=='native',full_grid=True,status=attempt.status,
                     converged=attempt.converged,max_violation=attempt.max_constraint_violation,
                     best_residual=solved.best_prim,outer_iters=solved.outer_iters,goal=attempt.goal,
                     physical_pass=bool(physical['pass']),failures=physical['fails'],elapsed_s=round(time.monotonic()-begin,1)))
        best=solved.best if solved.status!=0 and solved.best is not None else solved.results
        with (dest/(phase+'_trajectory.pkl')).open('wb') as f:
            pickle.dump(dict(contact_mode_seq=subplan,results=best),f)
        if phase=='grasp_window':
            complete=ts.stitch_results([prefix,best])
            assert len(complete['t_scale'])==grid*n
            guess=ts.warm_start_dicts(complete);context=task;subplan=plan
        del problem,solved,attempt
