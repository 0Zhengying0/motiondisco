from lab import *
import inspect, os, numpy as np
from pathlib import Path
print(inspect.getsource(previous)); print(inspect.getsource(optimize)); print(inspect.getsource(submit))
for i in [0,1]:
 d=previous(1,i,'ik'); print('ik',i,list(d))
 for k in ['robot_xs','obj_xs']:
  for name,x in d[k].items(): print(name,np.asarray(x).shape,np.round(np.asarray(x)[:,:3],2).tolist())
 print(os.listdir('/history/0001/%04d'%i))
src='''from lab import *
L=(15,1); R=(17,1); S=(2,1); B=(6,2,1); T=(6,8,1)
def braced(vault=False):
 p=get_initial_mode()
 def add(**kw): append_mode(p,**kw)
 add(left_ee=L,right_ee=R)
 add(white_box=())
 add(white_box=B)
 add(left_ee=(),right_ee=())
 walk(p,2)
 add(left_ee=S,right_ee=S)
 add(right_sole=())
 if vault: add(left_sole=())
 add(right_sole=S)
 if not vault: add(left_sole=())
 add(left_sole=S)
 add(left_ee=(),right_ee=())
 add(left_ee=L,right_ee=R)
 add(white_box=())
 walk(p,2)
 add(white_box=T)
 add(left_ee=(),right_ee=())
 return p
'''
Path('/lab/plans.py').write_text(src); exec(src)
p=braced(); submit(p,seconds=1.2,warm='contacts')
print('candidate mode count',len(p['left_ee']))