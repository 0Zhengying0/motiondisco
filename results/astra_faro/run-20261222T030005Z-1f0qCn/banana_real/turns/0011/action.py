import inspect, pickle, sys, traceback
from copy import deepcopy
from pathlib import Path
import numpy as np
import to_eval as ev
import to_segments as ts
from lab import previous, submit, hard
sys.path.insert(0,'/lab')
from stackplan import stackplan
p = stackplan(False)
ik = previous(3,0,'ik')
base = previous(3,0,'best')
seed = deepcopy(base)
cut = 10
node = 20*cut
rid = hard.robot_id
robot = hard.scene.robots[rid]
print('Segment construction',inspect.getsource(ev._segment_task),flush=True)
print('Native goal usage',[s.strip() for s in inspect.getsource(ev._solve_segmented).splitlines() if 'goal' in s or '_segment_task' in s],flush=True)
print('Seed arrays',{k:({n:np.shape(a) for n,a in v.items()} if isinstance(v,dict) else np.shape(v)) for k,v in base.items() if k in ('robot_xs','obj_xs','step_ts')},flush=True)
def suffix(v):
    if isinstance(v,dict): return {k:suffix(a) for k,a in v.items()}
    return np.asarray(v)[node:].copy()
def overlay(old,new):
    if isinstance(old,dict) and isinstance(new,dict):
        return {k:overlay(v,new[k]) if k in new else v for k,v in old.items()}
    if isinstance(old,(np.ndarray,list,tuple)) and isinstance(new,(np.ndarray,list,tuple)):
        a,b = np.asarray(old),np.asarray(new)
        if a.ndim and a.shape[0] in (280,281) and b.shape == a[node:].shape:
            out = a.copy()
            out[node:] = b
            return out
    return old
try:
    boundary = {g:{k:np.asarray(v)[node:node+1].copy() for k,v in base[g].items()} for g in ('robot_xs','obj_xs')}
    start = ts.start_from_results(boundary,rid,robot.nq)
    # Use the segment helper to set the initial state, while retaining every native goal field from the full task.
    seg = ev._segment_task(hard,start,None)
    from dataclasses import fields, replace
    keep = {f.name:getattr(hard,f.name) for f in fields(hard) if 'goal' in f.name}
    seg = replace(seg,**keep)
    print('Retained goal fields',list(keep),'segment task fields',[f.name for f in fields(seg)],flush=True)
    plan = {k:v[cut:] for k,v in p.items()}
    prob = ev._build_problem(seg,plan,nodes_per_mode=20,time_per_mode=1.0,presolve=0,name_suffix='_suffix11')
    old_x,old_u = ts.warm_start_dicts(base)
    guess = (suffix(old_x),suffix(old_u))
    ts.inject_start(guess[0],start,rid)
    result = ev._solve_problem(prob,guess=guess,max_iters=160)
    chosen = result.best if result.status != 0 and result.best is not None and result.best_prim < result.max_violation else result.results
    gap = max(float(np.max(np.abs(np.asarray(chosen[g][k])[0]-np.asarray(a)[node]))) for g in ('robot_xs','obj_xs') for k,a in base[g].items())
    print('Suffix status, best, final, junction',result.status,result.best_prim,result.max_violation,gap,flush=True)
    if gap < .05 and np.all(np.isfinite(chosen['robot_xs'][rid])) and min(result.best_prim,result.max_violation)<1.0:
        seed = overlay(base,chosen)
        print('Using refined suffix',flush=True)
except Exception:
    traceback.print_exc()
with Path('/lab/suffix11.pkl').open('wb') as f: pickle.dump(seed,f)
# Reduce terminal posture cost so the optimizer can change joint angles to unload the wrists.
submit(p,kso=ik,to=seed,seconds=1.0,presolve=0,iterations=360,weights={'state_cost_We':0.03,'state_cost_W':0.25},hard_to=True)