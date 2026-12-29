from lab import *
import inspect, json, pickle
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
import route_reuse
p={k:[tuple(v) for v in rows] for k,rows in json.loads(Path('/lab/t5_steps.json').read_text()).items()}
kin=previous(5,1,'ik'); tr=previous(5,1,'to'); n=len(p['white_box'])
print('TO guess reader',inspect.getsource(route_reuse.to_guess)[:8500])
def describe(d,prefix=''):
    if isinstance(d,dict):
        for k,v in d.items(): describe(v,prefix+'/'+str(k))
    else: print(prefix, getattr(d,'shape',type(d).__name__))
describe(tr)
r=np.asarray(kin['robot_xs'][task.robot_id]); b=np.asarray(kin['obj_xs']['white_box'])
for i in range(5,16): print(i,p['white_box'][i],np.round(r[i,:7],3),np.round(b[i,:7],3))
# Locate physical pose arrays, including longer state vectors when available.
def poses(d,kind,name):
    choices=[]
    def visit(x,path):
        if isinstance(x,dict):
            for k,v in x.items(): visit(v,path+[str(k).lower()])
        elif isinstance(x,(list,np.ndarray,tuple)):
            a=np.asarray(x); label='/'.join(path)
            if a.ndim==2 and a.shape[0]>=n and a.shape[1]>=7 and (name.lower() in label or kind in label) and not any(w in label for w in ['ctrl','force','accel','torque']):
                if np.isfinite(a[:,:7]).all() and np.max(np.abs(np.linalg.norm(a[:,3:7],axis=1)-1))<.035:
                    choices.append((path,a))
    visit(d,[]); return choices
rs=poses(tr,'robot',task.robot_id); bs=poses(tr,'obj','white_box')
def at(a,i): return a[int(round(i*(len(a)-1)/n))]
r9=at(rs[0][1],9) if rs else r[9]; b9=at(bs[0][1],9) if bs else b[9]
hip=r9[:3]+Rotation.from_quat(r9[3:7]).apply([0,-.10,-.10]); delta=b9[:2]-hip[:2]
# Slide across the width of the tabletop. Leave room at its edge for the entire rotated footprint.
sign=1 if delta[1]>=0 else -1
shift=np.array([0., sign*.18]); print('landing hip estimate',hip,'box',b9[:3], 'shift',shift)
first=next(i for i,c in enumerate(p['white_box']) if c==(6,2,1)); lift=next(i for i in range(first,n) if p['white_box'][i]==()); second=next(i for i in range(lift,n) if p['white_box'][i]==(6,2,1)); print('park/lift/repark',first,lift,second)
def move(a):
    out=np.asarray(a,dtype=float).copy(); t=np.linspace(0,n,len(a)); alpha=np.interp(t,[0,2,first,lift,second,n],[0,0,1,1,0,0]); out[:,:2]+=alpha[:,None]*shift; out[:,1]=np.where(alpha==1,np.clip(out[:,1],-.49,.49),out[:,1]); return out
kin['obj_xs']['white_box']=move(b)
# Preserve the original dictionary keys even when FARO uses a nested state bundle.
def replace(d,path,val):
    for key in path[:-1]: d=d[next(k for k in d if str(k).lower()==key)]
    d[next(k for k in d if str(k).lower()==path[-1])]=val
for path,a in bs: replace(tr,path,move(a)); print('shifted TO array',path)
Path('/lab/t6_clearance.pkl').write_bytes(pickle.dumps(kin))
submit(p,kso=kin,to=tr if bs else None,warm='pose',iterations=360)
import to_eval
print(inspect.getsource(to_eval._build_problem)[:9000])