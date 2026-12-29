from lab import *
import inspect
print(inspect.getsource(walk), inspect.getsource(append_mode), inspect.getsource(submit))
for sliding in [True, False]:
    p=get_initial_mode()
    walk(p,2)
    append_mode(p,left_ee=(27,1),right_ee=(29,1))
    if sliding:
        append_mode(p,white_box=(6,1,2))
    append_mode(p,white_box=())
    append_mode(p)
    append_mode(p,white_box=(6,2,1))
    submit(p)
print('submitted')