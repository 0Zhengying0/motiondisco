from lab import *
import numpy as np
import inspect

def braced_climb():
    p = get_initial_mode()
    append_mode(p, left_ee=(9,1), right_ee=(11,1))
    append_mode(p, white_box=())
    walk(p, 2)
    append_mode(p, white_box=(6,2,1))
    append_mode(p, left_ee=(), right_ee=())
    append_mode(p, left_ee=(2,1), right_ee=(2,1))
    append_mode(p, right_sole=())
    append_mode(p, right_sole=(2,1))
    append_mode(p, left_sole=())
    append_mode(p, left_sole=(2,1))
    append_mode(p, left_ee=(), right_ee=())
    append_mode(p, left_ee=(9,1), right_ee=(11,1))
    append_mode(p, white_box=())
    return p

p = braced_climb()
seed = previous(1, 1, 'ik')
submit(p, kso=seed, seconds=1.35, iterations=550)
for stage in ['ik','to','best']:
    try:
        result = previous(1, 1, stage)
        print(stage, {k: ({n: np.shape(a) for n,a in v.items()} if isinstance(v,dict) else np.shape(v)) for k,v in result.items()})
        if stage == 'ik':
            for k in ['robot_xs','obj_xs']:
                for name, a in result[k].items():
                    print(name, np.round(np.asarray(a)[:,:3],3))
    except Exception as e:
        print(stage, repr(e))
print(inspect.getsource(optimize))