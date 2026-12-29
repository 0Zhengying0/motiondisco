import json
from pathlib import Path
import numpy as np
from lab import get_initial_mode, append_mode, probe, submit, previous

old = previous(3, 0, 'ik')
queued = 0
for brace, flight in [(True, True), (False, True), (True, False), (False, False)]:
    p = get_initial_mode()
    centers = [[0., 0., .775]]
    def add(center, **changes):
        append_mode(p, **changes)
        centers.append(center)
    if brace:
        add([.16, .01, .70], left_ee=(2, 1))
    add([.16, .06, .76], right_sole=())
    add([.31, .00, .79], right_sole=(14, 1))
    add([.42, -.04, 1.00], left_sole=())
    add([.59, .01, 1.10], left_sole=(2, 1))
    if brace:
        add([.65, .04, 1.15], left_ee=())
    add([.77, .09, 1.34], right_sole=())
    add([.88, .01, 1.46], right_sole=(2, 1))
    if flight:
        add([.95, .00, 1.66], left_sole=(), right_sole=())
    add([.988, 0., 1.82], left_sole=(), right_sole=(), left_ee=(9, 1), right_ee=(11, 1))
    ikguess = {}
    for group in ('robot_xs', 'obj_xs'):
        ikguess[group] = {}
        for name, raw in old[group].items():
            a = np.asarray(raw)
            offset = len(a) - 14
            c = np.array(([centers[0]] if offset == 1 else []) + centers)
            arr = np.repeat(a[:1], len(c), axis=0)
            if group == 'robot_xs':
                arr[:, :3] = c
                arr[-1] = a[-1]
                arr[-1, :3] = c[-1]
            ikguess[group][name] = arr
    solver = None
    for guess in [ikguess, None]:
        try:
            ok, kin, metrics, solver = probe(p, kso=guess, solver=solver)
        except Exception as exc:
            print('KSO exception', repr(exc), flush=True)
            solver = None
            continue
        residual = metrics['max_violation']
        print('Table jump', brace, flight, 'seeded', guess is not None, 'residual', residual, flush=True)
        if ok and residual <= .01:
            print('Pelvis', np.round(np.asarray(kin['robot_xs']['robot'])[:, :3], 2).tolist(), flush=True)
            Path(f'/lab/step13_{queued}.json').write_text(json.dumps(p))
            submit(p, kso=kin, warm='velocities', seconds=.8, iterations=400, hard_to=True)
            queued += 1
            break
    if queued >= 2:
        break
if not queued:
    import sys
    sys.path.insert(0, '/lab')
    from stackplan import stackplan
    p = stackplan(False)
    seed = previous(3, 0, 'best')
    # Redistribute the initial hand forces toward a symmetric grasp while retaining the optimized feet and crate controls.
    for hand in ('right_ee', 'left_ee'):
        w = np.array(seed['rob_Ws']['robot'][hand], copy=True)
        w[-20:] *= .25
        seed['rob_Ws']['robot'][hand] = w
    submit(p, kso=old, to=seed, seconds=1., presolve=0, iterations=400, hard_to=True)
    print('Queued reduced grasp-force seed for the 14-mode plan', flush=True)