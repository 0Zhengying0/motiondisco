import sys, json
from pathlib import Path
import numpy as np
from lab import previous, probe, submit
sys.path.insert(0, '/lab')
from approach import approach
base = approach()
kin = previous(5, 0, 'ik')
old = previous(5, 0, 'best')
print('Existing contacts', list(enumerate(zip(*(base[k] for k in ('left_sole','right_sole','left_ee','right_ee'))))), flush=True)
# Modes 5 and 6 move the approach foot. Modes 7 and 9 swing the right and left feet onto the table.
variants = [((6, 9), (6, 8)), ((6, 8), (6, 9)), ((6, 8), (6, 8)), ((6, 9), None), (None, (6, 9))]
best = None
for windows in variants:
    p = {k:list(v) for k,v in base.items()}
    for key, window in zip(('left_ee','right_ee'), windows):
        # Preserve the crate placement. Release both hands in mode 5 so either can plant afresh.
        for i in range(5, 11):
            p[key][i] = (2,1) if window and window[0] <= i <= window[1] else ()
    guess = {group:{name:np.asarray(a).copy() for name,a in kin[group].items()} for group in ('robot_xs','obj_xs')}
    ok, res, metrics, _ = probe(p, kso=guess)
    violation = float(metrics['max_violation'])
    print('Hand support windows', windows, 'KSO', violation, flush=True)
    if np.isfinite(violation) and (best is None or violation < best[0]):
        best = violation, p, res
    if ok:
        break
if best is not None and best[0] <= .01:
    _, p, res = best
    Path('/lab/climb8.json').write_text(json.dumps(p))
    submit(p, kso=res, seconds=1.15, warm='velocities', iterations=500)
else:
    # Retry the closest supported schedule from poses visited by the dynamic solver.
    if best is not None:
        _, p, _ = best
        guess = {g:{k:np.asarray(old[g][k])[::20,:np.asarray(a).shape[1]].copy() for k,a in kin[g].items()} for g in ('robot_xs','obj_xs')}
        ok, res, metrics, _ = probe(p, kso=guess)
        print('Dynamic pose seed KSO', metrics['max_violation'], flush=True)
    else:
        ok = False
    if ok:
        Path('/lab/climb8.json').write_text(json.dumps(p))
        submit(p, kso=res, seconds=1.15, warm='velocities', iterations=500)
    else:
        p = base
        Path('/lab/climb8.json').write_text(json.dumps(p))
        submit(p, kso=kin, to=old, seconds=1.1, hard_to=False, iterations=400)
print('Selected hand sequence', list(zip(p['left_ee'], p['right_ee'])), flush=True)