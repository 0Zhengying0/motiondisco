"""Use a low-barrier feasibility warm start, then verify with the ordinary full-grid TO."""
import json
import os
from pathlib import Path
import pickle
import time
from unittest.mock import patch

import to_eval
import to_segments
from _task_loader import load_task
from trajectory_check import check


def run(repo, dest):
    from refine_contact_route import write_report
    archived = Path(os.environ.get('MOTIONDISCO_BANANA_PARENT',
                    Path(repo) / 'results/md_astra_campaign/banana_real/job_52346082_0_codex_astra'
                    / 'gen_18/results'))
    old = json.loads((archived/'metrics.json').read_text())['public']
    assert old['ik_feasible'] and old['kso_goal_mode'] == 'hard' and not old['to_converged']
    with (archived/'to_run.pkl').open('rb') as f:
        record = pickle.load(f)
    plan, trajectory = record['contact_mode_seq'], record['results']
    task = load_task()
    assert all(tuple(plan[k][-1]) == tuple(v) for k,v in task.discrete_goal.items())
    assert len(trajectory['t_scale']) == 20*len(plan['left_ee'])
    for phase in ('barrier','native'):
        start = time.monotonic()
        problem = to_eval._build_problem(task,plan,nodes_per_mode=20,time_per_mode=1.,presolve=0)
        guess = to_segments.warm_start_dicts(trajectory)
        if phase == 'barrier':
            if os.environ.get('MOTIONDISCO_PINCH_START') == '1':
                from pinch_warm_start import preload
                changes = preload(task,plan,trajectory,guess)
                write_report(dest,'initial_grasp',dict(source=str(archived),**changes))
            # The input already passes the replay checks. At the final grasp multiple
            # unilateral force rows are close to zero. A smaller initial barrier avoids
            # first moving this near-boundary solution far into the interior.
            sqp = problem.to_task.sqp_coll
            sqp.settings.ipm.mu0 = .01
            sqp.settings.rf.max_iters = 12
            with patch.object(to_eval,'TO_RESCUE_ITERS',25):
                result = to_eval._solve_problem(problem,guess=guess,max_iters=120)
        else:
            result = to_eval._solve_problem(problem,guess=guess,max_iters=180)
        attempt = to_eval._finalize(problem,result)
        physical = check(task,plan,attempt.results,20)
        write_report(dest,phase,dict(full_grid=True,native_recheck=phase=='native',
                     converged=attempt.converged,status=attempt.status,max_violation=attempt.max_constraint_violation,
                     best_residual=result.best_prim,outer_iters=result.outer_iters,goal=attempt.goal,
                     physical_pass=bool(physical['pass']),failures=physical['fails'],elapsed_s=round(time.monotonic()-start,1)))
        trajectory = result.best if result.status != 0 and result.best is not None else result.results
        with (dest/(phase+'_trajectory.pkl')).open('wb') as f:
            pickle.dump(dict(contact_mode_seq=plan,results=trajectory),f)
        del problem, result, attempt
