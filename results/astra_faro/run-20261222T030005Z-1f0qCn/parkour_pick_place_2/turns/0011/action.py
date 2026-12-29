from lab import *
from plans import braced
import copy
import numpy as np
import pinocchio as pin
from faro.cost.state_ctrl_cost import make_ocp_weights

p = braced()
kin = previous(8, 0, 'ik')
base = previous(8, 0, 'to')
m = task.scene.robots['robot'].pin_model
old_dt = 0.09 * np.asarray(base['t_scale']).ravel()
nodes = np.arange(len(old_dt)) + 0.5
def ramp(t):
    z = np.clip(t, 0., 1.)
    return z*z*(3.-2.*z)
climb = ramp((nodes-155)/30) * ramp((275-nodes)/30)
for nominal, stretch, acc_weight, wrench_weight in [(2.4,1.35,1.,1.), (1.8,1.,0.22,2.5), (1.8,1.,4.,0.35)]:
    s = copy.deepcopy(base)
    dt = np.clip(old_dt*(1.+(stretch-1.)*climb), nominal/40, nominal/10)
    speed = old_dt/dt
    node_speed = np.r_[speed[0],(speed[1:]+speed[:-1])*0.5,speed[-1]]
    s['t_scale'] = (dt/(nominal/20)).reshape(np.shape(s['t_scale']))
    s['step_ts'] = dt.reshape(np.shape(s['step_ts']))
    for x, nq, acc in [(s['robot_xs']['robot'],m.nq,s['vdot_rob']['robot']), (s['obj_xs']['white_box'],7,s['obj_Vdots']['white_box'])]:
        vel = x[:,nq:nq+acc.shape[1]]
        acc[:] = acc*speed[:,None]**2 + vel[:-1]*(np.diff(node_speed)/dt)[:,None]
        vel *= node_speed[:,None]
    weights = {k:0.1 for k in ('time_scale_cost_W','object_state_cost_W','object_ctrl_cost_W','object_state_cost_We')}
    weights.update(acc_cost_W=acc_weight,wrench=wrench_weight)
    print('nominal',nominal,'mode 11 seed duration',dt[220:240].sum(),'acceleration and wrench scales',acc_weight,wrench_weight,flush=True)
    submit(p,kso=kin,to=s,seconds=nominal,weights=weights,iterations=220)
print('Default TO weights',make_ocp_weights(task.scene.robots))
d = m.createData()
for turn,c in ((8,0),(10,0),(10,1)):
    q = previous(turn,c,'to')['robot_xs']['robot'][228,:m.nq]
    pin.framesForwardKinematics(m,d,q)
    print(turn,c,'base',q[:3].round(5),'left hip roll',d.oMf[m.getFrameId('left_hip_roll_link')].translation.round(5))