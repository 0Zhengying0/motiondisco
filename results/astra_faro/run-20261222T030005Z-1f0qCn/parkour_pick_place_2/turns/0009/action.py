from lab import *
from plans import braced
import copy
import numpy as np
import pinocchio as pin

p = braced()
kin = previous(8, 0, 'ik')
base = previous(8, 0, 'to')
m = task.scene.robots['robot'].pin_model
d = m.createData()
frames = [m.getFrameId(name) for name in ('right_sole', 'left_ee', 'right_ee', 'left_sole')]
weights = {key:0.1 for key in ('time_scale_cost_W','object_state_cost_W','object_ctrl_cost_W','object_state_cost_We')}
for clearance in (0.012, 0.025):
    s = copy.deepcopy(base)
    x = s['robot_xs']['robot']
    old = base['robot_xs']['robot']
    dt = np.asarray(s['t_scale']).ravel() * 0.09
    offsets = np.zeros((len(x), m.nv))
    for i in range(218, 241):
        width = 11 if i <= 228 else 13
        blend = np.cos(0.5*np.pi*(i-228)/width)**2
        q0 = old[i,:m.nq].copy()
        q = q0.copy()
        pin.framesForwardKinematics(m,d,q)
        targets = [d.oMf[f].copy() for f in frames]
        shift = clearance*blend*np.array([-1.,0.,1.])
        if i == 228:
            print('pelvis',q0[:3], 'right foot',targets[0].translation,'left foot',targets[3].translation)
        for it in range(12):
            pin.framesForwardKinematics(m,d,q)
            rows = []; rhs = []
            for f, target in zip(frames,targets):
                err = pin.log6(d.oMf[f].actInv(target)).vector
                jac = pin.computeFrameJacobian(m,d,q,f,pin.LOCAL)
                rows.append(jac); rhs.append(err)
            # Keep the trunk orientation while moving the pelvis away from the table corner.
            root = np.eye(6,m.nv)
            desired = q0.copy(); desired[:3] += shift
            rows.append(root); rhs.append(pin.difference(m,q,desired)[:6])
            rows.append(0.018*np.eye(m.nv)); rhs.append(0.018*pin.difference(m,q,q0))
            dv = np.linalg.lstsq(np.vstack(rows),np.concatenate(rhs),rcond=1e-7)[0]
            q = pin.integrate(m,q,np.clip(dv,-0.05,0.05))
            q[7:] = np.clip(q[7:],m.lowerPositionLimit[7:],m.upperPositionLimit[7:])
            if max(abs(dv)) < 1e-6: break
        x[i,:m.nq] = q
        offsets[i] = pin.difference(m,q0,q)
    t = np.r_[0.,np.cumsum(dt)]
    vchange = np.gradient(offsets,t,axis=0)
    x[:,m.nq:m.nq+m.nv] += vchange
    acc = s['vdot_rob']['robot']
    if acc.shape == (len(dt),m.nv): acc += np.diff(vchange,axis=0)/dt[:,None]
    print('node 228 pelvis displacement',x[228,:3]-old[228,:3], 'max joint change',abs(offsets[:,6:]).max())
    submit(p,kso=kin,to=s,seconds=1.8,weights=weights,iterations=260)