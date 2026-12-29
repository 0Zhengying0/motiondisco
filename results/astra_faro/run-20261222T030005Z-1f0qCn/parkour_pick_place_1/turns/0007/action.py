from lab import *
import json
from pathlib import Path
import numpy as np
p = {k: [tuple(v) for v in rows] for k, rows in json.loads(Path('/lab/t5_steps.json').read_text()).items()}
kin = previous(6, 0, 'ik')
tr = previous(6, 0, 'to')
box = np.array(tr['x0_dict']['objects']['white_box'], dtype=float, copy=True)
for turn, candidate in [(5, 1), (6, 0)]:
    result = previous(turn, candidate, 'to')
    print('turn', turn, 'landing box', np.round(result['obj_xs']['white_box'][180, :3], 4), 'pelvis', np.round(result['robot_xs'][task.robot_id][180, :3], 4))
phase = np.arange(len(box)) / 20
# Smooth the offset during free carry and hold it fixed during tabletop support.
s = np.clip((phase - 2) / 4, 0, 1)
r = np.clip(phase - 13, 0, 1)
alpha = s*s*(3-2*s) - r*r*(3-2*r)
offset = np.array([0.08, -0.12])
box[:, :2] += alpha[:, None] * offset
tr['x0_dict']['objects']['white_box'] = box.copy()
tr['obj_xs']['white_box'] = box.copy()
print('first placement seed', box[180, :3], 'second placement', box[280, :3])
submit(p, kso=kin, to=tr, warm='pose', iterations=360)