from lab import *
from pathlib import Path
import sys, json, inspect
import numpy as np
sys.path.insert(0, '/lab')
from approach import approach
import to_eval
p0 = approach()
kin = previous(5, 0, 'ik')
old = previous(5, 0, 'best')
n = len(p0['left_sole'])
print('Previous contact sequence', list(enumerate(zip(p0['left_sole'], p0['right_sole']))), flush=True)
for free in (False, True):
    keep = list(range(n-3)) + [n-1]
    p = {k:[v[i] for i in keep] for k,v in p0.items()}
    p['left_sole'][-1] = () if free else (2,1)
    # Each KSO row after the initial state corresponds to one retained mode.
    rows = [0]+[i+1 for i in keep]
    guess = {k:{name:np.asarray(v)[rows].copy() for name,v in kin[k].items()} for k in ('robot_xs','obj_xs')}
    ok, res, metrics, solver = probe(p, kso=guess)
    print('KSO free left foot', free, 'violation', metrics['max_violation'], flush=True)
    if not ok:
        continue
    Path('/lab/stance6.json').write_text(json.dumps(p))
    submit(p, kso=res, seconds=1.2, warm='contacts', iterations=400)
    break
else:
    # Both altered stances missed the KSO threshold. Retain the feasible approach and allow more physical time for the climb and grasp.
    submit(p0, kso=kin, seconds=1.6, warm='contacts', iterations=400)
print('Previous best base positions', np.round(np.asarray(old['robot_xs']['robot'])[::20,:3],3), flush=True)
print('TO build',inspect.getsource(to_eval._build_problem)[-8000:], flush=True)
print('Turn 1 plans', [(str(f),f.read_text()[:2500]) for f in sorted(Path('/history/0001').glob('*/plan.json'))], flush=True)