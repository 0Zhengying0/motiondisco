"""Offline terminal adjustment, force and momentum projection for one recorded Banana trajectory.

Run this file in the local FARO Python environment from the motiondisco
repository root with scripts, scripts/astra_faro and examples/loco_manipulation
on PYTHONPATH. Uses the independent verification routine and archived data.
No solver status is assigned. Outputs are warm starts, not certified plans.
"""
import os
os.environ['SHINKA_LOCOMANIP_SCENE']='motiondisco.banana_real'
os.environ['SHINKA_LOCOMANIP_IC']='default'
from pathlib import Path
import pickle, json
import numpy as np
import pinocchio as pin
from faro.ocp.dynamics import ext_Wobj_body, single_rigid_body_dynamics
from verify_route_trajectory import verify
from lab import task, hard, encode
import to_segments as ts
from types import SimpleNamespace
import route_reuse
from rebalance_route_forces import face
from faro.ocp.moto_contact.force_constr_funcs import ee_patch_env_force_constr, obj_patch_env_force_constr

root=Path("results/astra_faro/run-20261222T030005Z-1f0qCn/banana_real/turns")
scene=task.scene
crate=scene.env_objects["crate"]
cfg=scene.robots['robot']
model=cfg.pin_model
data=model.createData()
patches=list(cfg.patch_ees)
forces=ext_Wobj_body(dict.fromkeys(patches),{})
inertia=single_rigid_body_dynamics()
static={n:pin.XYZQUATToSE3(a.q) for n,a in task.resolved_state.fixed_env_objects.items()}
def summary(arr):
    arr=np.array(arr)
    i,j=np.unravel_index(abs(arr).argmax(),arr.shape)
    return dict(max_abs=float(abs(arr[i,j])),node=int(i),mode=int(i//20),component=int(j))
def evaluate(p):
    r=pickle.load(p.open('rb'))
    res=r['results'];plan=r['contact_mode_seq']
    xs=res['robot_xs']['robot'];obj=res["obj_xs"]["crate"]
    cr=[];mr=[];hd=[];by_contact={k:[] for k in patches+['crate']}
    for i,dt in enumerate(np.array(res['step_ts']).reshape(-1)):
        m=i//20
        pos=xs[i+1,:model.nq]
        com=pin.centerOfMass(model,data,pos).copy()
        pin.framesForwardKinematics(model,data,pos)
        rate=np.array([0.,0.,-9.81*pin.computeTotalMass(model),0.,0.,0.])
        for k in patches:
            force=res['rob_Ws']['robot'][k][i]
            rate+=force
            rate[3:]+=np.cross(data.oMf[model.getFrameId(k)].translation-com,force[:3])
        hd.append(dt*rate)
        ox=obj[i]
        a=res['obj_Vdots']['crate'][i]
        v=ox[7:]+dt*a
        q=pin.liegroups.SE3().integrate(ox[:7],dt*v)
        rv=xs[i,model.nq:model.nq+model.nv]
        rq=xs[i,:model.nq]
        h=pin.computeCentroidalMomentum(model,data,rq,rv).vector.copy()
        mr.append(xs[i,-6:]-h)
        qnext=pin.integrate(model,rq,dt*(rv+dt*res['vdot_rob']['robot'][i]))
        pin.framesForwardKinematics(model,data,qnext)
        Ws=[];Rs=[];ps=[]
        pose=pin.XYZQUATToSE3(q);objects={**static,"crate":pose}
        for name in patches:
            patch=data.oMf[model.getFrameId(name)]
            contact=plan[name][m]
            w=res["rob_Ws"]["robot"][name][i]
            Ws.append(w if contact and scene.faces.by_id[contact[0]][0]=='crate' else np.zeros(6))
            ps.append(patch.translation.copy())
            Rs.append(patch.rotation.flatten("F"))
            if contact and contact[-1]==1:
                raw=ee_patch_env_force_constr()(ps[-1], Rs[-1], cfg.patch_ees[name], *face(task,objects,contact[0]), w,.5,1)
                by_contact[name].append(np.maximum(-np.asarray(raw).ravel(),0.))
            else: by_contact[name].append(None)
        external=forces(q,crate.mass,*Ws,*Rs,*ps)
        inertial=inertia(v,a,crate.mass,crate.inertia)
        ow=res['obj_Ws']['crate'][i]
        cr.append(np.asarray(external-inertial+ow).reshape(6))
        contact=plan['crate'][m]
        if contact and contact[-1]==1:
            ft=crate.features[:,contact[0]-1]
            fn=obj_patch_env_force_constr()
            args=(q,pose.act(ft[:3]),(pose.rotation@ft[3:12].reshape(3,3,order="F")).flatten("F"),ft[12:16], *face(task,objects,contact[1]))
            raw=fn(*args,ow,.5,1)
            by_contact['crate'].append(np.maximum(-np.asarray(raw).ravel(),0.))
        else: by_contact['crate'].append(None)
    by_contact={k:np.stack([v if v is not None else np.zeros_like(next(x for x in vs if x is not None)) for v in vs]) for k,vs in by_contact.items()}
    checks=verify(hard,p)
    acc_residual=np.diff(xs[:,model.nq:model.nq+model.nv],axis=0)-np.array(res['step_ts']).reshape(-1,1)*res['vdot_rob']['robot']
    r_residual=np.diff(xs[:,-9:-6],axis=0)-np.array(res['step_ts']).reshape(-1,1)*xs[1:,-6:-3]/pin.computeTotalMass(model)
    config_residual=np.stack([pin.difference(model,pin.integrate(model,xs[k,:model.nq],dt*xs[k+1,model.nq:model.nq+model.nv]),xs[k+1,:model.nq]) for k,dt in enumerate(np.array(res['step_ts']).reshape(-1))])
    cr,mr=np.array(cr),np.array(mr)
    n=len(plan["left_ee"])
    resids=dict(robot_dv=acc_residual,robot_config=config_residual,robot_com_step=r_residual,crate_balance=cr,robot_momentum=mr,h_dynamics=np.diff(xs[:,-6:],axis=0)-np.array(hd),**by_contact)
    out=dict(verification=checks,duration_s=float(np.sum(res['step_ts'])),
             endpoint_residual_max={k:summary(v) for k,v in resids.items()},
             by_mode_max_abs={k:np.abs(v.reshape(n,20,-1)).max(axis=(1,2)) for k,v in resids.items()})
    out["contact_and_object_checks"]=additional_checks(plan,res)
    return out

from scipy.optimize import linprog
from scipy import sparse
from rebalance_route_forces import world_wrench_at

def tau_block(q,v,a):
    pin.computeJointJacobians(model,data,q)
    pin.updateFramePlacements(model,data)
    deriv=np.column_stack([-pin.getFrameJacobian(model,data, model.getFrameId(k),
                   pin.LOCAL_WORLD_ALIGNED)[:,6:].T for k in patches])
    tau=pin.rnea(model,data,q,v,a)[6:].copy()
    limit=cfg.tau_max*(1-np.abs(v[6:])/cfg.vel_max)
    return tau,deriv,limit


def additional_checks(plan,res):
    from faro.ocp.moto_contact.kin_constr_funcs import plane_bounded_plane_res_param
    fn=plane_bounded_plane_res_param(parameterized_margin=True)
    obj=res['obj_xs']['crate']
    xs=res['robot_xs']['robot']
    dt=np.asarray(res['step_ts']).reshape(-1)
    n=len(dt)
    frames=[]
    for row,o in zip(xs,obj):
        pin.framesForwardKinematics(model,data,row[:model.nq])
        f={k:data.oMf[model.getFrameId(k)].copy() for k in patches}
        f.update(static)
        f['crate']=pin.XYZQUATToSE3(o[:7])
        frames.append(f)
    table={}
    for k in patches+['crate']:
        eqs=[];ineqs=[]
        for i in range(n):
            pair=plan[k][i//20]
            if not pair:
                eqs.append(0.);ineqs.append(0.)
                continue
            assert pair[-1]==1
            env=pair[-2]
            src=[]; dst=[]
            for f in frames[i:i+2]:
                if k=='crate':
                    ft=crate.features[:,pair[0]-1]
                    src.extend((f[k].act(ft[:3]),(f[k].rotation@ft[3:12].reshape(3,3,order="F")).flatten("F")))
                    sb=ft[12:16]
                else:
                    src.extend((f[k].translation.copy(),f[k].rotation.flatten("F")))
                    sb=cfg.patch_ees[k]
                fp,fr,db=face(task,f,env)
                dst.extend((fp,fr))
            e,b=fn(*src,sb,*dst,db,1.,.05)
            eqs.append(float(abs(np.asarray(e)).max()))
            ineqs.append(float(np.maximum(-np.asarray(b),0.).max()))
        table[k+'_kin_eq']=summary(np.array(eqs)[:,None])
        table[k+'_kin_ineq']=summary(np.array(ineqs)[:,None])
    table['object_v_step']=summary(np.diff(obj[:,7:],axis=0)-dt[:,None]*res['obj_Vdots']['crate'])
    table['object_q_step']=summary(np.stack([pin.liegroups.SE3().difference(pin.liegroups.SE3().integrate(
        obj[i,:7],dt[i]*obj[i+1,7:]),obj[i+1,:7]) for i in range(n)]))
    return table

def refine_last_pose(plan,res,end):
    """Refine the final support and grasp on the original contact schedule."""
    from scipy.optimize import least_squares
    from faro.ocp.moto_contact.kin_constr_funcs import plane_bounded_plane_res_param
    fn=plane_bounded_plane_res_param(parameterized_margin=True)
    xs=res['robot_xs']['robot']
    xs=xs[:end]
    q0=xs[-1,:model.nq].copy()
    predicted=pin.integrate(model,xs[-2,:model.nq],float(res['step_ts'][end-2])*xs[-1,model.nq:model.nq+model.nv])
    poses=[{**static,"crate":pin.XYZQUATToSE3(a[:7])} for a in res['obj_xs']['crate'][end-2:end]]
    pin.framesForwardKinematics(model,data,xs[-2,:model.nq])
    contacts=[]
    for name in patches:
        fid=model.getFrameId(name)
        src=data.oMf[fid].copy()
        target=plan[name][-1][0]
        fp,fr,db=face(task,poses[0],target)
        fpn,frn,_=face(task,poses[1],target)
        contacts.append((name,fid,src,(fp,fr,fpn,frn,db,1.,.05)))
    def eval_dq(dq):
        q=pin.integrate(model,q0,np.r_[np.zeros(3),dq])
        pin.framesForwardKinematics(model,data,q)
        terms=[.30*dq,.25*pin.difference(model,predicted,q)]
        for name,fid,src,args in contacts:
            dst=data.oMf[fid]
            e,_=fn(src.translation,src.rotation.flatten('F'),dst.translation,
                dst.rotation.flatten('F'),cfg.patch_ees[name],*args)
            terms.append(np.asarray(e).flatten()*[1.,1.,2.,1.,1.,1.])
        return np.concatenate(terms)
    radius=.021 if end==len(res['robot_xs']['robot']) else .009
    sol=least_squares(eval_dq,np.zeros(model.nv-3),bounds=(-radius,radius),max_nfev=16)
    q=pin.integrate(model,q0,np.r_[np.zeros(3),sol.x])
    print("Final pose max tangent change",max(abs(sol.x)))
    xs[-1,:model.nq]=q

def project(source, repair_accel=True):
    rec=pickle.load(source.open('rb'))
    res=rec['results'];plan=rec['contact_mode_seq']
    xs=res['robot_xs']['robot'];obj=res["obj_xs"]["crate"]
    for end in (279,280,281): refine_last_pose(plan,res,end)
    mass=pin.computeTotalMass(model)
    dts=np.asarray(res['step_ts']).reshape(-1)
    n=len(dts)
    assert len(patches)==4 and cfg.switch_contacts==('left_ee','right_ee')
    assert len(dts)==280 and set(res['obj_xs'])=={'crate'}
    # Each interval stores increments for the four robot wrenches, the crate wrench, and h[k+1].
    size=36*n
    nr=2*size+1
    I=[];J=[];V=[];B=[]
    lower=np.full(nr,-np.inf);upper=np.full(nr,np.inf)
    lower[size:]=0.
    costs=np.zeros(nr);costs[-1]=1.
    costs[size:2*size]=np.tile(np.r_[np.tile([1.,1.,1.,4.,4.,4.],4),[4.,4.,4.,1.,1.,1.],np.ones(6)],n)*1e-6
    def add(cols, A, rhs, slack=False):
        rows=np.arange(len(rhs))+len(B)
        i,j=np.nonzero(A)
        I.extend(rows[i]); J.extend(cols[j]); V.extend(A[i,j]);B.extend(rhs)
        if slack:
            I.extend(rows); J.extend([-1+nr]*len(rhs)); V.extend([-1.]*len(rhs))
    def band(cols,A,base):
        add(cols,A,-base,True);add(cols,-A,base,True)
    h=xs[:,-6:]
    v=xs[:,model.nq:model.nq+model.nv]
    q=xs[:,:model.nq]
    acc=res['vdot_rob']['robot']
    vdiff=v[1:]-v[:-1]-dts[:,None]*acc
    if repair_accel:
        acc+=(vdiff-np.clip(vdiff,-.025,.025))/dts[:,None]
    true_h=np.vstack([pin.computeCentroidalMomentum(model,data,qq,vv).vector.copy() for qq,vv in zip(q,v)])
    for i,dt in enumerate(dts):
        m=i//20
        ix=np.arange(i*36,i*36+36)
        add(ix,np.eye(36),np.zeros(36))
        # Enforce an upper bound on the absolute value of each change.
        I.extend(np.arange(len(B)-36,len(B)));J.extend(ix+size);V.extend([-1.]*36)
        add(ix,-np.eye(36),np.zeros(36))
        I.extend(np.arange(len(B)-36,len(B)));J.extend(ix+size);V.extend([-1.]*36)
        wr=np.concatenate([res['rob_Ws']['robot'][k][i] for k in patches])
        wo=res['obj_Ws']['crate'][i]
        oc=obj[i]
        oa=res['obj_Vdots']['crate'][i]
        ov=oc[7:]+dt*oa
        oq=pin.liegroups.SE3().integrate(oc[:7],dt*ov)
        pose=pin.XYZQUATToSE3(oq)
        objects={**static,"crate":pose}
        nv=v[i]+dt*acc[i]
        nq=pin.integrate(model,q[i],dt*nv)
        for qq,vv in ((nq,nv),(q[i+1],v[i+1])):
            tau,deriv,limit=tau_block(qq,vv,acc[i])
            t=tau+deriv@wr
            add(ix[:24],deriv,limit-t)
            add(ix[:24],-deriv,limit+t)
        pin.framesForwardKinematics(model,data,nq)
        react=np.zeros((6,24))
        for j,k in enumerate(patches):
            block=slice(6*j,6*j+6)
            contact=plan[k][m]
            if not contact or (k in cfg.switch_contacts and i%20==0 and m and plan[k][m-1]!=contact):
                lower[ix[block]]=upper[ix[block]]=-wr[block]
            if not contact:continue
            assert contact[-1]==1
            patch=data.oMf[model.getFrameId(k)]
            p=patch.translation
            A=np.array(ee_patch_env_force_constr().map(6)(p,patch.rotation.flatten("F"),cfg.patch_ees[k],
                          *face(task,objects,contact[0]),np.eye(6),.5,1.))
            add(ix[block],-A,A@wr[block])
            if scene.faces.by_id[contact[0]][0]=='crate':
                trans=world_wrench_at(p-pose.translation)
                react[:3,block]=-pose.rotation.T@trans[3:]
                react[3:,block]=-pose.rotation.T@trans[:3]
        gravity=np.r_[np.zeros(3),pose.rotation.T@np.array([0.,0.,-9.81*crate.mass])]
        inertial=np.asarray(inertia(ov,oa,crate.mass,crate.inertia)).ravel()
        band(ix[:30],np.column_stack([react,np.eye(6)]),gravity+react@wr+wo-inertial)
        contact=plan['crate'][m]
        if contact:
            assert contact[-1]==1
            ft=crate.features[:,contact[0]-1]
            A=np.asarray(obj_patch_env_force_constr().map(6)(oq,pose.act(ft[:3]),
                   (pose.rotation@ft[3:12].reshape(3,3,order="F")).flatten("F"),ft[12:16],
                   *face(task,objects,contact[1]),np.eye(6),.5,1.))
            add(ix[24:30],-A,A@wo)
        else:
            lower[ix[24:30]]=upper[ix[24:30]]=0.
        com=pin.centerOfMass(model,data,q[i+1]).copy()
        pin.framesForwardKinematics(model,data,q[i+1])
        W=np.column_stack([world_wrench_at(data.oMf[model.getFrameId(k)].translation-com) for k in patches])
        rate=W@wr+np.array([0.,0.,-9.81*mass,0.,0.,0.])
        base=h[i+1]-h[i]-dt*rate
        mat=np.column_stack([-dt*W,np.eye(6)])
        cols=np.r_[ix[:24],ix[30:]]
        if i:
            mat=np.column_stack([mat,-np.eye(6)])
            cols=np.r_[cols,ix[30:]-36]
        band(cols,mat,base)
        if i<n-1:
            band(ix[30:],np.eye(6),h[i+1]-true_h[i+1])
        # Respect the independent linear momentum test including tight, short switch intervals.
        residual=(true_h[i+1,:3]-true_h[i,:3])/dt-rate[:3]
        bound=.049*mass*9.81
        add(ix[:24],W[:3],bound/np.sqrt(3)+residual)
        add(ix[:24],-W[:3],bound/np.sqrt(3)-residual)
    A=sparse.coo_matrix((V,(I,J)),shape=(len(B),nr)).tocsr()
    print('LP',A.shape,A.nnz,flush=True)
    opt=linprog(costs,A_ub=A,b_ub=B,bounds=np.column_stack((lower,upper)),method='highs',options={'time_limit':30})
    print(opt.message)
    if not opt.success:raise RuntimeError(opt.message)
    steps=opt.x[:size].reshape(-1,36)
    print('uniform residual',opt.x[-1],'largest corrections',abs(steps).max(0).round(2))
    h[1:]+=steps[:,30:]
    for j,k in enumerate(patches):res['rob_Ws']['robot'][k]+=steps[:,6*j:6*j+6]
    res['obj_Ws']['crate']+=steps[:,24:30]
    for i in range(n):
        tau,deriv,_=tau_block(q[i+1],v[i+1],acc[i])
        res['torques']['robot'][i]=tau+deriv@np.concatenate([res['rob_Ws']['robot'][k][i] for k in patches])
    res['x0_dict'],res['u0_dict']=ts.warm_start_dicts(res)
    return rec


def main():
    from lab import submit
    out=Path(__file__).resolve().parent
    original=root/'0003/0000/best_run.pkl'
    final=root/'0003/0000/to_run.pkl'
    candidate=out/'warm_start.pkl'
    record=project(original)
    record["description"]="Offline LP warm start only. Not a converged TO trajectory."
    candidate.write_bytes(pickle.dumps(record))
    source=pickle.loads(original.read_bytes())['results']
    sol=record['results']
    for actual, baseline in [(sol['robot_xs']['robot'][:-3,:-6],source['robot_xs']['robot'][:-3,:-6]),
                             (sol['obj_xs']['crate'],source['obj_xs']['crate']),
                             (sol['step_ts'],source['step_ts'])]:
        np.testing.assert_array_equal(actual,baseline)
    report=json.loads((original.parent/'report.json').read_text())
    previous=pickle.loads(final.read_bytes())['results']
    data={'reference':str(original), 'model_turn':3,
          'purpose':'Experimental seed only. No native TO solve or certification after projection.',
          'reference_iteration':previous['best_iterate']['outer_iter'],
          'reference_solver_residual':report['to']['best_prim'],
          'reference_final_solver_violation':report['to']['max_violation'],
          'before':evaluate(original),'after':evaluate(candidate),'reference_last_step':evaluate(final)}
    eq_worst=[]
    for f in sorted(root.glob('*/*/to_constraints.json')):
        eq=[v for v in json.loads(f.read_text()) if v['kind']=='eq']
        if eq:
            eq_worst.append({'candidate':str(f.parent.relative_to(root)),**max(eq,key=lambda a:a['violation'])})
    data['final_largest_equality_by_candidate']=eq_worst
    data['omissions']=['No post-projection native solver call, IPM slacks or native collision relinearization.',
                       'Independent replay includes MuJoCo penetration. Kinematics and cone checks use sticking contacts for this route only.']
    data['projection']={'changed_robot_pose_samples':[278,279,280],'grid':20,
                        'unchanged':['time grid','contact plan','initial state','crate poses','robot base xyz','robot velocities'],
                        'adjusted':['terminal pose orientations and joints','accelerations','robot contact wrenches','crate support wrench','centroidal momentum']}
    np.testing.assert_array_equal(sol['robot_xs']['robot'][:,:3],source['robot_xs']['robot'][:,:3])
    np.testing.assert_array_equal(sol['robot_xs']['robot'][:,model.nq:-6],source['robot_xs']['robot'][:,model.nq:-6])
    checks=data['after']['verification']
    assert checks['physical_pass'] and checks['discrete_goal'] and checks['original_start'] and checks['continuous_goal']['met']
    for key in ('before','after'):
        print(key,{k:round(v['max_abs'],8) for k,v in data[key]['endpoint_residual_max'].items()})
    # Verify the independent runner can reconstruct this numeric seed on the same grid.
    import tempfile
    from gate import seed
    with tempfile.TemporaryDirectory() as work:
        os.environ['ASTRA_OUTBOX']=work
        submit(record['contact_mode_seq'], to=sol, seconds=1., presolve=0, iterations=300, hard_to=True)
        raw=(Path(work)/'0000.json').read_bytes()
    sample=json.loads(raw)
    guess=route_reuse.to_guess(SimpleNamespace(num_nodes=280,nodes_per_mode=20,task=task),
                               (seed(sample['to']),([0,14],[0,14])))
    def confirm(a,b):
        if isinstance(a,dict):
            assert set(a)==set(b)
            for k in a: confirm(a[k],b[k])
        else: np.testing.assert_allclose(a,b,rtol=0,atol=1.e-10)
    for a,b in zip(ts.warm_start_dicts(sol),guess):confirm(a,b)
    data['seed_round_trip_atol']=1.e-10
    (out/'request.json').write_bytes(raw)
    (out/'review.json').write_text(json.dumps(data,indent=2,default=encode,allow_nan=False)+'\n')
    print("Physical replay and warm start round trip OK")
if __name__=="__main__":
    main()

