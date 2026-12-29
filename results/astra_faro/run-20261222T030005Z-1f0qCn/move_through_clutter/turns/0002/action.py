from lab import *
import numpy as np, inspect, lab
old = previous(1, 1, stage='ik')
feet = [('right_sole',1),('left_sole',1),('right_sole',1),('left_sole',14),('right_sole',20),('left_sole',1),('right_sole',1),('left_sole',1),('right_sole',1)]
p = get_initial_mode()
stance = {'right_sole':(1,1),'left_sole':(1,1)}
for foot, face in feet:
    append_mode(p, **{**stance, foot:()})
    stance[foot] = (face,1)
append_mode(p, **stance)
seed = {}
for block in ['robot_xs','obj_xs']:
    seed[block] = {}
    for name, values in old[block].items():
        a = np.asarray(values, dtype=float)
        print(block, name, a.shape, flush=True)
        if a.shape[0] == 19:
            times = [0] + list(range(1,18,2)) + [18]
        else:
            times = np.array([0,1] + [2.5+2*i for i in range(8)] + [18,19]) * (len(a)-1)/19
        b = np.stack([np.interp(times, np.arange(len(a)), col) for col in a.T], axis=1)
        b[:,3:7] /= np.maximum(1e-12,np.linalg.norm(b[:,3:7],axis=1,keepdims=True))
        seed[block][name] = b
        if block == 'robot_xs': print('base xyz', np.round(b[:,:3],2), flush=True)
submit(p, kso=seed, warm='contacts', seconds=1.1, iterations=400)
print(inspect.getsource(lab.reference))
print(inspect.getsource(lab.optimize))
print('lab files', sorted(str(x) for x in Path('/lab').glob('*'))[:70])