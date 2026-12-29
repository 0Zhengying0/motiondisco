from lab import *
from pathlib import Path
src = '''from lab import get_initial_mode, append_mode

def stackplan(rail=False):
    p = get_initial_mode()
    def mode(**kw):
        append_mode(p, **kw)
    mode(left_ee=(15,1), right_ee=(17,1))
    mode(crate=())
    mode(crate=(6,2,1))
    mode(left_ee=(), right_ee=())
    if rail:
        mode(left_ee=(2,1))
    for foot in ['right_sole', 'left_sole']:
        mode(**{foot:()})
        mode(**{foot:(2,1)})
    if rail:
        mode(left_ee=())
    for foot in ['right_sole', 'left_sole']:
        mode(**{foot:()})
        mode(**{foot:(14,1)})
    mode(left_ee=(9,1), right_ee=(11,1))
    return p
'''
Path('/lab/stackplan.py').write_text(src)
exec(src)
submit(stackplan(True), seconds=1.2)
submit(stackplan(False), seconds=1.0)
import inspect
print(inspect.getsource(probe), inspect.getsource(previous), flush=True)
print('lab files', [f.name for f in Path('/lab').iterdir()][:80])