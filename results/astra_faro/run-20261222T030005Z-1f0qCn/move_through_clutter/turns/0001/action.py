from lab import *
import inspect
p = get_initial_mode()
walk(p, 8)
submit(p)
q = get_initial_mode()
for foot, face in [('right_sole',1),('left_sole',1),('right_sole',1),('left_sole',14),('right_sole',20),('left_sole',1),('right_sole',1),('left_sole',1),('right_sole',1)]:
    append_mode(q, **{foot: ()})
    append_mode(q, **{foot: (face,1)})
submit(q, seconds=1.2)
print(inspect.getsource(walk))
print(inspect.getsource(probe))
print(inspect.getsource(submit))