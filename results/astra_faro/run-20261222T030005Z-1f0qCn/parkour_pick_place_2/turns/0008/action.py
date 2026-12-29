from lab import *
from plans import braced
import numpy as np
import inspect, to_eval

p = braced()
kin = previous(6, 0, 'ik')
s = previous(6, 0, 'best')
old_dt = 0.06 * np.asarray(s['t_scale'], dtype=float).reshape(-1).copy()
n = len(old_dt)
k = np.arange(n) + 0.5
def ramp(x):
    x = np.clip(x, 0.0, 1.0)
    return x*x*(3.0-2.0*x)
climb = ramp((k-158)/28) * ramp((272-k)/26)
nominal = 1.8
new_dt = np.clip(old_dt*(1.0 + 0.5*climb), nominal/40, nominal/10)
interval_speed = old_dt/new_dt
node_speed = np.r_[interval_speed[0], (interval_speed[1:]+interval_speed[:-1])/2, interval_speed[-1]]
s['t_scale'] = (new_dt/(nominal/20)).reshape(np.shape(s['t_scale']))
s['step_ts'] = new_dt.reshape(np.shape(s['step_ts']))
model = task.scene.robots['robot'].pin_model
r = s['robot_xs']['robot']
old_v = r[:,model.nq:model.nq+model.nv].copy()
b = s['obj_xs']['white_box']
old_bv = b[:,7:13].copy()
r[:, model.nq:] *= node_speed[:,None]
b[:,7:13] *= node_speed[:,None]
speed_derivative = np.diff(node_speed)/new_dt
for acc, vel in [(s['vdot_rob']['robot'],old_v), (s['obj_Vdots']['white_box'],old_bv)]:
    if acc.shape == vel[:-1].shape:
        acc[:] = acc*interval_speed[:,None]**2 + vel[:-1]*speed_derivative[:,None]
weights = {key:0.1 for key in ('time_scale_cost_W','object_state_cost_W','object_ctrl_cost_W','object_state_cost_We')}
submit(p, kso=kin, to=s, seconds=nominal, weights=weights, iterations=540)
for mode in (8,9,10,11,12,13,18):
    sl = slice(20*mode,20*(mode+1))
    print('mode',mode,'old/new seconds',round(old_dt[sl].sum(),3),round(new_dt[sl].sum(),3))
print('robot and object state shapes', r.shape, b.shape)
print('TO seed functions', [k for k in dir(to_eval) if any(w in k for w in ('seed','warm','guess','resampl'))])