"""Converge an SQP subproblem between collision updates, then refresh geometry and verify natively."""
import json
from pathlib import Path
import pickle
import time

import to_eval
import to_segments as ts
from _task_loader import load_task
from trajectory_check import check


def run(repo,dest):
    from refine_contact_route import write_report
    task=load_task(); rid=task.robot_id
    parent=Path(repo)/'results/md_astra_campaign/banana_real/job_52346082_0_codex_astra/gen_18/results'
    with (parent/'to_run.pkl').open('rb') as f:full_record=pickle.load(f)
    source=Path(repo)/'results/diagnostics/refine_53239752_0'
    with (source/'grasp_window_trajectory.pkl').open('rb') as f:win_record=pickle.load(f)
    assert json.loads((parent/'metrics.json').read_text())['public']['kso_goal_mode']=='hard'
    source_meta=json.loads((source/'source.json').read_text());cut=source_meta['cut_mode'];grid=20
    prefix=ts.truncate_results(full_record['results'],grid*cut)
    start=ts.start_from_results(prefix,rid,task.scene.robots[rid].nq)
    prefix=ts.with_end_state(prefix,start,rid)
    plan=full_record['contact_mode_seq'];window=ts.slice_plan(plan,cut,len(plan['left_ee']))
    assert {k:list(map(tuple,v)) for k,v in window.items()}=={k:list(map(tuple,v)) for k,v in win_record['contact_mode_seq'].items()}
    subtask=to_eval._segment_task(task,start,task.terminal_goal); sequence=window
    guess=ts.warm_start_dicts(win_record['results']); ts.inject_start(guess[0],start,rid)
    for phase in ('window','full'):
        begin=time.monotonic()
        problem=to_eval._build_problem(subtask,sequence,nodes_per_mode=grid,time_per_mode=1.,presolve=0)
        cfg=problem.to_task.moto_wrap.build_cfg
        assert cfg.collision_update_batch_size==1 and cfg.feasibility_tol==.05
        cfg.collision_update_batch_size=16
        # SQP gets enough iterations for its interior point and restoration work on
        # each fixed collision linearization. The solver's original residual is used.
        result=to_eval._solve_problem(problem,guess=guess,max_iters=30 if phase=='window' else 24)
        candidate=result.best if result.status!=0 and result.best is not None else result.results
        with (dest/(phase+'_batched.pkl')).open('wb') as f:pickle.dump(dict(contact_mode_seq=sequence,results=candidate),f)
        write_report(dest,phase+'_batched',dict(converged=result.status==0,residual=result.max_violation,best_residual=result.best_prim,
                     outer_iters=result.outer_iters,full_horizon=phase=='full',elapsed_s=round(time.monotonic()-begin,1)))
        if result.status!=0 and result.best_prim>.2:
            return
        cfg.collision_update_batch_size=1
        # Keep the SQP primal/dual state for a successful solve. _solve_problem
        # first refreshes geometry, then runs the ordinary single-update solver.
        initial=None if result.status==0 else ts.warm_start_dicts(candidate)
        result=to_eval._solve_problem(problem,guess=initial,max_iters=60)
        attempt=to_eval._finalize(problem,result);quality=check(subtask,sequence,attempt.results,grid)
        best=result.best if result.status!=0 and result.best is not None else result.results
        with (dest/(phase+'_verified.pkl')).open('wb') as f:pickle.dump(dict(contact_mode_seq=sequence,results=best),f)
        write_report(dest,phase+'_verified',dict(full_horizon=phase=='full',converged=attempt.converged,max_violation=attempt.max_constraint_violation,
                     best_residual=result.best_prim,goal=attempt.goal,physical_pass=bool(quality['pass']),failures=quality['fails']))
        if phase=='window':
            if not attempt.converged:return
            guess=ts.warm_start_dicts(ts.stitch_results([prefix,best])); subtask=task;sequence=plan
