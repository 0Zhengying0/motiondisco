"""Project a KSO-based trajectory guess onto support and swing-foot poses before TO."""
import numpy as np
import pinocchio as pin


def smooth(value):
    v = np.clip(value,0.,1.)
    return v*v*(3.-2.*v)


def swing(a, b, t):
    """Step up before crossing an edge, or move past it before stepping down."""
    delta = b-a
    if delta[2]>.18:
        h,z=smooth((t-.44)/.56),smooth(t/.52)
    elif delta[2]<-.18:
        h,z=smooth(t/.56),smooth((t-.48)/.52)
    else:
        h=z=smooth(t)
    out=a+delta*[h,h,z]
    if np.linalg.norm(delta)>.08:
        out[2]+=.045*np.sin(np.pi*t)**2
    return out


def fit(model, data, q, frame, iv, iq, target):
    for _ in range(10):
        pin.framesForwardKinematics(model,data,q)
        err=pin.log6(data.oMf[frame].actInv(target)).vector
        if np.max(np.abs(err))<.001:
            break
        jac=pin.computeFrameJacobian(model,data,q,frame,pin.LOCAL)[:,iv]
        dq=jac.T@np.linalg.solve(jac@jac.T+.001*np.eye(6),err)
        q[iq]=np.clip(q[iq]+np.clip(dq,-.12,.12),model.lowerPositionLimit[iq],model.upperPositionLimit[iq])


def fit_legs(model,data,q,targets,frames,joints,feet,stance):
    indices=list(range(6))+[i for h in feet for i in joints[h][0]]
    qj=[i for h in feet for i in joints[h][1]]
    reference=q.copy()
    prior=np.diag([.25]*3+[.14]*3+[.035]*(len(indices)-6))
    for _ in range(20):
        pin.framesForwardKinematics(model,data,q)
        rows=[]; rhs=[]
        for h in feet:
            frame=frames[h]; weights=np.array([4.]*3+[1.1]*3) if stance[h] else np.array([2.5]*3+[.35]*3)
            err=pin.log6(data.oMf[frame].actInv(targets[h])).vector
            jac=pin.computeFrameJacobian(model,data,q,frame,pin.LOCAL)[:,indices]
            rows.append(weights[:,None]*jac); rhs.append(weights*err)
        jac=np.vstack([*rows,prior]); res=np.concatenate([*rhs,prior@pin.difference(model,q,reference)[indices]])
        dq=np.linalg.lstsq(jac,res,rcond=None)[0]
        if np.max(np.abs(dq))<.001:
            break
        dv=np.zeros(model.nv);dv[indices]=np.clip(dq,-.16,.16)
        q[:]=pin.integrate(model,q,dv)
        q[qj]=np.clip(q[qj],model.lowerPositionLimit[qj],model.upperPositionLimit[qj])

