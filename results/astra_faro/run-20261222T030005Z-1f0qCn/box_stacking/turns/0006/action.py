from lab import *
import numpy as np
import pinocchio as pin
import inspect
from faro.cost.state_ctrl_cost import make_ocp_weights
import to_eval

kin=previous(3,1,'ik')
prior=previous(3,1,'best')
p=get_initial_mode()
append_mode(p,left_ee=(11,1),right_ee=(9,1))
append_mode(p,green_box=())
append_mode(p,green_box=(6,14,1),left_ee=(),right_ee=())
w=make_ocp_weights(task.scene.robots)
print('weight scaling',inspect.getsource(to_eval.scale_weights),flush=True)
print('weights',str(w)[:5000],flush=True)
scales={key:0.025 for key in w}
try:
    import copy
    to_eval.scale_weights(copy.deepcopy(w),scales)
except Exception as exc:
    print('weight scale selection',exc,flush=True)
    scales={key:0.025 for key,val in w.items() if isinstance(val,(float,int,np.ndarray,np.number))}
submit(p,kso=kin,to=prior,seconds=1.6,iterations=550,weights=scales)
print('prior fields',list(prior),flush=True)
for name,xs in prior['obj_xs'].items():
    arr=np.asarray(xs)
    print('prior',name,'boundary xyz',arr[::20,:3].round(3).tolist(),'final velocity',arr[-1,7:].round(3).tolist(),flush=True)

p=get_initial_mode()
append_mode(p,left_ee=(11,1),right_ee=(9,1))
append_mode(p,green_box=(6,2,2))
append_mode(p,green_box=())
append_mode(p,green_box=(6,14,1),left_ee=(),right_ee=())
rows=[0,1,1,2,3]
seed={g:{name:np.asarray(xs)[rows].copy() for name,xs in kin[g].items()} for g in ('robot_xs','obj_xs')}
model=task.scene.robots['robot'].pin_model
data=model.createData()
q=seed['robot_xs']['robot'][3,:model.nq].copy()
frames=[model.getFrameId(s) for s in ('left_sole','right_sole','left_ee','right_ee')]
pin.framesForwardKinematics(model,data,q)
goals=[data.oMf[f].copy() for f in frames]
box=seed['obj_xs']['green_box'][3]
shift=np.array([0.46-box[0],0.33-box[1],0.0])
for target in goals[2:]: target.translation=target.translation+shift
box[:3]+=shift
ref=q.copy()
ref[:2]+=0.3*shift[:2]
for _ in range(90):
    pin.computeJointJacobians(model,data,q)
    pin.updateFramePlacements(model,data)
    J=np.vstack([pin.getFrameJacobian(model,data,f,pin.LOCAL) for f in frames])
    e=np.concatenate([pin.log6(data.oMf[f].inverse()*g).vector.copy() for f,g in zip(frames,goals)])
    if np.max(np.abs(e))<0.0005: break
    dv=np.linalg.solve(J.T@J+0.001*np.eye(model.nv),J.T@e+0.001*pin.difference(model,q,ref))
    q=pin.integrate(model,q,dv*min(0.75,0.12/max(1e-8,np.max(np.abs(dv)))))
    q[7:]=np.clip(q[7:],model.lowerPositionLimit[7:]+1e-6,model.upperPositionLimit[7:]-1e-6)
seed['robot_xs']['robot'][3,:model.nq]=q
print('slide seed',box[:3], 'max frame error',np.max(np.abs(e)),flush=True)
submit(p,kso=seed,warm='contacts',seconds=1.35,iterations=380,weights=scales)