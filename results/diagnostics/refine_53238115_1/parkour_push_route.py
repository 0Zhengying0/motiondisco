"""Seed a far-side box placement followed by a supported one-handed push."""
import json
from pathlib import Path
import pickle
from unittest.mock import patch

import numpy as np
import pinocchio as pin

import ik_eval
from env import append_mode, walk
from plan_checks import schedule_errors
from route_reuse import install_kso, interp_states
from shinka.performance import configured_seed, derive_seed, seed_python_numpy


def align_palm(model, data, q, hand, target):
    """Use only this arm's joints, preserving foot positions and the other arm."""
    side = hand.split('_')[0] + '_'
    joints = [j for j, name in enumerate(model.names) if name.startswith(side)
              and any(part in name for part in ('shoulder', 'elbow', 'wrist'))]
    cols = [model.joints[j].idx_v for j in joints]
    qcols = [model.joints[j].idx_q for j in joints]
    frame = model.getFrameId(hand)
    q = q.copy()
    for _ in range(24):
        pin.framesForwardKinematics(model, data, q)
        err = pin.log6(data.oMf[frame].actInv(target)).vector
        if np.linalg.norm(err) < 1e-3:
            break
        jac = pin.computeFrameJacobian(model, data, q, frame, pin.LOCAL)[:, cols]
        dq = jac.T @ np.linalg.solve(jac @ jac.T + 0.003 * np.eye(6), err)
        q[qcols] = np.clip(q[qcols] + np.clip(dq, -0.18, 0.18),
                            model.lowerPositionLimit[qcols], model.upperPositionLimit[qcols])
    return q


def candidate(task, old, base, approach, pushing_hand):
    # Sequential closure at pickup and continuous double support at the initial grasp.
    plan = {key: [tuple(values[0])] for key, values in old.items()}
    times = [0.]
    append_mode(plan, left_ee=tuple(old['left_ee'][1])); times.append(.8)
    for i in range(1,21):
        append_mode(plan, **{key: tuple(values[i]) for key, values in old.items()}); times.append(i)
    walk(plan, approach); times.extend(np.linspace(20,21,approach+3)[1:-1])
    append_mode(plan, white_box=tuple(old['white_box'][21])); times.append(21.)
    placed = len(times)-1
    other = 'right_ee' if pushing_hand == 'left_ee' else 'left_ee'
    append_mode(plan, **{other: ()}); times.append(21.3)
    walk(plan, 4); times.extend(np.linspace(21.5,24.8,5))
    append_mode(plan, white_box=tuple(task.discrete_goal['white_box'])); times.append(25.)
    fixed = len(times)-1
    append_mode(plan, **{pushing_hand: ()}); times.append(26.)
    walk(plan, 2); times.extend([26.25,26.5,26.8]); times.append(27.)
    assert len(times) == len(plan['white_box'])+1 and not schedule_errors(plan)
    times = np.asarray(times)
    model = task.scene.robots[task.robot_id].pin_model
    data = model.createData()
    raw_robot = base['robot_xs'][task.robot_id][:, :model.nq]
    raw_box = base['obj_xs']['white_box'][:, :7]
    robot, box = interp_states(raw_robot,times), interp_states(raw_box,times)
    goal = np.asarray(task.terminal_goal.objects['white_box'].value)
    pelvis = np.asarray(task.terminal_goal.robots[task.robot_id].value)
    pin.framesForwardKinematics(model, data, raw_robot[21]); ref = pin.XYZQUATToSE3(raw_box[21])
    hands = ('left_ee','right_ee')
    rel = {h: ref.actInv(data.oMf[model.getFrameId(h)]) for h in hands}
    for i, t in enumerate(times):
        if t < 17:
            continue
        if i <= placed:
            # Keep the payload ahead of the chest while the carrier steps into reach.
            alpha = np.clip((t-17)/2,0,1)
            desired = robot[i,:3] + [0.28, 0.06, 0.37]
            desired[2] += np.clip(t-20,0,1)*(raw_box[21,2]-desired[2])
            box[i,:3] += alpha*(desired-box[i,:3])
            if t >= 19:
                box[i,3:7] = raw_box[21,3:7]
        elif i <= fixed:
            frac = (i-placed)/(fixed-placed)
            box[i,:3] = (1-frac)*box[placed,:3] + frac*goal
            box[i,3:7] = box[placed,3:7]
            robot[i,:2] += .55*frac*(goal[:2]-raw_box[25,:2])
        else:
            box[i,:3] = goal; box[i,3:7] = box[placed,3:7]
            frac = (i-fixed)/(len(times)-1-fixed)
            robot[i,:3] = (1-frac)*robot[fixed,:3] + frac*pelvis
        for hand in hands:
            if i < len(plan[hand]) and plan[hand][i]:
                robot[i] = align_palm(model,data,robot[i],hand,pin.XYZQUATToSE3(box[i])*rel[hand])
    return plan, {'robot_xs': {task.robot_id:robot}, 'obj_xs': {'white_box':box}}


def run(repo, dest):
    from _task_loader import load_task
    from refine_contact_route import refine_to, write_report
    task = load_task()
    assert task.terminal_goal.to == task.terminal_goal.kso == 'hard'
    archive = Path(repo) / 'results/diagnostics/parkour1_goal_path_53183594'
    old = json.loads((archive/'inputs/table.json').read_text())
    with (archive/'staged/kso_25.pkl').open('rb') as f:
        base = pickle.load(f)
    for approach, hand in ((4,'left_ee'), (2,'right_ee')):
        place = dest / f'push_{approach}_{hand}'; place.mkdir()
        plan, seed = candidate(task, old, base, approach, hand)
        n = len(plan['white_box']); key = np.array([0., n]); (place/'contacts.json').write_text(json.dumps(plan))
        def initialize(kso, cms):
            install_kso(kso,(seed,(key,key)),n,ik_eval.KSO_PAD)
        seed_python_numpy(derive_seed(configured_seed(),'push',n))
        with patch.object(ik_eval.kso_warm_start,'apply',initialize):
            cost, solved, err = ik_eval._run_ik_once(plan,n,'hard',fresh=True)
        if err:
            raise RuntimeError(err)
        kso = ik_eval._pools['hard'][1][ik_eval.bucket_length(n)]
        issues = ik_eval._violations_of(n,'hard',plan) if cost is False else {}
        write_report(place,'kso', dict(feasible=cost is not False, modes=n,
                     max_violation=float(kso.get_performance_metrics()['max_violation']),
                     violations=[v.to_dict() for v in (issues or {}).get('violations',[])[:4]]))
        if cost is not False:
            with (place/'kso.pkl').open('wb') as f:
                pickle.dump(solved,f)
            refine_to(task,plan,place,kso=solved)
            if json.loads((place/'to_20.json').read_text())['converged']:
                return
