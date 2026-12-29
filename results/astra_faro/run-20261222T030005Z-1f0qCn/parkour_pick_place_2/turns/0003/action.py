from lab import *
from plans import braced
from pathlib import Path
import numpy as np
import inspect, route_reuse
p = braced()
kin = previous(2, 0, 'ik')
to = previous(2, 0, 'best')
submit(p, kso=kin, to=to, seconds=1.2, warm='contacts', iterations=800)
print('TO blocks', {k:({n:np.shape(a) for n,a in v.items()} if isinstance(v,dict) else np.shape(v)) for k,v in to.items() if k in ('robot_xs','obj_xs','t_scale','rob_Ws','vdot_rob')})
print('resampling', inspect.getsource(route_reuse.to_guess))
folder = Path('/history/0002/0000')
print('prior convergence', (folder/'solver.log').read_text()[-2400:])
for m in range(len(p['white_box'])):
 print(m, *(p[ch][m] for ch in p), np.round(to['robot_xs']['robot'][20*m,:3],2), np.round(to['obj_xs']['white_box'][20*m,:3],2))