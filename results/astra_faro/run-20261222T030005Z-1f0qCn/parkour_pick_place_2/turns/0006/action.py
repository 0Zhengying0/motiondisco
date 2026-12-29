from lab import *
from plans import braced
from faro.cost.state_ctrl_cost import make_ocp_weights
import numpy as np, pinocchio as pin, inspect, to_eval
p=braced(); kin=previous(5,0,'ik'); s=previous(5,0,'best')
w=make_ocp_weights(task.scene.robots)
print('objective entries',[(str(k),type(v).__name__) for k,v in w.items()]); print(inspect.getsource(to_eval.scale_weights))
scales={k:0.1 for k in w if isinstance(k,str) and not isinstance(w[k],dict)}
submit(p,kso=kin,to=s,seconds=1.2,iterations=480,weights=scales)
m=task.scene.robots['robot'].pin_model; d=m.createData(); r=s['robot_xs']['robot']; t=np.asarray(s['t_scale']).reshape(-1); names=['left_sole','right_sole','left_ee','right_ee']; ids=[m.getFrameId(x) for x in names]
for j in range(178,248,3):
 q=np.array(r[j,:m.nq]); pin.framesForwardKinematics(m,d,q); c=pin.centerOfMass(m,d,q); print('node',j,'sec/interval',round(float(t[j])*.06,3),'com',c.round(3).tolist(),'contacts',[d.oMf[f].translation.round(3).tolist() for f in ids]);
print('plan',p); print('result fields',[(k, list(v) if isinstance(v,dict) else np.shape(v)) for k,v in s.items()])