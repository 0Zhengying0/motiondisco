from lab import *
import inspect
print(inspect.getsource(walk))
for steps in (6, 8):
    p = get_initial_mode()
    append_mode(p, left_ee=(9,1), right_ee=(11,1))
    append_mode(p, yellow_box=())
    walk(p, steps)
    append_mode(p, yellow_box=(6,2,1))
    submit(p)
    print('Submitted', steps, 'steps,', len(p['yellow_box']), 'modes')