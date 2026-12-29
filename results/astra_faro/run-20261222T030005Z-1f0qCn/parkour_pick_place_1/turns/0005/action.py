from lab import *
import json, pickle
from pathlib import Path
p={k:[tuple(v) for v in rows] for k,rows in json.loads(Path('/lab/t4_unbraced.json').read_text()).items()}
s=previous(4,0)
submit(p,kso=s)
old=previous(3,1)
keys=('robot_xs','obj_xs')
for i in range(len(p['left_sole'])):
    print(i,*(p[k][i] for k in ('left_sole','right_sole','left_ee','white_box')),np.round(s['robot_xs'][task.robot_id][i,:3],2))
# Insert the steps immediately before the existing right-foot descent.
j=next(i for i in range(1,len(p['right_sole'])) if p['right_sole'][i-1]==(2,1) and p['right_sole'][i]==() and p['right_sole'][i+1]==(1,1))
q={}
for k,rows in p.items():
    mid=[rows[j-1]]*4
    if k=='right_sole': mid=[(),(2,1),(2,1),(2,1)]
    if k=='left_sole': mid=[(2,1),(2,1),(),(2,1)]
    q[k]=rows[:j]+mid+rows[j:]
u={k:{} for k in keys}
for k in keys:
    for name,x in s[k].items():
        x=np.asarray(x); tail=np.asarray(old[k][name])[j+1:].copy(); assert len(tail)==len(x)-j
        start=x[j-1].copy(); end=tail[0].copy()
        if np.dot(start[3:7],end[3:7])<0: end[3:7]*=-1
        mid=np.linspace(start,end,4); mid[:,3:7]/=np.linalg.norm(mid[:,3:7],axis=1)[:,None]
        if k=='obj_xs':
            mid[:]=start
            last=next(i for i in range(j,len(p['white_box'])) if not p['white_box'][i]); tail[:last-j+1]=start
        u[k][name]=np.concatenate([x[:j],mid,tail])
Path('/lab/t5_steps.json').write_text(json.dumps(q)); Path('/lab/t5_steps.pkl').write_bytes(pickle.dumps(u))
submit(q,kso=u)
import inspect
print(inspect.getsource(probe)); print(inspect.getsource(optimize)[:4500])