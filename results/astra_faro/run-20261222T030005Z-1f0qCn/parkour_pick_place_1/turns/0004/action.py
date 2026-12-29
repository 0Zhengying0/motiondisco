from lab import *
import json, pickle
from pathlib import Path

def load_plan(path):
    return {k:[tuple(v) for v in rows] for k,rows in json.loads(Path(path).read_text()).items()}

park=load_plan('/lab/t3_parked.json')
base=previous(3,1)
keys=('robot_xs','obj_xs')
for j,label in enumerate(('unbraced','braced')):
    old=load_plan(f'/lab/staged{j}.json')
    donor=previous(2,j)
    def regrasp(plan):
        reached_top=False
        for i in range(len(plan['left_ee'])):
            if plan['left_sole'][i]==(2,1) and plan['right_sole'][i]==(2,1): reached_top=True
            if reached_top and plan['left_ee'][i]==(15,1): return i
        raise ValueError('missing tabletop regrasp')
    d=regrasp(old); t=regrasp(park)
    p={k:old[k][:d]+park[k][t:] for k in park}
    s={k:{} for k in keys}
    for k in keys:
        for name,x in donor[k].items():
            v=np.asarray(x); w=np.asarray(base[k][name]); arr=np.concatenate([v[:d],w[t:]],axis=0).copy()
            if k=='obj_xs':
                # Keep the second route's tabletop pose continuous through the entire parked interval.
                first=next(i for i,c in enumerate(p['white_box']) if c==(6,2,1))
                arr[first:d]=w[t]
            s[k][name]=arr
    print(label,'splice indices',d,t,'climb and regrasp:')
    for i in range(max(0,d-7),d+2): print(i,*(p[k][i] for k in ('left_sole','right_sole','left_ee')),np.round(s['robot_xs'][task.robot_id][i,:3],2),np.round(s['obj_xs']['white_box'][i,:3],2))
    Path(f'/lab/t4_{label}.json').write_text(json.dumps(p)); Path(f'/lab/t4_{label}.pkl').write_bytes(pickle.dumps(s))
    submit(p,kso=s,warm='pose')