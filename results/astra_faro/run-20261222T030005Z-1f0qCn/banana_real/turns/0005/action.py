from lab import *
from pathlib import Path
import inspect
import numpy as np
import to_eval
src = '''from stackplan import stackplan
from lab import append_mode

def approach():
    original = stackplan(False)
    plan = {name: list(seq[:5]) for name, seq in original.items()}
    append_mode(plan, left_sole=())
    append_mode(plan, left_sole=(1, 1))
    for name in plan:
        plan[name].extend(original[name][5:])
    return plan
'''
Path('/lab/approach.py').write_text(src)
import sys
sys.path.insert(0, '/lab')
from approach import approach
p = approach()
kin = previous(3, 0, 'ik')
seed = {}
for key in ('robot_xs', 'obj_xs'):
    seed[key] = {}
    for name, values in kin[key].items():
        a = np.asarray(values)
        print(key, name, a.shape, flush=True)
        b = np.insert(a, [5, 5], a[[5, 5]], axis=0)
        if key == 'robot_xs':
            b[6:9, 0] += [0.12, 0.18, 0.14]
        seed[key][name] = b
ok, result, metrics, _ = probe(p, kso=seed)
print('Approach KSO', ok, metrics['max_violation'], flush=True)
if ok:
    submit(p, kso=result, warm='pose', seconds=1.1, iterations=450)
else:
    submit(p, warm='pose', seconds=1.1, iterations=450)
print(inspect.getsource(to_eval._solve_problem), flush=True)