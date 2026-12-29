from lab import *
from plans import braced
import copy
import numpy as np

p = braced()
kin = previous(11, 2, 'ik')
model = task.scene.robots['robot'].pin_model
for candidate, original, nominal, accel, wrench in [(0, 2.4, 2.4, 3.0, 0.45), (2, 1.8, 1.8, 9.0, 0.20), (2, 1.8, 2.1, 5.5, 0.30)]:
    s = copy.deepcopy(previous(11, candidate, 'to'))
    scale = np.asarray(s['t_scale']).ravel()
    old_dt = scale * (original / 20.)
    dt = scale * (nominal / 20.)
    speed = original / nominal
    if nominal != original:
        for x, nq, a in [(s['robot_xs']['robot'], model.nq, s['vdot_rob']['robot']), (s['obj_xs']['white_box'], 7, s['obj_Vdots']['white_box'])]:
            x[:, nq:nq+a.shape[1]] *= speed
            a *= speed**2
        s['step_ts'] = dt.reshape(np.shape(s['step_ts']))
    weights = {k: 0.1 for k in ('time_scale_cost_W', 'object_state_cost_W', 'object_ctrl_cost_W', 'object_state_cost_We')}
    weights.update(acc_cost_W=accel, wrench=wrench)
    print('seed', candidate, 'mode 11 duration', round(dt[220:240].sum(), 3), 'acceleration and wrench scales', accel, wrench, flush=True)
    submit(p, kso=kin, to=s, seconds=nominal, weights=weights, iterations=180)