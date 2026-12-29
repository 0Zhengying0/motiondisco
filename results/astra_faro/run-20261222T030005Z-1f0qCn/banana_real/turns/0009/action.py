import inspect, sys
import numpy as np
from lab import previous, submit, hard
from faro.cost.state_ctrl_cost import make_ocp_weights
import to_eval, to_segments
sys.path.insert(0, '/lab')
from stackplan import stackplan
p = stackplan(False)
kin = previous(3, 0, 'ik')
seed = previous(3, 0, 'best')
weights = make_ocp_weights(hard.scene.robots)
print('Weight scaling implementation', inspect.getsource(to_eval.scale_weights), flush=True)
print('Default weights', str(weights)[:5000], flush=True)
scales = {}
for key in weights:
    if not isinstance(key, str):
        continue
    from copy import deepcopy
    try:
        trial = deepcopy(weights)
        to_eval.scale_weights(trial, {key:0.03})
        scales[key] = 0.03
    except (KeyError, ValueError, TypeError, IndexError, AttributeError):
        pass
print('Selected scales', scales, flush=True)
ts = np.asarray(seed.get('step_ts', []), dtype=float).ravel()
if ts.size:
    print('Previous time axis', ts.shape, np.round(ts[:5],4), np.round(ts[-5:],4), flush=True)
    if len(ts) == 20*len(p['left_sole'])+1:
        print('Mode durations', np.round(np.diff(ts[::20]),3), flush=True)
submit(p, kso=kin, to=seed, seconds=1.0, iterations=400, weights=scales or None, hard_to=True, presolve=0)
print('Segment helpers', [(n,str(inspect.signature(f))) for n,f in inspect.getmembers(to_segments,inspect.isfunction) if f.__module__ == to_segments.__name__], flush=True)
import route_reuse
print('TO seed resampling',inspect.getsource(route_reuse.to_guess)[:7000], flush=True)
from pathlib import Path
print('Available TO modules',[v.name for v in Path(to_eval.__file__).parent.glob('to_*.py')], flush=True)