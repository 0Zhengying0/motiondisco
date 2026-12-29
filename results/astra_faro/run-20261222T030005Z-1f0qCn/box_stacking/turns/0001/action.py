from lab import *
import inspect
print(inspect.getsource(append_mode))
print(inspect.getsource(submit))
for left,right in [(9,11),(11,9)]:
    p=get_initial_mode()
    append_mode(p,left_ee=(left,1),right_ee=(right,1))
    append_mode(p,green_box=())
    append_mode(p,green_box=(6,14,1))
    append_mode(p,left_ee=(),right_ee=())
    submit(p)
print(type(task),str(task)[:2500])