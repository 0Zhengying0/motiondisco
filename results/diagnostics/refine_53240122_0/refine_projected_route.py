"""Evaluate a newly generated hard-KSO candidate using a contact-consistent full-grid TO guess."""
import json
from pathlib import Path
import pickle
import time

import numpy as np
import pinocchio as pin
import to_eval
import to_warm_start
from _task_loader import load_task
from to_contact_projection import project
from trajectory_check import check


def support_metrics(task,plan,states,grid):
    model=task.scene.robots[task.robot_id].pin_model; data=model.createData(); drift=[]
    for h in ('left_sole','right_sole'):
        frame=model.getFrameId(h); poses=[]
        for row in states:
            pin.framesForwardKinematics(model,data,row[:model.nq]); poses.append(data.oMf[frame].translation.copy())
        poses=np.asarray(poses)
        for m,contact in enumerate(plan[h]):
            if contact and contact[-1]==1:
                group=poses[m*grid:(m+1)*grid+1];drift.extend(np.linalg.norm(group-group[0],axis=1))
    return dict(max_support_drift_m=float(np.max(drift)),rms_support_drift_m=float(np.sqrt(np.mean(np.square(drift)))))


def run(repo,dest):
    from refine_contact_route import write_report
    task=load_task(); rid=task.robot_id
    runs={'motiondisco.banana_real':('route_search','banana_real','53236947_0',3),
          'motiondisco.parkour_pick_place_1':('route_reference','parkour_pick_place_1','53237404_6',4)}
    sub,scene,job,gen=runs[task.scene.name];src=Path(repo)/'results/md_astra_experiments'/sub/scene/f'job_{job}_codex_astra'/f'gen_{gen}'/'results'
    metrics=json.loads((src/'metrics.json').read_text())['public']; assert metrics['ik_feasible'] and metrics['kso_goal_mode']=='hard'
    with (src/'ik_run.pkl').open('rb') as f:record=pickle.load(f)
    plan=record['contact_mode_seq'];grid=20; n=len(plan['left_ee'])
    assert all(tuple(plan[k][-1])==tuple(v) for k,v in task.discrete_goal.items())
    start=time.monotonic()
    problem=to_eval._build_problem(task,plan,nodes_per_mode=grid,time_per_mode=1.,presolve=0)
    guess=to_warm_start.build_guess(problem.to_task,record['results'],plan,n,grid,with_velocities=False)
    before=support_metrics(task,plan,guess[0]['robots'][rid],grid)
    project(task,plan,guess,grid,problem.to_task.dt_traj)
    after=support_metrics(task,plan,guess[0]['robots'][rid],grid)
    for g,owners in [('robots',task.resolved_state.robots),('objects',task.resolved_state.env_objects)]:
        for name,state in owners.items():np.testing.assert_allclose(guess[0][g][name][0],state.x,atol=1e-8,rtol=0.)
    write_report(dest,'source',dict(source=str(src),before=before,after=after,original_initial_state=True))
    sol=to_eval._solve_problem(problem,guess=guess,max_iters=260);attempt=to_eval._finalize(problem,sol)
    report=check(task,plan,attempt.results,grid)
    trajectory=sol.best if sol.status!=0 and sol.best is not None else sol.results
    with (dest/'trajectory.pkl').open('wb') as f:pickle.dump(dict(contact_mode_seq=plan,results=trajectory),f)
    write_report(dest,'native',dict(full_grid=True,converged=attempt.converged,status=attempt.status,
                 max_violation=attempt.max_constraint_violation,best_residual=sol.best_prim,outer_iters=sol.outer_iters,
                 goal=attempt.goal,physical_pass=bool(report['pass']),failures=report['fails'],elapsed_s=round(time.monotonic()-start,1)))
