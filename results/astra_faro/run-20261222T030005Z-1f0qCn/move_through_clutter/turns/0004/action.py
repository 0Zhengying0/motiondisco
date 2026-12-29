from lab import *
import numpy as np
p = get_initial_mode()
stance = {'right_sole': (1, 1), 'left_sole': (1, 1)}
for i, face in enumerate([1, 1, 1, 14, 20, 1, 1, 1, 1]):
    foot = 'right_sole' if i % 2 == 0 else 'left_sole'
    append_mode(p, **{**stance, foot: ()})
    stance[foot] = (face, 1)
    if i == 4:
        append_mode(p, **stance)
append_mode(p, **stance)
kin = previous(2, 0, stage='ik')
traj = previous(2, 0, stage='to')
seed = {'robot_xs': {}, 'obj_xs': {}}
for block in seed:
    for name, old in kin[block].items():
        old = np.asarray(old)
        states = np.asarray(traj[block][name])
        if states.ndim == 2 and states.shape[0] == 221 and states.shape[1] >= old.shape[1]:
            poses = states[::20, :old.shape[1]].copy()
            if not np.allclose(np.linalg.norm(poses[:, 3:7], axis=1), 1., atol=0.01):
                poses = old.copy()
        else:
            poses = old.copy()
        poses[0] = old[0]
        seed[block][name] = np.insert(poses, 6, poses[6], axis=0)
        print(name, states.shape, np.round(poses[:, :3], 3).tolist(), flush=True)
submit(p, kso=seed, warm='contacts', seconds=1.1, iterations=450)
print('Previous time scale', str(traj.get('t_scale'))[:1000])