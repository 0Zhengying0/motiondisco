import inspect, json, sys
from pathlib import Path
import numpy as np
from lab import previous, probe, submit
import to_eval, to_segments
sys.path.insert(0, '/lab')
base = {k:[tuple(x) for x in v] for k,v in json.loads(Path('/lab/climb8.json').read_text()).items()}
kin = previous(8,0,'ik')
def make(rows):
    p = {k:[] for k in base}
    for i,changes in rows:
        for k in p:
            p[k].append(changes.get(k, base[k][i]))
    idx = [0]+[i+1 for i,_ in rows]
    seed = {g:{k:np.asarray(x)[idx].copy() for k,x in kin[g].items()} for g in ('robot_xs','obj_xs')}
    return p,seed
both = {'left_ee':(2,1),'right_ee':(2,1)}
flight = dict(both,left_sole=(),right_sole=())
land = dict(both,left_sole=(2,1),right_sole=(2,1))
one = dict(both,left_sole=(),right_sole=(2,1))
start = [(i,{}) for i in range(7)]
end = [(i,{}) for i in range(10,16)]
variants = [start+[(7,flight),(8,one),(9,land)]+end, start+[(7,flight),(9,land)]+end, start+[(7,both),(8,flight),(9,one)]+end, start+[(7,flight),(8,dict(one,left_sole=(2,1),right_sole=())),(9,land)]+end]
queued = False
for j,rows in enumerate(variants):
    p,seed = make(rows)
    for guess in [seed,None]:
        ok,res,m,_ = probe(p,kso=guess)
        print('Vault',j,'seeded',guess is not None,'KSO',m['max_violation'],flush=True)
        if ok and m['max_violation']<=0.01:
            Path('/lab/vault10.json').write_text(json.dumps(p))
            submit(p,kso=res,warm='contacts',seconds=0.85,iterations=400,hard_to=True)
            queued = True
            break
    if queued: break
if not queued:
    from stackplan import stackplan
    p = stackplan(False)
    scales = {'state_cost_We':0.02,'state_cost_W':0.1,'time_scale_cost_W':0.3,'acc_cost_W':0.3}
    submit(p,kso=previous(3,0,'ik'),to=previous(3,0,'best'),iterations=350,weights=scales)
print('TO interfaces',[(k,str(inspect.signature(f))) for k,f in inspect.getmembers(to_eval,inspect.isfunction) if f.__module__==to_eval.__name__],flush=True)
print('Segment callers',[(str(f.name),[line.strip()[:160] for line in f.read_text().splitlines() if 'inject_start(' in line or 'start_from_results(' in line][:6]) for f in Path(to_eval.__file__).parent.glob('*.py') if 'inject_start(' in f.read_text() or 'start_from_results(' in f.read_text()],flush=True)
print('Solve implementation',inspect.getsource(to_eval._solve_problem)[:9000],flush=True)