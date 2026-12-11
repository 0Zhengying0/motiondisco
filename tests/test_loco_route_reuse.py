"""Regression cases for contact-schedule alignment and an object used as a step."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples/loco_manipulation"))
from kso_warm_start import supported_load_path
from route_reuse import interp_states, mode_alignment


def test_crate_stays_anchored_after_it_is_placed():
    q0 = [0.4, 0, 0.15, 0, 0, 0, 1]
    seq = [(6, 1, 1), (), (), (6, 2, 1), (6, 2, 1)]
    stages = [(0,), (0, 1), (1, 2), (2, 3), (3, 4), (4,)]
    centres = {1: np.zeros(3), 2: np.array([1., 0, .73])}
    poses = supported_load_path(q0, .15, seq, stages, centres)
    np.testing.assert_allclose(poses[:2], np.tile(q0, (2, 1)))
    np.testing.assert_allclose(poses[3:, :3], np.tile([1, 0, .88], (3, 1)))
    assert .4 < poses[2, 0] < 1 and poses[2, 2] > (.15 + .88) / 2


def test_inserted_swing_maps_common_modes_monotonically():
    src = {"left": [(1, 1), (), (2, 1)], "right": [(1, 1)] * 3}
    dst = {"left": [(1, 1), (), (), (2, 1)], "right": [(1, 1), (1, 1), (), (1, 1)]}
    times, idx = mode_alignment(src, dst)
    assert (times[0], times[-1], idx[0], idx[-1]) == (0, 4, 0, 3)
    assert np.all(np.diff(times) > 0) and np.all(np.diff(idx) > 0)
    assert mode_alignment(src, {"left": [(5, 1)], "right": [(6, 1)]}) is None


def test_opposite_quaternion_signs_preserve_orientation():
    states = np.array([[0, 0, 0, 0, 0, 0, 1], [1, 0, 0, 0, 0, 0, -1]])
    x = interp_states(states, [0, .5, 1])
    np.testing.assert_allclose(x[:, 0], [0, .5, 1])
    np.testing.assert_allclose(x[:, 6], [1, 1, 1])


def test_completed_dynamics_can_use_a_physically_valid_soft_kso_parent(tmp_path, monkeypatch):
    import json
    import pickle
    from route_reuse import reference

    plan = {"left_sole": [(1, 1), (), (2, 1)]}
    for number, mode, native, finished, physical in (
            (0, "soft (hard target missed)", True, True, True),
            (1, "hard", False, True, None),
            (2, "hard", True, False, True)):
        folder = tmp_path / f"gen_{number}/results"
        folder.mkdir(parents=True)
        for stage in ("ik", "to"):
            with (folder / f"{stage}_run.pkl").open("wb") as file:
                pickle.dump({"results": number, "contact_mode_seq": plan}, file)
        metrics = {"public": {"ik_feasible": True, "kso_goal_mode": mode, "to_converged": native}}
        if finished:
            metrics["execution_time_mean"] = 1.
        (folder / "metrics.json").write_text(json.dumps(metrics))
        (folder / "extra.json").write_text(json.dumps({
            "contact_mode_seq": plan, "to_physical": {"pass": physical}}))
    monkeypatch.delenv("MOTIONDISCO_ROUTE_REFERENCE", raising=False)
    monkeypatch.setenv("MOTIONDISCO_COMPLETED_ROUTES", str(tmp_path))
    assert reference(plan, "ik")[0] == 1
    assert reference(plan, "to")[0] == 0
