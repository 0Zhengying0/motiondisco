from lab import *
from pathlib import Path
import inspect
import numpy as np
exec(Path('/lab/stackplan.py').read_text())
p = stackplan(False)
folder = Path('/history/0002/0001')
print('Available results', sorted(x.name for x in folder.iterdir()), flush=True)
kin = previous(2, 1, 'ik')
for stage in ('best', 'to'):
    try:
        seed = previous(2, 1, stage)
        blocks = [np.asarray(v) for key in ('robot_xs', 'obj_xs', 'vdot_rob', 'rob_Ws', 'obj_Vdots', 'obj_Ws', 't_scale') for v in (seed.get(key, {}).values() if isinstance(seed.get(key, {}), dict) else [seed[key]])]
        if blocks and all(np.isfinite(v).all() for v in blocks):
            print('Using', stage, flush=True)
            break
    except (FileNotFoundError, KeyError, TypeError, ValueError) as err:
        print(stage, str(err), flush=True)
else:
    seed = None
submit(p, kso=kin, to=seed, seconds=1.0, iterations=900)
if seed is not None:
    for key in ('robot_xs', 'obj_xs', 't_scale'):
        vals = seed.get(key, {})
        for name, val in (vals.items() if isinstance(vals, dict) else [(key, vals)]):
            a = np.asarray(val)
            print(key, name, a.shape, 'range', (a.min(), a.max()) if a.size else None)
            if key in ('robot_xs', 'obj_xs') and a.ndim == 2:
                print('Mode boundary positions', np.round(a[::20, :3], 3))
print(inspect.getsource(optimize), flush=True)