from lab import *
import inspect
print(inspect.getsource(append_mode), inspect.signature(probe), flush=True)
def climb():
    p = get_initial_mode()
    for foot, face in [('right_sole',14), ('left_sole',14), ('right_sole',2), ('left_sole',2)]:
        append_mode(p, **{foot:()})
        append_mode(p, **{foot:(face,1)})
    return p
hands = dict(left_ee=(9,1), right_ee=(11,1))
p = climb()
append_mode(p, left_sole=(), right_sole=())
append_mode(p, **hands)
submit(p, seconds=0.65)
p = climb()
append_mode(p, **hands)
append_mode(p, left_sole=(), right_sole=())
submit(p, seconds=0.8)
print(inspect.getsource(submit), flush=True)