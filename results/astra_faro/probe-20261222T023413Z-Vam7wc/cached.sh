set -eu
repo=$PWD
out="$repo/results/astra_faro/probe-20261222T023413Z-Vam7wc"
source "$HOME/motiondisco-gpu-check.Qvdegz/env.sh"
export PYTHONPATH="$repo/scripts/astra_faro:$repo/scripts:$HOME/motiondisco-gpu-check.Qvdegz/application/lib/python3.12/site-packages:$PYTHONPATH"
export MOTIONDISCO_SOLVER_DEVICE=cpu MOTO_CXX_COMPILER="$HOME/motiondisco-gpu-check.Qvdegz/fast-cxx" SHINKA_TO_PHYSICAL_CHECK=0
cd "$WORKDIR"
tar -xzf "$repo/../vega-faro-runtime/g1-cache.tar.gz"
python -u - <<'PY'
from dataclasses import replace
from pathlib import Path
import pickle
import lab
import numpy as np
from faro.search.goal import TerminalGoal, PositionTarget
from verify_route_trajectory import verify
from gate import terminal
t=lab.task
assert t.scene.name=="example_scene"
r=t.resolved_state.robots[t.robot_id]
goal=TerminalGoal(kso="hard",to="hard",robots={t.robot_id:PositionTarget(r.q[:3]+[0.,0.,-.02])})
lab.task=lab.hard=replace(t,terminal_goal=goal,discrete_goal={})
plan=lab.get_initial_mode()
lab.append_mode(plan)
print("G1 TO test",plan)
a,info,p=lab.optimize(plan,None,warm="cold",seconds=.4,iterations=40)
print("TO",info.status,info.max_violation,a.cost,info.iterate)
path=Path("test.pkl")
path.write_bytes(pickle.dumps(dict(contact_mode_seq=plan,results=a.results)))
v=verify(lab.task,path)
print("physical",v["original_start"],v["physical_pass"],v["physical_failures"],terminal(lab.task,plan,a.results))
assert a.converged and info.max_violation<=.05 and v['original_start'] and v['physical_pass']
PY
