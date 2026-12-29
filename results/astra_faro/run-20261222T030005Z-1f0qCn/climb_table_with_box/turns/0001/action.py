from lab import *
import inspect
print(inspect.getsource(probe)); print(inspect.getsource(submit)); print(inspect.getsource(walk))
def add(p, **x): append_mode(p,**x)
def start():
 p=get_initial_mode(); add(p,left_ee=(9,1),right_ee=(11,1)); add(p,white_box=()); return p
p=start(); walk(p,2); add(p,right_sole=()); add(p,right_sole=(2,1)); add(p,left_sole=()); add(p,left_sole=(2,1)); submit(p)
p=start(); walk(p,2); add(p,white_box=(6,2,1)); add(p,right_ee=()); add(p,right_ee=(2,1)); add(p,right_sole=()); add(p,right_sole=(2,1)); add(p,left_sole=()); add(p,left_sole=(2,1)); add(p,right_ee=()); add(p,right_ee=(11,1)); add(p,white_box=()); submit(p)