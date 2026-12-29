from lab import *
from plans import braced
from pathlib import Path
import inspect, numpy as np, to_eval
p=braced()
kin=previous(3,0,'ik')
to=previous(3,0,'best')
submit(p,kso=kin,to=to,seconds=1.2,warm='contacts',iterations=500)
r=np.asarray(to['robot_xs']['robot']); b=np.asarray(to['obj_xs']['white_box']); t=np.asarray(to['t_scale']).reshape(-1,20)
print('mode, mean time scale, min, max',np.round(np.column_stack([np.arange(len(t)),t.mean(1),t.min(1),t.max(1)]),3).tolist())
for j in range(340,391,2):
 print('node',j,'base',r[j,:3].round(3),'box',b[j,:3].round(3),'relative',np.round(b[j,:3]-r[j,:3],3),'box quaternion',b[j,3:7].round(2))
print(inspect.getsource(to_eval._build_problem)[:9000]); print(inspect.getsource(to_eval._solve_problem)[:9000])
log=Path('/history/0003/0000/solver.log').read_text(errors='replace'); print('solver progress', '\n'.join([s[:240] for s in log.splitlines() if len(s)<800][-35:]))