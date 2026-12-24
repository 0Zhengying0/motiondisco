"""Fast orchestration tests on synthetic records, without a model or cluster."""
import json
import os
from pathlib import Path
import shutil
import tempfile
import time
import unittest
from unittest.mock import patch

import client
import summary


class TraceTest(unittest.TestCase):
    def test_usage_and_public_fields(self):
        def fake_run(args, cwd, out, timeout, *, prompt):
            out.with_suffix(".stderr").touch()
            out.with_suffix(".time.json").write_text("{}")
            out.write_text('\n'.join(map(json.dumps, [
                dict(type="item.completed", item=dict(type="reasoning", text="public", other="omit")),
                dict(type="turn.completed", usage=dict(input_tokens=42, output_tokens=7))])))
            Path(args[args.index("--output-last-message")+1]).write_text(
                json.dumps(dict(strategy="test", note="note", code="print(1)")))
            return dict(exit=0)
        with tempfile.TemporaryDirectory() as d, patch.object(client, "run", fake_run):
            root = Path(d)
            answer, model = client.ask(root, root, "test", 30)
            self.assertEqual(answer["note"], "note")
            self.assertEqual(model["usage"][0]["input_tokens"], 42)
            self.assertEqual(model["summaries"], ["public"])
            self.assertNotIn("omit", (root/"events.jsonl").read_text())

    def test_first_success_and_missing_scenes(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            out = root / "banana_real"
            (out / "turns").mkdir(parents=True)
            (root / "source").mkdir()
            shutil.copyfile(Path(__file__).parents[1] / "qwen_campaign.tsv", root / "source/qwen_campaign.tsv")
            env = dict(ASTRA_DIR=str(out), ASTRA_SCRATCH=d, ASTRA_START=str(time.time()-60),
                       SHINKA_LOCOMANIP_SCENE="motiondisco.banana_real", SLURM_CPUS_PER_TASK="8",
                       MOTIONDISCO_JOB_ID="123_0", SLURM_JOB_END_TIME=str(time.time()+600))
            with patch.dict(os.environ, env):
                import runner
                def action(folder, code, gpu):
                    target = folder/"0000"
                    target.mkdir()
                    return "test", [target]
                def gate(target):
                    accepted = target.parent.name == "0002"
                    rec = dict(accepted=accepted)
                    client.dump(target/"report.json", rec)
                    for name in ("plan.json", "ik_run.pkl", "to_run.pkl"):
                        (target/name).touch()
                    return rec
                with patch.object(runner, "ask", return_value=(
                        dict(strategy="test", note="note", code="print(1)"),
                        dict(seconds=.25, usage=[dict(input_tokens=4)]))), \
                        patch.object(runner, "execute", action), patch.object(runner, "certify", gate), \
                        patch.object(runner, "prepare", return_value=({}, False)), patch.object(runner, "run"):
                    self.assertEqual(runner.experiment(), 0)
            summary.summarize(root, "123", {"123_0": dict(ElapsedRaw=360, AllocTRES="cpu=8,billing=4")})
            rows = json.loads((root / "summary.json").read_text())
            self.assertEqual(len(rows), 8)
            self.assertEqual(rows[0]["first_calls"], 2)
            self.assertEqual(rows[0]["input_tokens"], 8)
            self.assertEqual(rows[0]["total_billing_unit_hours"], .4)
            self.assertGreaterEqual(rows[0]["first_success_s"], 60)
            self.assertTrue((out / "solution" / "report.json").is_file())
            self.assertTrue(all(r["first_calls"] is None for r in rows[1:]))


if __name__ == "__main__":
    unittest.main()
