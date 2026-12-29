from lab import *
import numpy as np
import pinocchio as pin
from pathlib import Path
import pickle, traceback

model=task.scene.robots['robot'].pin_model
data=model.createData()
base=previous(3,1,'ik')
q0=np.asarray(base['robot_xs']['robot'][0,:model.nq]).copy()
frames=[model.getFrameId(s) for s in ('left_sole','right_sole','left_ee','right_ee')]
pin.framesForwardKinematics(model,data,q0)
feet=[data.oMf[f].copy() for f in frames[:2]]

def reach(start,targets):
    q=start.copy()
    for _ in range(220):
        pin.computeJointJacobians(model,data,q)
        pin.updateFramePlacements(model,data)
        errors=[]
        jac=[]
        for f,goal in zip(frames[:2],feet):
            errors.append(3*pin.log6(data.oMf[f].inverse()*goal).vector.copy())
            jac.append(3*pin.getFrameJacobian(model,data,f,pin.LOCAL))
        for f,goal in zip(frames[2:],targets):
            errors.append(goal-data.oMf[f].translation)
            jac.append(pin.getFrameJacobian(model,data,f,pin.LOCAL_WORLD_ALIGNED)[:3])
        J=np.vstack(jac)
        e=np.concatenate(errors)
        reg=0.0007
        dq=np.linalg.solve(J.T@J+reg*np.eye(model.nv),J.T@e+reg*pin.difference(model,q,q0))
        q=pin.integrate(model,q,dq*min(0.7,0.10/max(0.001,np.max(np.abs(dq)))))
        q[7:]=np.clip(q[7:],model.lowerPositionLimit[7:]+1e-5,model.upperPositionLimit[7:]-1e-5)
        if np.max(np.abs(e))<0.001: break
    return q

trials=[('white_box',15,17,20,0.1275,0.135,[0.55,-0.285,1.235]),('green_box',9,11,14,0.095,0.115,[0.55,0.085,1.115]),('white_box',15,17,8,0.1275,0.135,[0.57,0.31,1.095])]
for k,(box,left,right,top,hy,hz,dest) in enumerate(trials):
    try:
        p=get_initial_mode()
        append_mode(p,left_ee=(left,1),right_ee=(right,1))
        append_mode(p,**{box:()})
        append_mode(p,left_ee=(),right_ee=(),**{box:(6,top,1)})
        seed={g:{name:np.repeat(np.asarray(v)[0:1],4,axis=0) for name,v in base[g].items()} for g in ('robot_xs','obj_xs')}
        pos=seed['obj_xs'][box][0,:3].copy()
        seed['obj_xs'][box][3,:3]=dest
        offsets=np.array([[-0.077,hy,0.015],[-0.077,-hy,0.015]])
        qpick=reach(q0,pos+offsets)
        qplace=reach(qpick,np.array(dest)+offsets)
        seed['robot_xs']['robot'][1:3,:model.nq]=qpick
        seed['robot_xs']['robot'][3,:model.nq]=qplace
        ok,kin,m,s=probe(p,kso=seed)
        print('trial',k,box,'base face',top,'KSO',ok,m.get('max_violation'),flush=True)
        if kin is not None:
            for i in [1,3]:
                pin.framesForwardKinematics(model,data,np.asarray(kin['robot_xs']['robot'])[i,:model.nq])
                print('row',i,'hands',[data.oMf[f].translation.round(3).tolist() for f in frames[2:]],'box',np.asarray(kin['obj_xs'][box])[i,:3].round(3).tolist(),flush=True)
        if ok or m.get('max_violation',100)<0.012:
            with open('/lab/uncrossed_%d.pkl'%k,'wb') as out: pickle.dump((p,kin),out)
            submit(p,kso=kin,warm='contacts',seconds=1.5,iterations=380)
    except Exception:
        traceback.print_exc()
