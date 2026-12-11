"""Repair actual full native contact and dynamics residuals before a standard TO recheck."""
import pickle
import os
from pathlib import Path
import numpy as np
from scipy.optimize import lsq_linear
import to_eval
import to_segments as ts
from _task_loader import load_task
from certify_full_placement import save
from trajectory_check import check


def force_variables(problem,controls):
    task=problem.to_task
    sym=task.formulation.sym
    fields=[]
    for rid,robot in controls["robots"].items():
        fields.extend((sym["rob_Ws"][rid][name],values) for name,values in robot["wrenches"].items())
    fields.extend((sym["obj_Ws"][name],values[:,6:12]) for name,values in controls["objects"].items())
    return fields


def raw_symbol(var):
    return var.__sym__ if hasattr(var,"__sym__") else getattr(var,"sym",var)


def correction(problem,controls):
    """Use the exact per-interval Jacobians from the currently evaluated native problem."""
    task=problem.to_task
    fields=force_variables(problem,controls)
    terms=[]
    for name,(kind,fn) in task.moto_wrap.named_constraints.items():
        variables={raw_symbol(arg).uid for arg in fn.in_args}
        relevant=[j for j,(sym,_) in enumerate(fields) if raw_symbol(sym).uid in variables]
        if relevant:
            terms.append((kind,fn,relevant))
    if not terms:
        raise RuntimeError("The native formulation exposed no wrench derivatives")
    updated=[np.zeros_like(old) for _,old in fields]
    n_vars=6*len(fields)
    modified=0
    for k,node in enumerate(task.sqp_coll.nodes):
        matrices,values=[],[]
        for kind,fn,relevant in terms:
            try:record=node.data(fn)
            except IndexError:continue
            val=np.asarray(record.v).ravel()
            ids = np.flatnonzero(val>.002) if kind=="ineq" else np.arange(len(val))
            if not len(ids):continue
            jac=np.zeros((len(ids),n_vars))
            for j in relevant:
                sym=fields[j][0]
                if not node.prob.is_active(raw_symbol(sym)):continue
                try:part=np.asarray(record.jac(sym),dtype=float)
                except (IndexError,RuntimeError,ValueError):continue
                if part.shape==(len(val),6):
                    jac[:,6*j:6*j+6]=part[ids]
            keep=np.max(np.abs(jac),axis=1)>1.e-10
            if np.any(keep):
                matrices.append(jac[keep]);values.append(val[ids][keep])
        if not values:continue
        residual=np.concatenate(values)
        if max(abs(residual))<.006:continue
        matrix=np.vstack([*matrices,.002*np.eye(n_vars)])
        rhs=np.r_[-residual,np.zeros(n_vars)]
        step=lsq_linear(matrix,rhs,bounds=(-12.,12.),method="bvls").x
        if not np.all(np.isfinite(step)):continue
        for j,array in enumerate(updated):array[k]=step[6*j:6*j+6]
        modified+=1
    return fields,updated,modified


def correct_initial_stance(task,plan,x,u,dt,grid):
    """Match the original stance throughout the first mode with smooth endpoint derivatives."""
    import pinocchio as pin
    rid=task.robot_id
    model=task.scene.robots[rid].pin_model
    data=model.createData()
    if not all(plan[foot][0] and plan[foot][0][-1]==1 for foot in ("left_sole","right_sole")):
        raise ValueError("A planted double-support start is required")
    state=x["robots"][rid]
    original=state[:grid+1,:model.nq].copy()
    initial=task.resolved_state.robots[rid]
    difference=pin.difference(model,original[0],initial.q)
    # Both feet in this archived stance are already within 1 mm of their model positions.
    anchors=[]
    for q in (original[0],initial.q):
        pin.framesForwardKinematics(model,data,q)
        anchors.append(np.array([data.oMf[model.getFrameId(foot)].translation.copy()
                                 for foot in ("left_sole","right_sole")]))
    if np.max(np.abs(anchors[0]-anchors[1]))>.002:
        raise ValueError("Starting foot contacts are too far apart for a stance transfer")
    progress=np.r_[0.,np.cumsum(dt[:grid])]/np.sum(dt[:grid])
    decay=1.-progress**3*(10.-15.*progress+6.*progress**2)
    for k,t in enumerate(decay):
        state[k,:model.nq]=pin.integrate(model,original[k],float(t)*difference)
    v=state[:grid+1,model.nq:model.nq+model.nv]
    old_v=v.copy()
    v[0]=initial.x[model.nq:model.nq+model.nv]
    for k in range(1,grid):
        new=pin.difference(model,state[k-1,:model.nq],state[k,:model.nq])
        old=pin.difference(model,original[k-1],original[k])
        v[k]+=(new-old)/dt[k-1]
    u["robots"][rid]["acceleration"][:grid]+=np.diff(v-old_v,axis=0)/dt[:grid,None]
    for k in range(grid+1):
        q=state[k,:model.nq]
        state[k,model.nq+model.nv:model.nq+model.nv+3]=pin.centerOfMass(model,data,q)
        state[k,-6:]=pin.computeCentroidalMomentum(model,data,q,v[k]).vector
    state[0]=initial.x


