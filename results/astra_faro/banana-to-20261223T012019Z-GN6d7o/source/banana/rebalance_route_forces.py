"""Reallocate support wrenches on a recorded trajectory before the full native solve."""
import json
import pickle
from pathlib import Path

import numpy as np
import pinocchio as pin
from scipy.optimize import linprog
from faro.ocp.moto_contact.force_constr_funcs import ee_patch_env_force_constr, obj_patch_env_force_constr


def face(task, obj_pose, face_id):
    owner, index = task.scene.faces.by_id[face_id]
    feature = task.scene.objects[owner].features[:, index - 1]
    frame = obj_pose[owner]
    return (frame.act(feature[:3]), (frame.rotation @ feature[3:12].reshape(3, 3, order="F")).flatten("F"),
            feature[12:16])


def world_wrench_at(point):
    """Map a world-aligned wrench about point into one about the world origin."""
    transform = np.eye(6)
    transform[3:, :3] = pin.skew(point)
    return transform


def redistribute(task, plan, x, u, grid):
    robot = task.robot_id
    cfg = task.scene.robots[robot]
    model = cfg.pin_model
    data = model.createData()
    state = x["robots"][robot]
    controls = u["robots"][robot]
    obj = next(iter(x["objects"]))
    assert len(x["objects"]) == 1
    frames = {name: model.getFrameId(name) for name in cfg.patch_ees}
    static = {name: pin.XYZQUATToSE3(pose.q) for name, pose in task.resolved_state.fixed_env_objects.items()}
    ee_cone = ee_patch_env_force_constr().map(6)
    obj_cone = obj_patch_env_force_constr().map(6)
    records = []
    for k in range(len(state) - 1):
        m = k // grid
        active = [name for name in frames if plan[name][m]]
        # Handle native sticking contacts. Leave sliding modes and switch impulses unchanged.
        contacts = [plan[name][m] for name in [*active, obj] if plan[name][m]]
        if not active or any(c[-1] != 1 for c in contacts):
            continue
        if k % grid == grid - 1 and m + 1 < len(plan[obj]) and any(
                plan[name][m] != plan[name][m+1] for name in [*frames, obj]):
            continue
        q = state[k+1, :model.nq]
        v = state[k+1, model.nq:model.nq+model.nv]
        pin.computeJointJacobians(model, data, q)
        pin.updateFramePlacements(model, data)
        object_q = x["objects"][obj][k+1, :7]
        pose = pin.XYZQUATToSE3(object_q)
        objects = {**static, obj: pose}
        n = len(active) * 6
        world = np.zeros((6, n))
        reaction = np.zeros((6, n))
        torque_derivative = np.zeros((len(cfg.tau_max), n))
        torque = np.array(pin.rnea(model, data, q, v, controls["acceleration"][k])[6:])
        bounds, values = [], []
        for name, fid in frames.items():
            w = controls["wrenches"][name][k]
            jac = pin.getFrameJacobian(model, data, fid, pin.LOCAL_WORLD_ALIGNED)[:, 6:]
            torque -= jac.T @ w
            if name not in active:
                continue
            j = active.index(name)
            block = slice(6*j, 6*j+6)
            end = data.oMf[fid]
            external = world_wrench_at(end.translation)
            world[:, block] = external
            torque_derivative[:, block] = -jac.T
            target_face = plan[name][m][0]
            args = (end.translation, end.rotation.flatten("F"), cfg.patch_ees[name], *face(task, objects, target_face))
            matrix = np.asarray(ee_cone(*args, np.eye(6), .5, 1))
            rows = np.zeros((len(matrix), n))
            rows[:, block] = matrix
            bounds.append(rows)
            values.append(matrix @ w)
            if task.scene.faces.by_id[target_face][0] == obj:
                # The equal and opposite robot force acts on the object. Its
                # support wrench must change by this amount in body coordinates.
                transform = world_wrench_at(end.translation - pose.translation)
                rotate = pose.rotation.T
                reaction[:3, block] = rotate @ transform[3:]
                reaction[3:, block] = rotate @ transform[:3]
        if plan[obj][m]:
            source_face, target_face, _ = plan[obj][m]
            # The first contact number is a face local to the moving object.
            feature = task.scene.objects[obj].features[:, source_face - 1]
            args = (object_q, pose.act(feature[:3]),
                    (pose.rotation @ feature[3:12].reshape(3,3,order="F")).flatten("F"),
                    feature[12:16], *face(task, objects, target_face))
            matrix = np.asarray(obj_cone(*args, np.eye(6), .5, 1))
            bounds.append(matrix @ reaction)
            values.append(matrix @ u["objects"][obj][k, 6:12])
            equalities = world
        else:
            equalities = np.vstack((world, reaction))
        allowed = cfg.tau_max - np.abs(cfg.tau_max / cfg.vel_max * v[6:])
        bounds.extend((-torque_derivative, torque_derivative))
        values.extend((allowed-torque, allowed+torque))
        matrix, offset = np.vstack(bounds), np.concatenate(values)
        before = max(0., -float(offset.min()))
        if before < .012:
            continue
        # First minimize the worst cone or actuator violation, then use an L1
        # penalty to avoid unnecessary force changes when contacts are redundant.
        eye = np.eye(n)
        motion_rows = np.block([[eye, -eye], [-eye, -eye]])
        inequality = np.vstack((np.c_[-matrix, np.zeros_like(matrix), -np.ones(len(offset))],
                                np.c_[motion_rows, np.zeros(2*n)]))
        eq = np.c_[equalities, np.zeros((len(equalities), n+1))]
        result = linprog(np.r_[np.zeros(n), np.full(n, .0001), 1.], A_ub=inequality,
                         b_ub=np.r_[offset, np.zeros(2*n)], A_eq=eq, b_eq=np.zeros(len(eq)),
                         bounds=[(None,None)]*n + [(0,None)]*(n+1), method="highs")
        if not result.success:
            continue
        change = result.x[:n]
        after = max(0., -float((offset + matrix @ change).min()))
        if after >= before:
            continue
        for j, name in enumerate(active):
            controls["wrenches"][name][k] += change[6*j:6*j+6]
        if plan[obj][m]:
            u["objects"][obj][k,6:12] += reaction @ change
        records.append((before, after, np.max(abs(equalities @ change))))
    if not records:
        return dict(changed=0)
    return dict(changed=len(records), max_before=float(np.max(records, axis=0)[0]),
                max_after=float(np.max(records, axis=0)[1]), max_balance_change=float(np.max(records, axis=0)[2]))


