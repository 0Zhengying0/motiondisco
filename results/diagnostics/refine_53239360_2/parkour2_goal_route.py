"""Transfer a successful table climb to a new one-handed placement with an accurate endpoint."""
from dataclasses import replace
import json
from pathlib import Path
import pickle
import time
from unittest.mock import patch

import numpy as np
import ik_eval
import to_eval
import to_segments
from _task_loader import load_task
from env import append_mode, walk
from plan_checks import schedule_errors
from route_reuse import install_kso, mode_alignment, to_guess
from trajectory_check import check


def make_plan(old):
    n = len(old['white_box'])
    assert tuple(old['white_box'][-1]) == (6,8,1) and not old['white_box'][-3]
    plan = {key:list(map(tuple,values[:n-2])) for key,values in old.items()}
    append_mode(plan,white_box=(6,8,2))
    append_mode(plan,right_ee=())
    walk(plan,2)
    append_mode(plan,white_box=(6,8,1))
    append_mode(plan,left_ee=())
    assert not schedule_errors(plan)
    return plan


def run(repo, dest):
    from refine_contact_route import write_report
    task = load_task()
    assert task.terminal_goal.to=='off' and task.terminal_goal.kso=='hard'
    archived = (Path(repo)/'results/md_astra_experiments/route_parent_20261210/parkour_pick_place_2')
    with (archived/'ik_run.pkl').open('rb') as f:
        kin = pickle.load(f)
    with (archived/'to_run.pkl').open('rb') as f:
        dyn = pickle.load(f)
    plan = make_plan(kin['contact_mode_seq']); n = len(plan['white_box'])
    (dest/'contacts.json').write_text(json.dumps(plan))
    alignment = mode_alignment(kin['contact_mode_seq'],plan)
    assert alignment and tuple(plan['white_box'][-1])==tuple(task.discrete_goal['white_box'])
    def initialize(kso,cms):
        install_kso(kso,(kin['results'],alignment),n,ik_eval.KSO_PAD)
    with patch.object(ik_eval.kso_warm_start,'apply',initialize):
        cost, solved, err = ik_eval._run_ik_once(plan,n,'hard',fresh=True)
    if err:
        raise RuntimeError(err)
    kso = ik_eval._pools['hard'][1][ik_eval.bucket_length(n)]
    write_report(dest,'kso',dict(feasible=cost is not False,modes=n,
                 max_violation=float(kso.get_performance_metrics()['max_violation'])))
    if cost is False:
        return
    with (dest/'kso.pkl').open('wb') as f:
        pickle.dump(solved,f)
    guided = replace(task, terminal_goal=replace(task.terminal_goal,to='hard'))
    trajectory = None
    for phase, context, iters in (('guided',guided,140),('native',task,200)):
        start = time.monotonic()
        problem = to_eval._build_problem(context,plan,nodes_per_mode=20,time_per_mode=1.,presolve=0)
        if phase=='guided':
            guess=to_guess(problem,(dyn['results'],alignment))
            box=guess[0]['objects']['white_box']; robot=guess[0]['robots'][task.robot_id]
            goal=np.asarray(task.terminal_goal.objects['white_box'].value)
            # Keep the original pickup; gradually center the grasp and stance while the robot walks.
            offset=goal[:2]-box[-1,:2]
            shift=np.interp(np.arange(len(box))/20,[0,n-11,n-3,n],[0.,0.,1.,1.])[:,None]*offset
            box[:,:2]+=shift; robot[:,:2]+=shift
            model=task.scene.robots[task.robot_id].pin_model
            robot[:,model.nq+model.nv:model.nq+model.nv+2]+=shift
        else:
            guess=to_segments.warm_start_dicts(trajectory)
        result=to_eval._solve_problem(problem,guess=guess,max_iters=iters)
        attempt=to_eval._finalize(problem,result); physical=check(task,plan,attempt.results,20)
        write_report(dest,phase, dict(converged=attempt.converged,full_grid=True,native_recheck=phase=='native',
                     max_violation=attempt.max_constraint_violation,goal=to_eval.goal_check(task,attempt.results),
                     physical_pass=bool(physical['pass']),status=attempt.status,failures=physical['fails'],
                     elapsed_s=round(time.monotonic()-start,1)))
        trajectory=result.best if result.status!=0 and result.best is not None else result.results
        with (dest/(phase+'_trajectory.pkl')).open('wb') as f:
            pickle.dump(dict(contact_mode_seq=plan,results=trajectory),f)
        del problem,result,attempt
