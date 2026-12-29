from lab import *
import numpy as np
import pinocchio as pin
import inspect
import to_segments, to_eval

p=get_initial_mode()
append_mode(p,left_ee=(11,1),right_ee=(9,1),green_box=())
append_mode(p,left_ee=(),right_ee=(),green_box=(6,14,1))
kin=previous(3,1,'ik')
prior=previous(3,1,'best')
# Keep the approach, carry and released intervals from the four-mode trajectory.
rows=[0,2,3]
seed={g:{name:np.asarray(v)[rows].copy() for name,v in kin[g].items()} for g in ('robot_xs','obj_xs')}
submit(p,kso=seed,warm='contacts',seconds=2.4,iterations=440,weights={'state_cost_We':0.06,'state_cost_W':0.3,'wrench':0.5})

model=task.scene.robots['robot'].pin_model
data=model.createData()
robot=np.asarray(prior['robot_xs']['robot'])
for i in [0,20,40,60,80]:
    pin.framesForwardKinematics(model,data,robot[i,:model.nq])
    print('boundary',i,'hands',[data.oMf[model.getFrameId(s+'_ee')].translation.round(3).tolist() for s in ('left','right')],'box',np.asarray(prior['obj_xs']['green_box'])[i,:3].round(3).tolist(),flush=True)
print('warm start reader',inspect.getsource(to_segments.warm_start_dicts),flush=True)
print('original timing',np.asarray(prior['step_ts']).reshape(-1)[::10],flush=True)
# Retain the end of the stationary grasp as the initial state of the carry.
# The removed interval may have changed posture, so blend its displacement into the approach.
keep_x=np.r_[np.arange(20),np.arange(40,81)]
keep_u=np.r_[np.arange(20),np.arange(40,80)]
def crop(v):
    if isinstance(v,dict): return {k:crop(a) for k,a in v.items()}
    a=np.asarray(v)
    if a.ndim and len(a)==81: return a[keep_x].copy()
    if a.ndim and len(a)==80: return a[keep_u].copy()
    return v
short=crop(prior)
q20=robot[20,:model.nq].copy()
q40=robot[40,:model.nq].copy()
delta=pin.difference(model,q20,q40)
print('removed grasp configuration displacement',round(float(np.linalg.norm(delta)),4),flush=True)
for i in range(1,20):
    t=i/20.
    a=t*t*(3-2*t)
    short['robot_xs']['robot'][i,:model.nq]=pin.integrate(model,robot[i,:model.nq],a*delta)
# Keep the solver's native state dictionary consistent with the physical arrays where shapes match.
if isinstance(short.get('x0_dict'),dict):
    bucket=short['x0_dict'].get('robots',{})
    if 'robot' in bucket and np.shape(bucket['robot'])==np.shape(short['robot_xs']['robot']):
        bucket['robot']=short['robot_xs']['robot'].copy()
submit(p,kso=seed,to=short,seconds=1.6,iterations=400,weights={'state_cost_We':0.1,'state_cost_W':0.4})
slide=previous(6,1,'ik')
print('solved sliding trial green xyz',np.asarray(slide['obj_xs']['green_box'])[:,:3].round(3).tolist(),flush=True)
print('wrench shapes',{k:np.shape(v) if not isinstance(v,dict) else {j:np.shape(z) for j,z in v.items()} for k,v in prior['rob_Ws'].items()},flush=True)
