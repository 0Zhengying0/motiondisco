"""Check a completed trajectory against the scene's true initial state, terminal goal and physical limits."""
import argparse
import json
from pathlib import Path
import pickle

import numpy as np
import pinocchio as pin
from faro.search.goal import _target_error
from _task_loader import load_task
from to_eval import goal_check
from trajectory_check import check


def verify(task, path, grid=20):
    with path.open('rb') as file:
        record = pickle.load(file)
    results = record['results']
    plan = record['contact_mode_seq']
    mode_counts = {len(values) for values in plan.values()}
    if len(mode_counts) != 1:
        raise ValueError('Contact channels have different lengths')
    modes = mode_counts.pop()
    intervals = np.asarray(results['t_scale']).size
    if intervals != grid*modes:
        raise ValueError(f'Expected {grid*modes} intervals, found {intervals}')
    errors = {}
    for rid, state in task.resolved_state.robots.items():
        model = task.scene.robots[rid].pin_model
        actual = np.asarray(results['robot_xs'][rid])[0]
        dq = pin.difference(model, state.q, actual[:model.nq])
        errors[rid] = dict(base_position_m=float(np.linalg.norm(actual[:3]-state.q[:3])),
                           base_rotation_rad=float(np.linalg.norm(dq[3:6])),
                           joint_angle_max_rad=float(np.abs(dq[6:]).max(initial=0.)),
                           remaining_state_max=float(np.abs(actual[model.nq:]-state.x[model.nq:]).max(initial=0.)))
    for name, state in task.resolved_state.env_objects.items():
        actual = np.asarray(results['obj_xs'][name])[0]
        dq = pin.log6(pin.XYZQUATToSE3(state.q).actInv(pin.XYZQUATToSE3(actual[:7]))).vector
        errors[name] = dict(position_m=float(np.linalg.norm(actual[:3]-state.q[:3])),
                            rotation_rad=float(np.linalg.norm(dq[3:])),
                            velocity_max=float(np.abs(actual[7:]-state.x[7:]).max(initial=0.)))
    physical = check(task, plan, results, grid)
    position_error_m = {}
    for key, targets in (('robot_xs', getattr(task.terminal_goal, 'robots', None)),
                         ('obj_xs', getattr(task.terminal_goal, 'objects', None))):
        for name, target in (targets or {}).items():
            residual = np.asarray(_target_error(target, results[key][name][-1])).ravel()
            position_error_m[name] = float(np.linalg.norm(residual[:3]))
    return dict(scene=task.scene.name, path=str(path), modes=modes, intervals=intervals,
                original_start=all(value<1e-5 for body in errors.values() for value in body.values()),
                initial_errors=errors,
                discrete_goal=all(tuple(plan[k][-1])==tuple(v) for k,v in task.discrete_goal.items()),
                continuous_goal=goal_check(task,results), final_position_error_m=position_error_m,
                physical_pass=bool(physical['pass']),
                physical_failures=physical['fails'], worst_physical=physical['worst'],
                physical_locations=physical.get('where', {}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scene',choices=['banana_real','parkour_pick_place_1','parkour_pick_place_2'])
    parser.add_argument('trajectory',type=Path)
    parser.add_argument('--output',type=Path)
    args = parser.parse_args()
    ctx = load_task('motiondisco.'+args.scene,'default','grasp' if args.scene=='banana_real' else 'place_box_on_table')
    result = json.dumps(verify(ctx,args.trajectory),indent=2)+'\n'
    if args.output:
        args.output.write_text(result)
    else:
        print(result,end='')