def run(repo, dest):
    import to_eval
    import to_segments
    from _task_loader import load_task
    from trajectory_check import check
    from refine_contact_route import write_report
    source = Path(repo) / "results/md_astra_campaign/banana_real/job_52686782_0_codex_astra/gen_19/results"
    original = json.loads((source / "metrics.json").read_text())["public"]
    assert original["ik_feasible"] and not original["to_converged"]
    with (source / "to_run.pkl").open("rb") as file:
        record = pickle.load(file)
    task = load_task()
    plan = record["contact_mode_seq"]
    x, u = to_segments.warm_start_dicts(record["results"])
    report = redistribute(task, plan, x, u, 20)
    write_report(dest, "rebalanced", report)
    if not report["changed"]:
        return
    for group, owners in [("robots", task.resolved_state.robots), ("objects", task.resolved_state.env_objects)]:
        for name, state in owners.items():
            x[group][name][0] = state.x
    problem = to_eval._build_problem(task, plan, nodes_per_mode=20, time_per_mode=1., presolve=0)
    sol = to_eval._solve_problem(problem, guess=(x, u), max_iters=220)
    attempt = to_eval._finalize(problem, sol)
    physics = check(task, plan, attempt.results, 20)
    trajectory = sol.best if sol.status != 0 and sol.best is not None else sol.results
    with (dest/"trajectory.pkl").open("wb") as file:
        pickle.dump(dict(contact_mode_seq=plan, results=trajectory), file)
    write_report(dest, "native", dict(full_grid=True, converged=attempt.converged,
                 max_violation=attempt.max_constraint_violation, best=sol.best_prim,
                 physical_pass=bool(physics["pass"]), goal=attempt.goal, failures=physics["fails"]))
