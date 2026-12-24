"""Offline checks for Banana plan generation, feedback and TO-only stopping."""
from importlib.util import module_from_spec, spec_from_file_location
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

import banana_search as banana
import client

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "examples/loco_manipulation"))
INITIAL = "1 1 0 0 6/1"
GOAL = "1 1 9 11 6/1"
SCENE = dict(scene=banana.SCENE,
             faces=dict(floor=[[1, 1, "floor"]], table=[[2, 1, "top"]],
                        banana=[[9, 2, "left"], [11, 4, "right"]], crate=[[19, 6, "bottom"]]),
             initial=dict(left_sole=[[1, 1]], right_sole=[[1, 1]], left_ee=[[]],
                          right_ee=[[]], crate=[[6, 1, 1]]),
             discrete_goal=dict(left_ee=[9, 1], right_ee=[11, 1]))


def proposal(*middle):
    return dict(modes=[INITIAL, *middle, GOAL], warm="pose", seconds=1.0)


class BananaTest(unittest.TestCase):
    def test_roundtrip_and_schedule_errors(self):
        rows = [INITIAL, "0 1 0 0 6/1", "2s 1 0 0 6/1", "0 1 0 0 6/1", GOAL]
        self.assertEqual(banana.signature(banana.parse(rows, SCENE)), "|".join(rows))
        for modes in ([GOAL, GOAL], [INITIAL, INITIAL], [INITIAL, "2 1 0 0 6/1", GOAL],
                      [INITIAL, "1 1 0 0 6/19", GOAL], [INITIAL, "0 0 0 0", GOAL]):
            with self.assertRaises(ValueError):
                banana.parse(modes, SCENE)

    def test_prior_and_batch_duplicates(self):
        prior = dict(plan=banana.parse([INITIAL, GOAL], SCENE), best_prim=0.54)
        search = banana.Search([prior])
        search.prompt(SCENE, 1, 600, [], [])
        candidate = proposal("0 1 0 0 6/1")
        with tempfile.TemporaryDirectory() as d:
            msg, queue = search.queue(Path(d), [proposal(), candidate, dict(candidate, seconds=2)])
            self.assertEqual(msg.count("Repeated"), 2)
            self.assertEqual(len(queue), 1)
            req = json.loads((queue[0] / "request.json").read_text())
            self.assertIs(req["hard_to"], True)
            self.assertNotIn("weights", req)

    def test_replan_then_stop_at_first_to(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            out = root / "banana_real"
            (out / "turns").mkdir(parents=True)
            env = dict(ASTRA_DIR=str(out), ASTRA_SCRATCH=d, ASTRA_START=str(time.time()-60),
                       SHINKA_LOCOMANIP_SCENE=banana.SCENE, SLURM_CPUS_PER_TASK="8",
                       MOTIONDISCO_JOB_ID="123_0", SLURM_JOB_END_TIME=str(time.time()+600))
            with patch.dict(os.environ, env):
                spec = spec_from_file_location("test_search_runner", Path(__file__).with_name("runner.py"))
                runner = module_from_spec(spec)
                spec.loader.exec_module(runner)
                for full in (False, True):
                    with self.subTest(full=full):
                        dest = out / str(full)
                        (dest / "turns").mkdir(parents=True)
                        calls, gates = [], []
                        def ask(scratch, folder, prompt, timeout, *, shape):
                            self.assertIs(shape, banana.SHAPE)
                            calls.append(prompt)
                            plans = [proposal(), proposal("0 1 0 0 6/1"), proposal("1 0 0 0 6/1")]
                            if len(calls) == 2:
                                plans = [plans[1], plans[2], proposal("1 1 9 0 6/1")]
                            self.assertLessEqual(len(calls), 2)
                            return dict(strategy="edit", note="note", plans=plans), dict(seconds=1, usage=[])
                        def gate(target):
                            gates.append(target)
                            passed = len(gates) == 3
                            report = dict(accepted=False, stage="KSO", kso=dict(passed=False, max_violation=.5))
                            if len(gates) >= 2:
                                report.update(accepted=full and passed, stage="verification" if passed else "TO",
                                              kso=dict(passed=True, max_violation=.005),
                                              to=dict(status=0 if passed else 1, passed=passed, outer_iters=100,
                                                      max_violation=.04 if passed else 9.2, best_prim=.04 if passed else 1.7))
                            if len(gates) == 2:
                                report["best_replay"] = dict(physical_failures=[])
                            client.dump(target / "report.json", report)
                            for filename in ("ik_run.pkl", "plan.json", "to_run.pkl"):
                                (target / filename).touch()
                            return report
                        with patch.object(runner, "ask", ask), patch.object(runner, "certify", gate), \
                                patch.object(runner, "prepare", return_value=(SCENE, False)), \
                                patch.object(runner, "OUT", dest), patch.object(runner, "HISTORY", dest / "turns"), \
                                patch.object(runner, "run"), patch.object(runner, "execute", side_effect=AssertionError):
                            self.assertEqual(runner.experiment(banana.Search([])), 0)
                        self.assertEqual(len(calls), 2)
                        self.assertIn('"final_max": 9.2', calls[1])
                        self.assertIn('"best_physics": "pass"', calls[1])
                        self.assertEqual([str(p.relative_to(dest / "turns")) for p in gates],
                                         ["0001/0000", "0001/0001", "0002/0001"])
                        self.assertEqual((dest / "to_solution").resolve(), gates[-1])
                        status = json.loads((dest / "status.json").read_text())
                        self.assertEqual(status["state"], "success" if full else "to_passed")
                        self.assertTrue((dest / "first_to.json").is_file())
                        self.assertEqual((dest / "first_success.json").exists(), full)
                        self.assertEqual((dest / "solution").exists(), full)


if __name__ == "__main__":
    unittest.main()
