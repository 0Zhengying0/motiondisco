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
    if any(len(channel) != len(contacts) for channel in plan.values()):
        raise ValueError("All contact channels must span the same modes")
    lifted = next((i for i in reversed(range(len(contacts) - 1)) if not contacts[i]), None)
    if lifted is None:
        raise ValueError("No carry before the final placement")
    while lifted and not contacts[lifted - 1]:
        lifted -= 1
    for i in reversed(range(lifted)):
        if not contacts[i]:
            break
        both_feet_planted = plan["left_sole"][i] and plan["right_sole"][i]
        hands_free = not (plan["left_ee"][i] or plan["right_ee"][i])
        if both_feet_planted and hands_free:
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
    source = (Path(repo)/"results/md_astra_experiments/route_search/parkour_pick_place_2/"
              "job_53237191_7_codex_astra/gen_7/results/to_run.pkl")
    source = Path(os.environ.get("MOTIONDISCO_PLACEMENT_TRAJECTORY",source))
    refine(source,dest,load_task())


def refine(source,dest,task):
    """Repair the last placement, verify the stronger goal, and recheck the native task."""
    from refine_contact_route import write_report
    with source.open("rb") as file:
        archive = pickle.load(file)
    plan, old = archive["contact_mode_seq"], archive["results"]
    cut = find_pickup_window(plan)
    grid, remainder = divmod(len(old["t_scale"]), len(plan["white_box"]))
    if grid != 20 or remainder:
        raise ValueError("Expected the complete original 20-node grid")
    if any(tuple(plan[channel][-1]) != tuple(contact)
           for channel, contact in task.discrete_goal.items()):
        raise ValueError("The final contacts must match the original task")
    if not check(task,plan,old,grid)["pass"]:
        raise ValueError("The incoming full trajectory must pass physical replay")
    for group,initials in [("robot_xs",task.resolved_state.robots), ("obj_xs",task.resolved_state.env_objects)]:
        for name,initial in initials.items():
            first=np.asarray(old[group][name][0]).copy()
            if np.dot(first[3:7],initial.x[3:7])<0:
                first[3:7]*=-1
            if not np.allclose(first,initial.x,rtol=0.,atol=1.e-5):
                raise ValueError("The incoming trajectory does not start in the original scene state")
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
    from certify_full_placement import verify_full_placement
    verify_full_placement(task,plan,joined,dest)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trajectory",type=Path,help="A complete physically verified Parkour 2 to_run.pkl")
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    task=load_task("motiondisco.parkour_pick_place_2","default","place_box_on_table")
    args.output.mkdir(parents=True,exist_ok=False)
    refine(args.trajectory,args.output,task)
