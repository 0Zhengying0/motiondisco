import inspect, json, sys
from pathlib import Path
import numpy as np
import to_segments as ts
from lab import previous, probe, submit
sys.path.insert(0,'/lab')
from stackplan import stackplan
p = stackplan(False)
ik = previous(3,0,'ik')
base = previous(3,0,'best')
n = len(p['left_ee'])
m = len(base['step_ts']) // n
x,u = ts.warm_start_dicts(base)
print('Warm start conversion',inspect.getsource(ts.warm_start_dicts),flush=True)
print('Step duration vs supplied time scale',np.round(np.array([np.asarray(base['step_ts']).reshape(-1),np.asarray(u['t_scale']).reshape(-1)])[:,::m],4),flush=True)
print('Base position at each boundary',np.round(np.asarray(base['robot_xs']['robot'])[::m,:3],3),flush=True)
print('Last three modes',{k:v[-3:] for k,v in p.items()},flush=True)
submit(p,kso=ik,to=base,seconds=1.,presolve=0,iterations=360,hard_to=False)
# Insert a unilateral grasp immediately before the final two-handed grasp.
# Retain the old final mode twice in the numerical guess, using a stationary
# terminal pose in the second copy. The independent solver reoptimizes both.
def extend(v):
    if isinstance(v,dict): return {k:extend(a) for k,a in v.items()}
    if isinstance(v,(list,tuple,np.ndarray)):
        a=np.asarray(v)
        if a.ndim and a.shape[0] in (n*m,n*m+1):
            return np.concatenate((a,np.repeat(a[-1:],m,axis=0)),axis=0)
    return v
for free_hand in ('right_ee','left_ee'):
    q={k:[tuple(c) for c in contacts]+[tuple(contacts[-1])] for k,contacts in p.items()}
    q[free_hand][-2]=()
    guess={g:{k:np.concatenate((a,a[-1:]),axis=0) for k,raw in ik[g].items() for a in [np.asarray(raw)]} for g in ('robot_xs','obj_xs')}
    ok,res,metrics,_=probe(q,kso=guess)
    print('Delayed hand',free_hand,'KSO residual',metrics['max_violation'],flush=True)
    if not ok or metrics['max_violation']>.01: continue
    seed=extend(base)
    # Start the newly inserted one-hand interval with its released wrench zero.
    def clear_released(group):
        if not isinstance(group,dict): return
        for key,value in group.items():
            if key==free_hand and isinstance(value,np.ndarray) and value.ndim==2 and value.shape[0]==(n+1)*m:
                value[(n-1)*m:n*m]=0.
            elif isinstance(value,dict): clear_released(value)
    for key,value in seed.items():
        if 'wrench' in key: clear_released(value)
    Path('/lab/grasp12.json').write_text(json.dumps(q))
    submit(q,kso=res,to=seed,seconds=1.,presolve=0,iterations=380,hard_to=True)
    break