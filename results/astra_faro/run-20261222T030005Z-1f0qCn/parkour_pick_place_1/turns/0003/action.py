from lab import *
import json, pickle, inspect, ik_eval
from pathlib import Path
print(inspect.getsource(ik_eval._solve_kso)[-7500:])
box=task.scene.objects['white_box']; print('BOX',str(box)[:4000]); print('FACES',str(getattr(box,'faces',None))[:3000])
old={k:[tuple(v) for v in rows] for k,rows in json.loads(Path('/lab/staged0.json').read_text()).items()}
kin=previous(2,0)
for i,(r,b) in enumerate(zip(kin['robot_xs'][task.robot_id],kin['obj_xs']['white_box'])): print(i,np.round(r[:7],2),np.round(b[:7],2))
append_mode(old,left_ee=(),right_ee=())
ks={k:{n:np.vstack([x,x[-1]]) for n,x in kin[k].items()} for k in ('robot_xs','obj_xs')}
def save(name,p,s):
    Path('/lab/t3_'+name+'.json').write_text(json.dumps(p)); Path('/lab/t3_'+name+'.pkl').write_bytes(pickle.dumps(s)); submit(p,kso=s)
save('released',old,ks)
p=get_initial_mode(); anchors=[]
def row(x,z,bx,bz,**kw):
    append_mode(p,**kw); anchors.append((x,z,bx,bz))
anchors.append((-1.7,.775,-1.3,.135))
# Each anchor is the pose at the beginning of the indicated contact interval.
row(-1.64,.52,-1.3,.135,left_ee=(15,1),right_ee=(17,1))
row(-1.64,.52,-1.3,.135,white_box=())
row(-1.60,.70,-1.23,.86,right_sole=())
row(-1.49,.72,-1.09,.92,right_sole=(1,1))
row(-1.45,.71,-1.03,.96,left_sole=())
row(-1.31,.72,-.92,.91,left_sole=(1,1))
row(-1.30,.72,-.89,.865,white_box=(6,2,1))
row(-1.30,.72,-.89,.865,left_ee=(),right_ee=())
row(-1.30,.70,-.89,.865,right_sole=())
row(-1.12,.86,-.89,.865,right_sole=(2,1))
row(-1.07,.88,-.89,.865,left_sole=())
row(-.83,1.43,-.89,.865,left_sole=(2,1))
# Move across the tabletop with the box, then park it at the far lip.
row(-.84,1.27,-.88,.865,left_ee=(15,1),right_ee=(17,1))
row(-.84,1.27,-.88,.865,white_box=())
row(-.78,1.37,-.52,1.17,white_box=(6,2,1))
anchors[-1]=(-.78,1.33,-.50,.865)
row(-.76,1.37,-.50,.865,left_ee=(),right_ee=())
row(-.74,1.43,-.50,.865,right_sole=())
row(-.37,.91,-.50,.865,right_sole=(1,1))
row(-.31,.88,-.50,.865,left_sole=())
row(-.12,.72,-.50,.865,left_sole=(1,1))
# Turn to face the box, collect it from the table, and turn forward while stepping.
row(-.08,.72,-.50,.865,left_ee=(15,1),right_ee=(17,1))
row(-.08,.72,-.50,.865,white_box=())
row(-.08,.72,-.47,.96,right_sole=())
row(.06,.73,-.11,1.03,right_sole=(1,1))
row(.10,.74,.03,1.04,left_sole=())
row(.24,.74,.45,1.06,left_sole=(1,1))
row(.28,.74,.64,1.10,right_sole=())
row(.48,.75,.86,1.26,right_sole=(1,1))
row(.50,.75,.89,1.29,left_sole=())
row(.68,.77,1.06,1.30,left_sole=(1,1))
row(.70,.788,1.10,1.265,white_box=(6,8,1))
row(.70,.788,1.10,1.265,left_ee=(),right_ee=())
# Use a consistent side approach on the second grasp, avoiding a crossed-arm grasp after turning.
for key,face in [('left_ee',17),('right_ee',15)]:
    for i in range(21,32): p[key][i]=(face,1)
q=np.asarray(task.resolved_state.robots[task.robot_id].q,float); A=np.array(anchors+[anchors[-1]])
r=np.tile(q,(len(A),1)); r[:,0]=A[:,0]; r[:,2]=A[:,1]; b=np.zeros((len(A),7)); b[:,0]=A[:,2]; b[:,2]=A[:,3]; b[:,6]=1
# Seed the turn during descent. Keep the second grasp uncrossed by turning the box with the robot.
yaws={17:0.2,18:1.55,19:1.75,20:3.0,21:3.14,22:3.14,23:3.14,24:2.1,25:1.9,26:1.0,27:.85,28:.25}
for i,t in yaws.items(): r[i,3:7]=[0,0,np.sin(t/2),np.cos(t/2)]
for i in range(23,len(b)):
    t=yaws.get(i,0)-np.pi; b[i,3:7]=[0,0,np.sin(t/2),np.cos(t/2)]; b[i,1]=.30*np.sin(t+np.pi)
s={'robot_xs':{task.robot_id:r},'obj_xs':{'white_box':b}}
save('parked',p,s)