from lab import *
import inspect, os
print(inspect.getsource(walk))
print(inspect.getsource(append_mode))
print(type(task), list(vars(task)) if hasattr(task,'__dict__') else '')
print('lab files',os.listdir('/lab'))
L=(15,1); R=(17,1); S=(2,1); B=(6,2,1); T=(6,8,1)
def plan(staged):
 p=get_initial_mode()
 def add(**kw): append_mode(p,**kw)
 add(left_ee=L,right_ee=R)
 add(white_box=())
 if staged:
  add(white_box=B)
  add(left_ee=(),right_ee=())
 add(right_sole=())
 add(right_sole=S)
 add(left_sole=())
 add(left_sole=S)
 if staged:
  add(left_ee=L,right_ee=R)
  add(white_box=())
 add(right_sole=())
 add(right_sole=S)
 add(left_sole=())
 add(left_sole=S)
 add(white_box=T)
 add(left_ee=(),right_ee=())
 return p
for staged in [True,False]: submit(plan(staged))
print(inspect.getsource(probe))