from lab import *
from pathlib import Path
import inspect
import numpy as np
import route_reuse
exec(Path('/lab/stackplan.py').read_text())
p = stackplan(False)
kin = previous(3, 0, 'ik')
seed = previous(3, 0, 'best')
submit(p, kso=kin, to=seed, seconds=1.0, iterations=550)
for key in ('robot_xs', 'obj_xs', 't_scale'):
    block = seed.get(key, {})
    for name, value in (block.items() if isinstance(block, dict) else [(key, block)]):
        a = np.asarray(value)
        print(key, name, a.shape)
        if a.ndim == 2 and a.shape[1] >= 3:
            print(np.round(a[::20, :3], 3))
        elif key == 't_scale':
            print('time scales', np.round(a.ravel()[::max(1, a.size//14)], 3))
print(inspect.getsource(route_reuse.to_guess), flush=True)