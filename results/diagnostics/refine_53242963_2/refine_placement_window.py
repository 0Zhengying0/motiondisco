"""Replan the final carry while keeping an independently validated approach trajectory."""
from dataclasses import replace
import pickle
import os
from pathlib import Path

import numpy as np
import pinocchio as pin

import to_eval
import to_segments as ts
from _task_loader import load_task
from to_contact_projection import fit
from trajectory_check import check


def slice_tree(tree, start):
    if isinstance(tree, dict):
        return {key:slice_tree(value,start) for key,value in tree.items()}
    return np.asarray(tree)[start:].copy()


def find_pickup_window(plan):
    """Start at the last two-foot free-hand stance before the final pickup."""
    contacts = plan["white_box"]
    if not contacts or not contacts[-1]:
        raise ValueError("The plan must finish with a supported box")
    lifted = next((i for i in range(len(contacts)-2,-1,-1) if not contacts[i]), None)
    if lifted is None:
        raise ValueError("No carry before the final placement")
    while lifted and not contacts[lifted-1]:
        lifted -= 1
    for i in range(lifted-1,-1,-1):
        if not contacts[i]:
            break
        if (all(plan[foot][i] for foot in ("left_sole","right_sole"))
                and not any(plan[palm][i] for palm in ("left_ee","right_ee"))):
            return i
    raise ValueError("The measured path has no stable approach to the final pickup")