def retime_supported_trajectory(task, x, u, dt):
    """Keep the contact geometry and slow the trajectory within the native time bounds."""
    from scipy.ndimage import gaussian_filter1d, minimum_filter1d

    scale = u["t_scale"].reshape(-1)
    capacity = np.clip(1.99 / scale, 1.0, 1.35)
    # Spread the change across nearby shooting intervals when one is already
    # near its native maximum. This avoids large acceleration impulses.
    neighborhood = minimum_filter1d(capacity, size=11, mode="nearest")
    factor = np.minimum(capacity, gaussian_filter1d(neighborhood, sigma=3, mode="nearest"))
    rate = np.r_[1.0 / factor[0], 1.0 / factor]
    new_dt = dt * factor

    def rescale(velocities, accelerations):
        old = velocities.copy()
        velocities *= rate[:, None]
        old_change = np.diff(old, axis=0)
        new_change = np.diff(velocities, axis=0)
        accelerations[:] /= factor[:, None] ** 2
        accelerations += (new_change - old_change / factor[:, None]) / new_dt[:, None]

    for rid, states in x["robots"].items():
        model = task.scene.robots[rid].pin_model
        rescale(states[:, model.nq:model.nq + model.nv], u["robots"][rid]["acceleration"])
        states[:, -6:] *= rate[:, None]
    for name, states in x["objects"].items():
        rescale(states[:, 7:13], u["objects"][name][:, :6])
    scale *= factor
    return {"original_duration_s": float(dt.sum()), "new_duration_s": float(new_dt.sum()),
            "maximum_interval_factor": float(factor.max()), "maximum_time_scale": float(scale.max())}


def run(repo,dest):
    from refine_contact_route import write_report
    source=repo/"results/md_astra_campaign/banana_real/job_52346082_0_codex_astra/gen_18/results/to_run.pkl"
    source=Path(os.environ.get("MOTIONDISCO_WRENCH_TRAJECTORY",source))
    with source.open("rb") as file:rec=pickle.load(file)
    task=load_task();plan=rec["contact_mode_seq"]
    x,u=ts.warm_start_dicts(rec["results"])
    if os.environ.get("MOTIONDISCO_RETIME_SUPPORT") == "1":
        if not check(task, plan, rec["results"], 20)["pass"]:
            raise ValueError("Retiming requires an incoming trajectory that passes physical replay")
        dt = np.asarray(rec["results"]["step_ts"]).ravel()
        write_report(dest, "retiming", retime_supported_trajectory(task, x, u, dt))
    if os.environ.get("MOTIONDISCO_STANCE_TRANSFER")=="1":
        correct_initial_stance(task,plan,x,u,np.asarray(rec["results"]["step_ts"]).ravel(),20)
    for group,owners in [("robots",task.resolved_state.robots),("objects",task.resolved_state.env_objects)]:
        for name,body in owners.items():x[group][name][0]=body.x
    problem=to_eval._build_problem(task,plan,nodes_per_mode=20,time_per_mode=1.,presolve=0)
    to_eval._set_warm_start(problem,x,u)
    ocp=problem.to_task
    current=ocp.moto_wrap.get_results(ocp.sqp_coll)
    ocp.resolve_collisions(current["robot_xs"],current["obj_xs"])
    def evaluate():
        to_eval._set_warm_start(problem,x,u)
        ocp.sqp_coll.settings.ipm.warm_start=False
        result=ocp.sqp_coll.update(0,verbose=False)
        return float(result.inf_prim_res)
    initial=previous=evaluate()
    history=[initial]
    for outer in range(10):
        fields,delta,changed=correction(problem,u)
        if not changed:break
        originals=[w.copy() for _,w in fields]
        for step in (1.,.5,.2):
            for (_,w),base,dw in zip(fields,originals,delta):
                w[:]=base+step*dw
            residual=evaluate()
            if residual<previous-1e-5:break
        else:
            for (_,w),base in zip(fields,originals):w[:]=base
            evaluate()
            break
        history.append(residual)
        previous=residual
        write_report(dest,"projection",dict(iterations=outer+1,history=history,intervals=changed))
        if residual<.045:break
    raw=ocp.get_results(coll=True,include_torque=True)
    raw["step_ts"]=ocp.get_step_ts(raw)
    save(dest/"projected_trajectory.pkl",plan,raw)
    ph=check(task,plan,raw,20)
    worst=sorted(to_eval._violation_rows(ocp),key=lambda r:r["violation"],reverse=True)
    write_report(dest,"projected",dict(original_full_grid=True,history=history,
                 input_residual=initial,final_residual=previous,worst=worst[:6],
                 physical_pass=bool(ph["pass"]),fails=ph["fails"],goal=to_eval.goal_check(task,raw)))
    sol=to_eval._solve_problem(problem,guess=(x,u),max_iters=185)
    attempt=to_eval._finalize(problem,sol)
    best=sol.best if sol.status!=0 and sol.best is not None else sol.results
    ph=check(task,plan,best,20)
    save(dest/"native_trajectory.pkl",plan,best)
    write_report(dest,"native",dict(full_grid=True,converged=attempt.converged,
                 max_violation=attempt.max_constraint_violation,physical_pass=bool(ph["pass"]),
                 fails=ph["fails"],goal=to_eval.goal_check(task,best)))
