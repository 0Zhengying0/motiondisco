from lab import *
import numpy as np
import pinocchio as pin
import inspect
kin = previous(1,1,'ik')
cfg = task.scene.robots['robot']
model = cfg.pin_model
data = model.createData()
frames = [f.name for f in model.frames]
print('feet and hand frames', [s for s in frames if any(x in s for x in ('sole','hand','wrist_yaw','ankle_roll','_ee'))], flush=True)
print('contacts',str(cfg.patch_ees)[:3000],flush=True)

def frame(side, foot):
    options = ['sole','ankle_roll_link','ankle_roll_joint'] if foot else ['ee','hand','wrist_yaw_link','wrist_yaw_joint']
    return next(model.getFrameId(side+'_'+s) for s in options if side+'_'+s in frames)
feet = [frame(s,True) for s in ('left','right')]
hands = [frame(s,False) for s in ('left','right')]
qs = np.asarray(kin['robot_xs']['robot'])[:,:model.nq]
def poses(q,ids):
    pin.framesForwardKinematics(model,data,q)
    return [data.oMf[i].copy() for i in ids]
homefeet = poses(qs[0],feet)

def pose(row,shifts,hold):
    q = qs[row].copy()
    targets = [x.copy() for x in homefeet]
    for t,d in zip(targets,shifts): t.translation = t.translation+d
    ids = list(feet)
    if hold:
        targets += poses(q,hands)
        ids += hands
    mid = np.mean(shifts,axis=0)
    ref = q.copy()
    if hold:
        ref[:2] = .42*q[:2] + mid[:2]
        ref[3:7] = pin.Quaternion(pin.slerp(.60,pin.Quaternion.Identity(),pin.Quaternion(q[3:7]))).coeffs() if hasattr(pin,'slerp') else q[3:7]
    else:
        ref[:2] += mid[:2]
    q = ref.copy()
    for j in range(90):
        pin.computeJointJacobians(model,data,q)
        pin.updateFramePlacements(model,data)
        blocks=[]; residual=[]
        for fid,target in zip(ids,targets):
            now=data.oMf[fid]
            blocks.append(pin.getFrameJacobian(model,data,fid,pin.LOCAL))
            residual.append(pin.log6(now.inverse()*target).vector.copy())
        J=np.vstack(blocks); e=np.concatenate(residual)
        reg=0.001
        dv=np.linalg.solve(J.T@J+reg*np.eye(model.nv), J.T@e+reg*pin.difference(model,q,ref))
        q=pin.integrate(model,q,dv*min(0.75,0.12/max(1e-8,np.max(np.abs(dv)))))
        q[7:]=np.clip(q[7:],model.lowerPositionLimit[7:]+1e-5,model.upperPositionLimit[7:]-1e-5)
        if np.max(np.abs(dv))<1e-5: break
    return q

zero=np.zeros(3)
for both in (False,True):
    p=get_initial_mode(); rows=[0]; robot=[qs[0]]
    left=np.array([.15,.095,0.]); right=np.array([.13,.11,0.]) if both else zero
    def add(row,shifts,hold,**updates):
        append_mode(p,**updates); rows.append(row); robot.append(pose(row,shifts,hold))
    add(0,[zero,zero],False,left_sole=())
    add(0,[left,zero],False,left_sole=(1,1))
    if both:
        add(0,[left,zero],False,right_sole=())
        add(0,[left,right],False,right_sole=(1,1))
    add(1,[left,right],True,left_ee=(11,1),right_ee=(9,1))
    add(2,[left,right],True,green_box=())
    add(3,[left,right],True,green_box=(6,14,1))
    add(4,[left,right],False,left_ee=(),right_ee=())
    seed={'robot_xs':{'robot':np.asarray(robot)},'obj_xs':{name:np.asarray(xs)[rows] for name,xs in kin['obj_xs'].items()}}
    submit(p,kso=seed,warm='contacts',seconds=1.3,iterations=400)
print(inspect.getsource(probe)[:7000])