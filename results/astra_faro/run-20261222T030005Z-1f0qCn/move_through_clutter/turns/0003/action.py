from lab import *
import numpy as np
from pathlib import Path
p = get_initial_mode()
stance = {'right_sole': (1, 1), 'left_sole': (1, 1)}
for i, face in enumerate([1, 1, 1, 14, 20, 1, 1, 1, 1]):
    foot = 'right_sole' if i % 2 == 0 else 'left_sole'
    append_mode(p, **{**stance, foot: ()})
    stance[foot] = (face, 1)
append_mode(p, **stance)
kin = previous(2, 0, stage='ik')
for stage in ('best', 'to'):
    try:
        traj = previous(2, 0, stage=stage)
        if traj is None or not traj.get('robot_xs'):
            continue
        submit(p, kso=kin, to=traj, warm='contacts', seconds=1.1, iterations=800)
        print('Submitted trajectory from', stage, flush=True)
        break
    except (OSError, KeyError, ValueError, TypeError) as err:
        print(stage, str(err), flush=True)
else:
    submit(p, kso=kin, warm='contacts', seconds=1.1, iterations=800)
print('Prior result files', sorted(f.name for f in Path('/history/0002/0000').iterdir()))