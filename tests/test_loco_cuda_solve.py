"""Opt-in native G1 solve. Run under scripts/with_faro_solver.sh on a GPU."""
import ctypes
from dataclasses import replace
import os
import shlex
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest


pytestmark = pytest.mark.skipif(
    os.environ.get("MOTIONDISCO_SOLVER_DEVICE") != "cuda",
    reason="requires the FARO CUDA launcher and a visible GPU",
)


def test_packed_cuda_linear_algebra(tmp_path):
    prefix = Path(sys.prefix)
    binary = tmp_path / "faro-cuda-check"
    source = Path(__file__).parent / "native" / "faro_cuda.cpp"
    compiler = shlex.split(os.environ.get("CXX", "c++"))
    subprocess.run([*compiler, "-std=c++17", "-O1", f"-I{prefix}/include",
                    f"-I{prefix}/include/eigen3", str(source), f"-L{prefix}/lib",
                    "-lblasfeo", "-ldl", "-o", str(binary)], check=True)
    subprocess.run([str(binary)], check=True)


def test_g1_cuda_kso_and_to(tmp_path, monkeypatch):
    example = Path(__file__).resolve().parents[1] / "examples" / "loco_manipulation"
    monkeypatch.syspath_prepend(str(example))
    monkeypatch.chdir(tmp_path)
    from _task_loader import channel_name, load_task
    from faro.search.goal import PositionTarget, TerminalGoal
    import ik_eval
    import to_eval

    count = ctypes.CDLL(None).motiondisco_cuda_calls
    count.restype = ctypes.c_ulonglong
    task = load_task("example_scene", "default")
    initial = task.resolved_state
    target = initial.robots[task.robot_id].q[:3] + [0.0, 0.0, -0.02]
    goal = TerminalGoal(kso="hard", to="hard", robots={task.robot_id: PositionTarget(target)})
    task = replace(task, terminal_goal=goal)
    schedule = {key: [contact, contact] for key, contact in initial.contact_mode.items()}
    plan = {channel_name(key): modes for key, modes in schedule.items()}

    kso = ik_eval._make_kso_task(task, goal, num_modes=2)
    before = count()
    assert ik_eval._solve_kso(kso, schedule, None) is not False
    assert count() > before
    assert kso.get_performance_metrics()["max_violation"] <= ik_eval._FEASIBILITY_TOL

    problem = to_eval._build_problem(task, plan, nodes_per_mode=2, time_per_mode=0.4)
    before = count()
    trajectory = to_eval._solve_problem(problem, max_iters=30)
    assert count() > before
    assert trajectory.status == 0
    assert trajectory.best_prim < to_eval.TO_FEASIBILITY_TOL
    assert to_eval.goal_check(task, trajectory.results)["met"]
    states = trajectory.results["robot_xs"][task.robot_id]
    assert np.isfinite(states).all()
    np.testing.assert_allclose(states[0], initial.robots[task.robot_id].x, atol=1e-8)
