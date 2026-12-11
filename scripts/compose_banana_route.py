"""Transfer a supported tabletop climb to the Banana crate step at a matched stance."""
import json
import pickle
from unittest.mock import patch

import numpy as np
import pinocchio as pin

import ik_eval
import to_eval
import to_segments
import to_warm_start
from _task_loader import load_task
from compose_parkour_route import load, mix_controls
from plan_checks import schedule_errors
from route_reuse import install_kso
from to_contact_projection import project
from trajectory_check import check


def run(repo, dest):
    from refine_contact_route import write_report
    source = repo / "results/md_astra_campaign/parkour_pick_place_2/job_52363537_7_codex_astra/gen_15/results"
    ending = repo / "results/md_astra_campaign/banana_real/job_52346082_0_codex_astra/gen_18/results"
    parent = load(source / "to_run.pkl")
    child = load(ending / "ik_run.pkl")
    task = load_task()
    nominal = load_task("motiondisco.banana_real", "goal", "grasp").resolved_state
    robot = task.robot_id
    model = task.scene.robots[robot].pin_model
    cut, resume, grid = 14, 17, 20
    a = parent["contact_mode_seq"].copy()
    a["crate"] = a.pop("white_box")
    b = child["contact_mode_seq"]
    assert all(tuple(a[k][cut]) == tuple(b[k][resume]) for k in b)
    assert all(tuple(a[k][cut]) == (2,1) for k in ("left_sole", "right_sole"))
    assert not a["left_ee"][cut] and not a["right_ee"][cut]
    plan = {key: list(map(tuple, a[key][:cut])) + list(map(tuple, b[key][resume:])) for key in b}
    assert not schedule_errors(plan)
    assert all(plan[key][-1] == tuple(value) for key, value in task.discrete_goal.items())
    (dest/"contacts.json").write_text(json.dumps(plan))
    n = len(plan["crate"])
    native_x, native_u = to_segments.warm_start_dicts(parent["results"])
    native_x["objects"]["crate"] = native_x["objects"].pop("white_box")
    native_u["objects"]["crate"] = native_u["objects"].pop("white_box")
    pelvis = native_x["robots"][robot]
    pelvis[:, 0] += 1.
    pelvis[:, model.nq+model.nv] += 1.
    box = native_x["objects"]["crate"]
    box[:, 0] += 1.
    start = task.resolved_state.env_objects["crate"].q[:3] - box[0,:3]
    landing = nominal.env_objects["crate"].q[:3] - box[cut*grid,:3]
    # The source box has different dimensions. Shift the carried pose smoothly
    # between the target scene's original floor contact and its upper landing.
    phase = np.clip((np.arange(len(box))/grid - 1.) / 6., 0., 1.)[:,None]
    box[:,:3] += (1-phase)*start + phase*landing
    kso = child["results"]
    seed = {}
    for group, key, name, dim in [("robots","robot_xs",robot,model.nq), ("objects","obj_xs","crate",7)]:
        initial = native_x[group][name][0:cut*grid:grid,:dim]
        final = np.array(kso[key][name][resume:,:dim], copy=True)
        reference = nominal.robots[robot].q if group == "robots" else nominal.env_objects["crate"].q
        if group == "objects":
            # The crate stays on the table throughout the transferred ending.
            final[:] = reference
        else:
            for j, t in enumerate(np.linspace(0.,1.,4), start=len(final)-4):
                final[j] = pin.interpolate(model, final[j], reference, t)
        seed[key] = {name:np.vstack([initial, final])}
    def initialize(problem, cms):
        time = np.array([0., n])
        install_kso(problem, (seed, (time,time)), n, ik_eval.KSO_PAD)
    with patch.object(ik_eval.kso_warm_start,"apply",initialize):
        cost, result, error = ik_eval._run_ik_once(plan,n,"hard",fresh=True)
    if error:
        raise RuntimeError(error)
    solver = ik_eval._pools["hard"][1][ik_eval.bucket_length(n)]
    write_report(dest,"kso",dict(modes=n,feasible=cost is not False,
                 max_violation=float(solver.get_performance_metrics()["max_violation"])))
    if cost is False:
        return
    with (dest/"kso.pkl").open("wb") as file:
        pickle.dump(result,file)
    native = to_eval._build_problem(task,plan,nodes_per_mode=grid,time_per_mode=1.,presolve=0)
    x,u = to_warm_start.build_guess(native.to_task,result,plan,n,grid,with_velocities=False)
    project(task,plan,(x,u),grid,native.to_task.dt_traj)
    end = cut*grid
    weight = np.clip((end-np.arange(end+1))/(3*grid),0.,1.)
    for group,name,dim in [("robots",robot,model.nq),("objects","crate",7)]:
        new,old = x[group][name],native_x[group][name]
        for j,t in enumerate(weight):
            if group == "robots":
                new[j,:dim] = pin.interpolate(model,new[j,:dim],old[j,:dim],float(t))
            else:
                pose = pin.SE3.Interpolate(pin.XYZQUATToSE3(new[j,:dim]),pin.XYZQUATToSE3(old[j,:dim]),float(t))
                new[j,:dim] = pin.SE3ToXYZQUAT(pose)
            new[j,dim:] = (1-t)*new[j,dim:] + t*old[j,dim:]
    mix_controls(u,native_u,weight[:-1])
    x["robots"][robot][0] = task.resolved_state.robots[robot].x
    x["objects"]["crate"][0] = task.resolved_state.env_objects["crate"].x
    sol = to_eval._solve_problem(native,guess=(x,u),max_iters=220)
    attempt = to_eval._finalize(native,sol)
    trajectory = sol.best if sol.status != 0 and sol.best is not None else sol.results
    physics = check(task,plan,trajectory,grid)
    with (dest/"trajectory.pkl").open("wb") as file:
        pickle.dump(dict(contact_mode_seq=plan,results=trajectory),file)
    write_report(dest,"native",dict(full_grid=True,converged=attempt.converged,
                 max_violation=attempt.max_constraint_violation,best_residual=sol.best_prim,
                 goal=to_eval.goal_check(task,trajectory),
                 physical_pass=bool(physics["pass"]),failures=physics["fails"]))
