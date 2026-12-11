"""Move an opposed fixed-object grasp into the friction cone without a net external wrench."""
import numpy as np
import pinocchio as pin


def preload(task, plan, trajectory, guess, grid=20, mu=.5, margin=6., max_force=30.):
    rid = task.robot_id
    model = task.scene.robots[rid].pin_model
    data = model.createData()
    states = np.asarray(trajectory['robot_xs'][rid])
    wrenches = guess[1]['robots'][rid]['wrenches']
    # warm_start_dicts can return views into the input archive. Copy only the
    # two modified channels so the unmodified trajectory remains available.
    hands = ('left_ee','right_ee')
    for hand in hands:
        wrenches[hand] = np.asarray(wrenches[hand], dtype=float).copy()
    frame_ids = [model.getFrameId(hand) for hand in hands]
    changed, biggest, net_err = 0, 0., 0.
    for i, contacts in enumerate(zip(*(plan[h] for h in hands),strict=True)):
        if any(not c for c in contacts):
            continue
        faces = [task.scene.faces.by_id[c[0]] for c in contacts]
        if faces[0][0] != faces[1][0] or faces[0][0] not in task.resolved_state.fixed_env_objects:
            continue
        owner = faces[0][0]
        transform = pin.XYZQUATToSE3(task.resolved_state.fixed_env_objects[owner].q)
        feats = [task.scene.objects[owner].features[:,local-1] for _,local in faces]
        centers = [transform.act(f[:3]) for f in feats]
        normals = [transform.rotation @ f[3:12].reshape(3,3,order='F')[:,2] for f in feats]
        diff = centers[0]-centers[1]; norm = np.linalg.norm(diff)
        if norm < 1e-6 or normals[0] @ normals[1] > -.98:
            continue
        axis = diff / norm
        if axis @ normals[0] < .98 or axis @ normals[1] > -.98:
            continue
        new_grasp = i==0 or any(tuple(plan[h][i-1])!=tuple(plan[h][i]) for h in hands)
        for k in range(i*grid,(i+1)*grid):
            required = 0.
            for h,n in zip(hands,normals):
                f = wrenches[h][k,:3]; fn = f @ n
                required = max(required, (np.linalg.norm(f-fn*n)+margin)/mu - fn)
            ramp = min(1., (k-i*grid)/4.) if new_grasp else 1.
            squeeze = min(max_force,required)*ramp
            if squeeze <= 1e-8:
                continue
            pin.framesForwardKinematics(model,data,states[k+1,:model.nq])
            net = np.zeros(3)
            for h, center, frame, sign in zip(hands,centers,frame_ids,(1.,-1.)):
                force = sign*squeeze*axis
                ee = data.oMf[frame].translation
                moment = np.cross(center-ee,force)
                wrenches[h][k,:3] += force
                wrenches[h][k,3:] += moment
                net += np.cross(ee,force)+moment
            net_err = max(net_err,np.linalg.norm(net)); changed += 1
            biggest = max(biggest,squeeze)
    return dict(intervals=changed,max_added_force=float(biggest),max_net_moment=float(net_err))
