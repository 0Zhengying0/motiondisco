from pathlib import Path
src = '''import sys, pickle
from pathlib import Path
import numpy as np
import to_eval, route_reuse
from lab import hard, previous, submit
from stackplan import stackplan

p = stackplan(False)
n = len(p['left_sole'])
kin = previous(3, 0, 'ik')
seed = previous(3, 0, 'best')
for grid, limit in [(5, 280), (10, 200)]:
    try:
        prob = to_eval._build_problem(hard, p, nodes_per_mode=grid, time_per_mode=1.0, presolve=0)
        guess = route_reuse.to_guess(prob, (seed, ([0, n], [0, n])))
        sol = to_eval._solve_problem(prob, guess=guess, max_iters=limit)
        print('Refinement', grid, 'status', sol.status, 'final', sol.max_violation, 'best', sol.best_prim, 'iterations', sol.outer_iters, flush=True)
        chosen = sol.results if sol.status == 0 or sol.best is None or sol.max_violation <= sol.best_prim else sol.best
        if np.isfinite(sol.max_violation) and (sol.status == 0 or min(sol.max_violation, sol.best_prim) < 1.5):
            seed = chosen
            with open('/lab/refine7_' + str(grid) + '.pkl', 'wb') as f:
                pickle.dump(seed, f)
        if grid == 5 and sol.status != 0 and min(sol.max_violation, sol.best_prim) > 1.5:
            break
        del sol, prob, guess
    except Exception:
        import traceback
        traceback.print_exc()
        break
submit(p, kso=kin, to=seed, seconds=1.0, iterations=400)
'''
Path('/lab/refine7.py').write_text(src)
import sys
sys.path.insert(0, '/lab')
exec(compile(src, '/lab/refine7.py', 'exec'))