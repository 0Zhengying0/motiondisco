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
weights = {k: 0.1 for k in ('time_scale_cost_W', 'object_state_cost_W', 'object_ctrl_cost_W', 'object_state_cost_We')}
old = base['robot_xs']['robot']
n = np.arange(len(old))
def ramp(start, end):
    z = np.clip((n-start)/(end-start), 0., 1.)
    return z**3*(10.-15.*z+6.*z*z)

# Move each contact to its new location while that limb is free. The first lift also sets the box farther back on the short table.
box_profile = ramp(40,60) - ramp(310,375)
profiles = {'right_sole': ramp(100,120)-ramp(320,340), 'left_sole': ramp(120,140)-ramp(340,360)}
body = .5*(profiles['left_sole']+profiles['right_sole'])
for h in ('left_ee','right_ee'):
    profiles[h] = box_profile
ids = {h:m.getFrameId(h) for h in profiles}
time = np.r_[0., np.cumsum(0.09*np.asarray(base['t_scale']).ravel())]
for setback in (.018, .034):
    shift = np.array([-setback,0.,0.])
    s = copy.deepcopy(base)
    x = s['robot_xs']['robot']
    offsets = np.zeros((len(x), m.nv))
    for i in range(41,375):
        q0 = old[i,:m.nq].copy()
        nominal = q0.copy(); nominal[:3] += body[i]*shift
        q = nominal.copy()
        if any(abs(v[i]-body[i]) > 1e-8 for v in profiles.values()):
            pin.framesForwardKinematics(m,d,q0)
            targets = {h:d.oMf[f].copy() for h,f in ids.items()}
            for h in targets:
                targets[h].translation = targets[h].translation + profiles[h][i]*shift
            for _ in range(8):
                pin.framesForwardKinematics(m,d,q)
                rows=[]; rhs=[]
                for h,f in ids.items():
                    rows.append(pin.computeFrameJacobian(m,d,q,f,pin.LOCAL)); rhs.append(pin.log6(d.oMf[f].actInv(targets[h])).vector.copy())
                reg=np.full(m.nv,.015); reg[:6]=.15
                rows.append(np.diag(reg)); rhs.append(reg*pin.difference(m,q,nominal))
                dv=np.linalg.lstsq(np.vstack(rows),np.concatenate(rhs),rcond=1e-7)[0]
                q=pin.integrate(m,q,np.clip(dv,-.04,.04))
                q[7:]=np.clip(q[7:],m.lowerPositionLimit[7:],m.upperPositionLimit[7:])
                if np.max(abs(dv)) < 1e-6: break
        x[i,:m.nq]=q
        offsets[i]=pin.difference(m,q0,q)
    dv=np.gradient(offsets,time,axis=0)
    x[:,m.nq:m.nq+m.nv] += dv
    s['vdot_rob']['robot'] += np.diff(dv,axis=0)/np.diff(time)[:,None]
    b = s['obj_xs']['white_box']; b[:,:3] += box_profile[:,None]*shift
    bv=np.gradient(box_profile,time)[:,None]*shift
    for i in range(len(b)):
        bv[i]=pin.XYZQUATToSE3(b[i,:7]).rotation.T@bv[i]
    b[:,7:10] += bv
    s['obj_Vdots']['white_box'][:,:3] += np.diff(bv,axis=0)/np.diff(time)[:,None]
    print('setback',setback,'seed pelvis at 228',x[228,:3], 'box on short table',b[228,:3],flush=True)
    submit(p,kso=kin,to=s,seconds=1.8,weights=weights,iterations=240)
for turn,candidate in ((8,0),(9,0),(9,1)):
    q=previous(turn,candidate,'to')['robot_xs']['robot'][228,:m.nq]; pin.framesForwardKinematics(m,d,q)
    print('prior solved positions',turn,candidate,'base',q[:3], {h:d.oMf[f].translation.round(4).tolist() for h,f in ids.items()})