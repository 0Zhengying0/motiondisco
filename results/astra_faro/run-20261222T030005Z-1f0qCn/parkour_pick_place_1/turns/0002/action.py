from lab import *
import json
from pathlib import Path
kin=previous(1)
for key in ('robot_xs','obj_xs'):
    for name,x in kin[key].items():
        print(name, np.round(np.asarray(x)[:,:3],2).tolist())

def make(brace):
    p=get_initial_mode()
    def a(**kw): append_mode(p,**kw)
    a(left_ee=(15,1),right_ee=(17,1))
    a(white_box=())
    walk(p,2)
    a(white_box=(6,2,1))
    a(left_ee=(),right_ee=())
    if brace: a(left_ee=(2,1))
    a(right_sole=())
    a(right_sole=(2,1))
    a(left_sole=())
    a(left_sole=(2,1))
    if brace: a(left_ee=())
    a(left_ee=(15,1),right_ee=(17,1))
    a(white_box=())
    a(right_sole=())
    a(right_sole=(1,1))
    a(left_sole=())
    a(left_sole=(1,1))
    walk(p,2)
    a(white_box=(6,8,1))
    return p
for brace in (False,True):
    p=make(brace)
    Path(f'/lab/staged{int(brace)}.json').write_text(json.dumps(p))
    submit(p)
