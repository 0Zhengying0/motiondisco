from lab import *
import json, inspect
from pathlib import Path
import numpy as np
import to_eval
p = {k: [tuple(v) for v in rows] for k, rows in json.loads(Path('/lab/t5_steps.json').read_text()).items()}
kin = previous(6, 0, 'ik')
def smooth(t, start, end):
    z = np.clip((t-start)/(end-start), 0., 1.)
    return z*z*(3.-2.*z)
for lateral, move_robot in [(-0.035, False), (-0.20, True)]:
    tr = previous(6, 0, 'to')
    box = np.array(tr['obj_xs']['white_box'], copy=True)
    robot = np.array(tr['robot_xs'][task.robot_id], copy=True)
    phase = np.arange(len(box))/20.
    parked = smooth(phase, 2, 6) - smooth(phase, 13, 14)
    box[:, 1] += lateral*parked
    if move_robot:
        carry = smooth(phase, 3, 5) - smooth(phase, 7, 8.8)
        climb = smooth(phase, 7.5, 9) - smooth(phase, 11, 12.5)
        robot[:, 1] += -0.10*carry + 0.06*climb
    tr['x0_dict']['objects']['white_box'] = box.copy()
    tr['obj_xs']['white_box'] = box
    tr['x0_dict']['robots'][task.robot_id] = robot.copy()
    tr['robot_xs'][task.robot_id] = robot
    print('offset', lateral, 'landing box', box[180,:3], 'pelvis', robot[180,:3])
    submit(p, kso=kin, to=tr, iterations=360)
from faro.cost.state_ctrl_cost import make_ocp_weights
print('objective weight names', list(make_ocp_weights(task.scene.robots)))
print(inspect.getsource(to_eval.configure_geometry)[:4500])