from lab import *
import inspect
import numpy as np
from pathlib import Path
print(inspect.getsource(previous))
print(inspect.getsource(optimize))
print('saved', [f.name for f in Path('/history/0001/0001').iterdir()])
def transfer(box, left, right, base):
    p = get_initial_mode()
    append_mode(p, left_ee=(left,1), right_ee=(right,1))
    append_mode(p, **{box: ()})
    append_mode(p, **{box: (6,base,1)})
    append_mode(p, left_ee=(), right_ee=())
    return p
kin = previous(1,1,'ik')
for key, value in kin['obj_xs'].items():
    print(key,np.round(np.asarray(value)[...,:3],3))
p = transfer('green_box',11,9,14)
for stage in ['best','to']:
    try:
        seed = previous(1,1,stage)
        if seed and seed.get('robot_xs'):
            print('restart',stage, list(seed))
            submit(p,kso=kin,to=seed,iterations=600)
            break
    except (OSError,ValueError,KeyError,TypeError) as e:
        print(type(e).__name__,str(e)[:250])
submit(transfer('white_box',17,15,20), warm='velocities',seconds=1.5,iterations=450)