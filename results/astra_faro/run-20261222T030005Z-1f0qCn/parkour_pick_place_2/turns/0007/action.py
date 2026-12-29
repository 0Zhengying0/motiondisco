from lab import *
from plans import braced
from faro.cost.state_ctrl_cost import make_ocp_weights
import numpy as np

p = braced()
kin = previous(6, 0, 'ik')
seed = previous(6, 0, 'best')
w = make_ocp_weights(task.scene.robots)
scales = {key: 0.01 for key in w if key != 'robots'}
for robot_weights in w['robots'].values():
    for key in robot_weights:
        scales[key] = 0.1
print('Objective scales', scales)
submit(p, kso=kin, to=seed, weights=scales, seconds=1.2, iterations=800)
print('Seed final box xyz', np.round(seed['obj_xs']['white_box'][-1, :3], 5))
for mode in (9, 10, 11, 12, 18):
    sl = slice(20*mode, 20*(mode+1))
    dt = np.asarray(seed['t_scale'])[sl] * 0.06
    print('Mode', mode, 'duration', round(float(dt.sum()), 3), 'interval range', np.round([dt.min(), dt.max()], 3))