def steer_hands(task, plan, x, u, dt, grid):
    robot = task.robot_id
    model = task.scene.robots[robot].pin_model
    data = model.createData()
    state = x["robots"][robot]
    old = state[:,:model.nq].copy()
    new = state[:,:model.nq]
    box = x["objects"]["white_box"]
    before = box[:,:3].copy()
    target = np.asarray(task.terminal_goal.objects["white_box"].value)
    offset = target - box[-1,:3]
    lifted = next(i for i,contact in enumerate(plan["white_box"]) if not contact)
    placed = next(i for i in range(lifted+1,len(plan["white_box"])) if plan["white_box"][i])
    progress = np.clip((np.arange(len(box))/grid-lifted)/max(1,placed-lifted),0.,1.)
    shift = (progress**2*(3.-2.*progress))[:,None]*offset
    box[:,:3] += shift
    for hand in ("left_ee","right_ee"):
        frame = model.getFrameId(hand)
        side = hand.split("_")[0] + "_"
        ids = [j for j,name in enumerate(model.names) if name.startswith(side)
               and any(part in name for part in ("shoulder","elbow","wrist"))]
        iv, iq = [model.joints[j].idx_v for j in ids], [model.joints[j].idx_q for j in ids]
        for k in np.flatnonzero(progress > 0):
            mode = min(len(plan[hand])-1,int(k)//grid)
            contact = plan[hand][mode]
            if not contact or task.scene.faces.by_id[contact[0]][0] != "white_box":
                continue
            pin.framesForwardKinematics(model,data,old[k])
            pose = data.oMf[frame].copy()
            pose.translation = pose.translation + shift[k]
            fit(model,data,new[k],frame,iv,iq,pose)
    # Corrections vanish before pickup. Preserve the incoming state and its
    # momentum exactly at the boundary with the validated approach.
    old_v = state[:,model.nq:model.nq+model.nv].copy()
    v = state[:,model.nq:model.nq+model.nv]
    for k in range(1,len(box)):
        dv = (pin.difference(model,new[k-1],new[k])-pin.difference(model,old[k-1],old[k]))/dt[k-1]
        v[k] += dv
        state[k,model.nq+model.nv:model.nq+model.nv+3] = pin.centerOfMass(model,data,new[k])
        state[k,-6:] = pin.computeCentroidalMomentum(model,data,new[k],v[k]).vector
    u["robots"][robot]["acceleration"] += np.diff(v-old_v,axis=0)/dt[:,None]
    old_twist = box[:,7:10].copy()
    for k in range(1,len(box)):
        box[k,7:10] += pin.XYZQUATToSE3(box[k,:7]).rotation.T @ (
            (box[k,:3]-box[k-1,:3]-before[k]+before[k-1])/dt[k-1])
    u["objects"]["white_box"][:,:3] += np.diff(box[:,7:10]-old_twist,axis=0)/dt[:,None]


def save_trajectory(dest, name, plan, result):
    with (dest/(name+"_trajectory.pkl")).open("wb") as file:
        pickle.dump(dict(contact_mode_seq=plan,results=result),file)


def run(repo,dest):
    from refine_contact_route import write_report
    source = (Path(repo)/"results/md_astra_experiments/route_search/parkour_pick_place_2/"
              "job_53237191_7_codex_astra/gen_7/results/to_run.pkl")
    source = Path(os.environ.get("MOTIONDISCO_PLACEMENT_TRAJECTORY",source))
    with source.open("rb") as file:
        archive = pickle.load(file)
    task = load_task()
    plan, old = archive["contact_mode_seq"], archive["results"]
    grid = len(old["t_scale"]) // len(plan["white_box"])
    if grid != 20 or len(old["t_scale"]) != 20*len(plan["white_box"]):
        raise ValueError("Expected the complete original 20-node grid")
    cut = find_pickup_window(plan)
    assert not plan["left_ee"][cut] and not plan["right_ee"][cut]
    assert check(task,plan,old,grid)["pass"]
    prefix = ts.truncate_results(old,cut*grid)
    start = ts.start_from_results(prefix,task.robot_id,task.scene.robots[task.robot_id].nq)
    subplan = ts.slice_plan(plan,cut,len(plan["white_box"]))
    guided = ts.with_end_state(prefix,start,task.robot_id)
    subtask = to_eval._segment_task(task,start,replace(task.terminal_goal,to="hard"))
    x,u = ts.warm_start_dicts(old)
    guess = slice_tree(x,cut*grid),slice_tree(u,cut*grid)
    steer_hands(task,subplan,*guess,np.array(old["step_ts"])[cut*grid:],grid)
    ts.inject_start(guess[0],start,task.robot_id)
    local = to_eval._build_problem(subtask,subplan,nodes_per_mode=grid,time_per_mode=1.,presolve=0)
    # Keep the new window's starting pose out of the cost references. Match the
    # full scene objective while enforcing the desired placement in the window.
    to_eval._set_reference(local,task.resolved_state)
    solved = to_eval._solve_problem(local,guess=guess,max_iters=180)
    attempt = to_eval._finalize(local,solved)
    trajectory = solved.best if solved.status!=0 and solved.best is not None else solved.results
    joined = ts.stitch_results([guided,trajectory])
    physical = check(task,plan,joined,grid)
    save_trajectory(dest,"stitched",plan,joined)
    write_report(dest,"window",dict(source=str(source),cut=cut,converged=attempt.converged,max_violation=attempt.max_constraint_violation,
                 best=solved.best_prim,goal=to_eval.goal_check(task,joined),physical_pass=bool(physical["pass"]),
                 failures=physical["fails"],worst=physical["worst"],where=physical["where"]))
    # The window is a candidate initializer. Report a numerical success only
    # when the original whole-scene TO actually converges.
    full = to_eval._build_problem(task,plan,nodes_per_mode=grid,time_per_mode=1.,presolve=0)
    complete = to_eval._solve_problem(full,guess=ts.warm_start_dicts(joined),max_iters=200)
    final = to_eval._finalize(full,complete)
    result = complete.best if complete.status!=0 and complete.best is not None else complete.results
    save_trajectory(dest,"native",plan,result)
    physical = check(task,plan,result,grid)
    write_report(dest,"native",dict(full_grid=True,converged=final.converged,max_violation=final.max_constraint_violation,
                 goal=to_eval.goal_check(task,result),physical_pass=bool(physical["pass"]),
                 failures=physical["fails"],worst=physical["worst"],where=physical["where"]))
