import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from run_demo import (
    DEMO,
    ROOT,
    check_certificate,
    observe,
    replay_decision,
    run_search,
    validate_decision,
)


class AgentDemoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.observation = observe()

    def test_screen_records_why_prior_result_was_excluded(self):
        self.assertEqual(self.observation["selected"], "four-machine")
        rejected = next(
            item for item in self.observation["candidates"] if item["id"] == "wowii-422c"
        )
        self.assertEqual(rejected["status"], "prior_result")
        self.assertTrue(rejected["source"])

    def test_only_named_actions_and_nonempty_reasons_are_accepted(self):
        cases = [
            {"action": "run_shell", "reason": "未登记的操作"},
            {"action": "resume_28", "reason": "   "},
            {"action": "stop", "reason": "证据不足", "command": "extra"},
        ]
        for decision in cases:
            with self.subTest(decision=decision), self.assertRaises(ValueError):
                validate_decision(decision, self.observation)

    def test_replay_rejects_changed_observation(self):
        with TemporaryDirectory() as scratch:
            record = Path(scratch) / "record.json"
            record.write_text(
                json.dumps({"observation": {}, "decision": {"action": "stop", "reason": "结束"}}),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "历史记录不一致"):
                replay_decision(record, self.observation)

    def test_certificate_with_missing_branch_is_rejected(self):
        with TemporaryDirectory() as scratch:
            bad = Path(scratch) / "bad.json"
            cert = json.loads((ROOT / "compact-proof/certificate.json").read_bytes())
            cert["nodes"][0]["continue"].clear()
            bad.write_text(json.dumps(cert), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "未覆盖响应"):
                check_certificate(bad)

    def test_search_exit_zero_without_certificate_is_not_verified(self):
        with TemporaryDirectory() as scratch, patch("run_demo.subprocess.run"):
            trace = {"observation": self.observation}
            status = run_search("resume_28", Path(scratch), trace)
        self.assertEqual(status, "no_improvement")
        self.assertNotIn("certificate", trace)

    def test_cli_replay_runs_search_and_checks_both_verifiers(self):
        with TemporaryDirectory() as scratch:
            base = Path(scratch)
            record = base / "record.json"
            record.write_text(
                json.dumps(
                    {
                        "observation": self.observation,
                        "decision": {"action": "resume_27_28", "reason": "集成测试输入"},
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            output = base / "out"
            result = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(DEMO / "run_demo.py"),
                    "--replay",
                    str(record),
                    "--out",
                    str(output),
                ],
                cwd=ROOT,
                capture_output=True,
                encoding="utf-8",
                errors="replace",
                timeout=75,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            saved = json.loads((output / "run.json").read_text(encoding="utf-8"))
            self.assertEqual(saved["mode"], "replay")
            self.assertEqual(saved["status"], "verified")
            self.assertEqual(saved["certificate"]["ratio"], "289614394969/167161814774")
            self.assertEqual(saved["certificate"], check_certificate(output / "certificate.json"))


if __name__ == "__main__":
    unittest.main()
