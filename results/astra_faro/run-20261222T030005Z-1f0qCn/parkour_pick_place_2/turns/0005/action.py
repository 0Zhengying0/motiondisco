from lab import *
from plans import braced
import numpy as np
from scipy.spatial.transform import Rotation, Slerp
from pathlib import Path
import inspect
p=braced()
kin=previous(3,0,'ik')
s=previous(3,0,'best')
r=s['robot_xs']['robot']; b=s['obj_xs']['white_box']
a,z=300,382
oldr=r.copy(); oldb=b.copy()
def smooth(x):
 x=np.clip(x,0.,1.); return x*x*(3.-2.*x)
u=np.arange(z-a+1)/(z-a)
v=smooth(u)
# Interpolate physical rotations on SO(3), choosing a continuous quaternion representation.
def rotations(q0,q1,f):
 qs=Slerp([0.,1.],Rotation.from_quat([q0,q1]))(f).as_quat()
 if np.dot(qs[0],q0)<0: qs=-qs
 return qs
# Clear the tabletop edge before moving the center over it, then lower to the supported pose.
via=np.array([[*b[a,:3]],[0.06,0.07,1.35],[0.29,0.12,1.42],[0.47,0.09,1.43],[0.65,0.025,1.39],[*b[z,:3]]]); knots=np.array([0.,.20,.46,.70,.85,1.])
from scipy.interpolate import PchipInterpolator
b[a:z+1,:3]=PchipInterpolator(knots,via,axis=0)(v)
b[a:z+1,3:7]=rotations(b[a,3:7],b[z,3:7],v)
# Match the post-touchdown quaternion sign to the new carry.
if np.dot(b[z,3:7],oldb[z,3:7])<0: b[z+1:,3:7]*=-1
# The legs retain the stepping solution. Blend upper-body joints through a stable forward hold.
upper=slice(19,36)
mid=(oldr[a,upper]+oldr[z,upper])*.5
r[a:z+1,upper]=PchipInterpolator([0.,.34,.68,1.],np.stack([oldr[a,upper],mid,mid,oldr[z,upper]]),axis=0)(v)
# Remove spikes in the carried upper-body velocities and angular momentum seed. FARO refines all states and controls.
dt=1.2/20*np.maximum(0.01,np.asarray(s['t_scale'])[a:z].reshape(-1)); ts=np.r_[0,np.cumsum(dt)]
r[a:z+1,54:71]=np.gradient(r[a:z+1,upper],ts,axis=0)
b[a:z+1,7:10]=np.gradient(b[a:z+1,:3],ts,axis=0)
rot=Rotation.from_quat(b[a:z+1,3:7]); w=(rot[:-1].inv()*rot[1:]).as_rotvec()/dt[:,None]; b[a:z+1,10:13]=np.vstack([w,w[-1]])
s['vdot_rob']['robot'][a:z,18:35]=np.diff(r[a:z+1,54:71],axis=0)/dt[:,None]
submit(p,kso=kin,to=s,seconds=1.2,iterations=600)
print('carry clearance seed',np.round(np.c_[r[a:z:10,:3],b[a:z:10,:3]],2)); print('dt range',dt.min(),dt.max()); print('robot config',str(task.scene.robots['robot'])[:3500]); import to_contact_projection; print(inspect.getsource(to_contact_projection)[:4500])