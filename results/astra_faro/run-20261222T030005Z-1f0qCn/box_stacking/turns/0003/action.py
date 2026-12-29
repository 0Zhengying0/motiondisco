from lab import *
import numpy as np
import inspect, to_eval
kin = previous(1,1,'ik')
def seed(rows):
    return {group: {name: np.asarray(xs)[rows].copy() for name, xs in kin[group].items()} for group in ('robot_xs','obj_xs')}
p = get_initial_mode()
append_mode(p, left_ee=(11,1), right_ee=(9,1), green_box=())
append_mode(p, left_ee=(), right_ee=(), green_box=(6,14,1))
submit(p, kso=seed([0,2,3]), warm='contacts', seconds=1.6, iterations=400)
p = get_initial_mode()
append_mode(p, left_ee=(11,1), right_ee=(9,1))
append_mode(p, green_box=())
append_mode(p, left_ee=(), right_ee=(), green_box=(6,14,1))
submit(p, kso=seed([0,1,2,3]), warm='contacts', seconds=1.6, iterations=350)
for name, xs in kin['robot_xs'].items():
    print(name, np.round(np.asarray(xs)[:,:7],3))
print(inspect.getsource(to_eval._solve_problem)[:9000])