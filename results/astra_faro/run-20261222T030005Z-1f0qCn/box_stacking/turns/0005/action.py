from lab import *
import inspect, pickle, traceback
from pathlib import Path
import numpy as np
import to_eval, route_reuse
p=get_initial_mode()
append_mode(p,left_ee=(11,1),right_ee=(9,1))
append_mode(p,green_box=())
append_mode(p,green_box=(6,14,1),left_ee=(),right_ee=())
kin=previous(3,1,'ik')
prior=previous(3,1,'best')
print(inspect.getsource(route_reuse.to_guess),flush=True)
print(inspect.getsource(to_eval._build_problem)[:9000],flush=True)
for i in [0,1]:
    import pinocchio as pin
    model=task.scene.robots['robot'].pin_model
    data=model.createData()
    feet=[model.getFrameId(s+'_sole') for s in ('left','right')]
    for row in [0,-1]:
        q=np.asarray(previous(4,i,'ik')['robot_xs']['robot'])[row,:model.nq]
        pin.framesForwardKinematics(model,data,q)
        print('step trial',i,'row',row,'sole xy',[data.oMf[f].translation[:2].round(3).tolist() for f in feet],flush=True)
script='''def coarse(nodes, seconds, seed, iters):
    prob=to_eval._build_problem(hard,p,nodes_per_mode=nodes,time_per_mode=seconds,presolve=0,weight_scale=None)
    guess=None
    if seed is not None:
        guess=route_reuse.to_guess(prob,(seed,([0,prob.num_modes],[0,prob.num_modes])))
    old=to_eval.TO_WARM_START
    try:
        to_eval.TO_WARM_START='contacts'
        sol=to_eval._solve_problem(prob,kso_results=kin,guess=guess,max_iters=iters,force_seed=True)
    finally:
        to_eval.TO_WARM_START=old
    print('coarse result',nodes,seconds,sol.status,sol.max_violation,sol.best_prim,flush=True)
    result=sol.best if sol.status and sol.best is not None and sol.best_prim<sol.max_violation else sol.results
    with open(f'/lab/coarse_{nodes}_{seconds}.pkl','wb') as f: pickle.dump(result,f)
    return result,sol.status,sol.max_violation
'''
Path('/lab/coarse.py').write_text(script)
exec(script)
queued=0
for seconds,source in [(1.6,prior),(2.0,None)]:
    try:
        candidate,status,error=coarse(5,seconds,source,160)
        if status==0 or error<0.15:
            submit(p,kso=kin,to=candidate,seconds=seconds,iterations=360)
            queued+=1
            break
        if queued==0:
            submit(p,kso=kin,to=candidate,seconds=seconds,iterations=240)
            queued+=1
        elif error<1.4:
            submit(p,kso=kin,to=candidate,seconds=seconds,iterations=240)
            queued+=1
    except Exception:
        traceback.print_exc()
if queued==0:
    submit(p,kso=kin,to=prior,seconds=2.2,iterations=240)