def project(task, plan, guess, grid, dt_traj):
    """Keep the boundary poses and pin the initial state. Only the solver guess changes."""
    scene=task.scene; rid=task.robot_id; model=scene.robots[rid].pin_model; data=model.createData()
    x,u=guess; state=x['robots'][rid]; qs=state[:,:model.nq]; n=len(qs)-1
    assert n==grid*len(plan['left_sole'])
    feet=('left_sole','right_sole'); hands=('left_ee','right_ee'); channels=feet+hands
    frames={h:model.getFrameId(h) for h in channels}; joints={}
    for h in channels:
        side=h.split('_')[0]+'_'; parts=('hip','knee','ankle') if h in feet else ('shoulder','elbow','wrist')
        ids=[j for j,name in enumerate(model.names) if name.startswith(side) and any(p in name for p in parts)]
        joints[h]=([model.joints[j].idx_v for j in ids],[model.joints[j].idx_q for j in ids])
    keys={h:[] for h in channels}
    for q in qs[::grid]:
        pin.framesForwardKinematics(model,data,q)
        for h in channels:keys[h].append(data.oMf[frames[h]].copy())
    dynamic=x['objects']; static=task.resolved_state.fixed_env_objects
    for k in range(1,n):
        mode, local=divmod(k,grid)
        if local==0:
            continue
        t=local/grid
        for name,obj in dynamic.items():
            a=obj[mode*grid,:3]; b=obj[(mode+1)*grid,:3]
            if not plan[name][mode] and abs(b[2]-a[2])>.18 and np.linalg.norm(b[:2]-a[:2])>.2:
                obj[k,:3]=swing(a,b,t)
        targets={}
        for h in channels:
            contact=plan[h][mode]; a,b=keys[h][mode:mode+2]
            target=pin.SE3.Interpolate(a,b,float(t))
            if h in feet and not contact:
                target.translation=swing(a.translation,b.translation,t)
            elif contact and contact[-1]==1:
                owner=scene.faces.by_id[contact[0]][0]
                if owner in dynamic:
                    obj=dynamic[owner]; T0=pin.XYZQUATToSE3(obj[mode*grid,:7]); T1=pin.XYZQUATToSE3(obj[(mode+1)*grid,:7]); T=pin.XYZQUATToSE3(obj[k,:7])
                    target=T*pin.SE3.Interpolate(T0.actInv(a),T1.actInv(b),float(t))
                elif owner in static:
                    target.translation=(1.-t)*a.translation+t*b.translation
            elif h in hands:
                continue
            targets[h]=target
        fit_legs(model,data,qs[k],targets,frames,joints,feet,{h:bool(plan[h][mode]) for h in feet})
        for h in hands:
            if h in targets:
                fit(model,data,qs[k],frames[h],*joints[h],targets[h])
    # Retiming is bounded by the original formulation; large steps get enough
    # time to complete while the initial and terminal velocities remain pinned.
    raw_dt=np.asarray(dt_traj,dtype=float).reshape(-1)[:n]
    deltas=np.asarray([pin.difference(model,qs[k],qs[k+1]) for k in range(n)])
    limits=np.asarray(scene.robots[rid].vel_max)
    for m in range(n//grid):
        length=max(np.linalg.norm(keys[h][m+1].translation-keys[h][m].translation) for h in feet)
        window=slice(m*grid,(m+1)*grid)
        speed_scale=np.max(np.abs(deltas[window,6:])/(raw_dt[window,None]*.9*limits))
        scale=min(1.95,max(1.+min(.45,max(0.,(length-.35)*.7)),speed_scale))
        u['t_scale'][m*grid:(m+1)*grid]=scale
    dt=raw_dt*u['t_scale']; vs=np.zeros((n+1,model.nv)); forward=deltas/dt[:,None]
    vs[1:-1]=.5*(forward[:-1]+forward[1:]); vs[0]=task.resolved_state.robots[rid].x[model.nq:model.nq+model.nv]
    state[:,model.nq:model.nq+model.nv]=vs
    for k,(q,v) in enumerate(zip(qs,vs)):
        state[k,model.nq+model.nv:model.nq+model.nv+3]=pin.centerOfMass(model,data,q)
        state[k,-6:]=pin.computeCentroidalMomentum(model,data,q,v).vector
    u['robots'][rid]['acceleration'][:]=np.diff(vs,axis=0)/dt[:,None]
    for name,obj in dynamic.items():
        fwd=np.array([pin.log6(pin.XYZQUATToSE3(obj[k,:7]).actInv(pin.XYZQUATToSE3(obj[k+1,:7]))).vector/dt[k] for k in range(n)])
        obj[1:-1,7:13]=.5*(fwd[:-1]+fwd[1:]); obj[0,7:13]=task.resolved_state.env_objects[name].x[7:13]; obj[-1,7:13]=0.
        u['objects'][name][:,:6]=np.diff(obj[:,7:13],axis=0)/dt[:,None]
    state[0]=task.resolved_state.robots[rid].x
    return x,u
