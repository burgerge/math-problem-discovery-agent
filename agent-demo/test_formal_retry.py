import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from formal_retry import BEGIN, END, proof_body, repair
from portfolio_run import run_proof_replay


class FormalRetryTests(unittest.TestCase):
    def test_compile_error_is_sent_back_and_statement_stays_locked(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            template = root / "Test.lean"
            statement = "theorem target (n : Nat) : n = n := by\n"
            template.write_text(
                statement + BEGIN + "\n  exact False.elim n\n" + END + "\n", encoding="utf-8"
            )
            out = root / "run"
            diagnostic = "type mismatch: expression has type Nat but expected False"
            audit = "'target' does not depend on any axioms"
            with (
                patch(
                    "formal_retry.compile_lean", side_effect=[(False, diagnostic), (True, audit)]
                ),
                patch("formal_retry.call_codex", return_value={"proof": "  rfl"}) as agent,
            ):
                self.assertEqual(repair(template, out, root / "lean", [], "target", "test", 2), 0)
            self.assertIn(diagnostic, agent.call_args.args[0])
            report = json.loads((out / "formal-retry.json").read_bytes())
            self.assertEqual([x["accepted"] for x in report["rounds"]], [False, True])
            source = (out / report["rounds"][-1]["source"]).read_text(encoding="utf-8")
            self.assertEqual(source.splitlines()[0] + "\n", statement)
            self.assertEqual(source.splitlines()[1], "  rfl")

    def test_proof_slot_rejects_commands_and_placeholders(self):
        for candidate in ("  sorry", "  run_tac trivial", "  rfl\naxiom cheat : False"):
            with self.subTest(candidate=candidate), self.assertRaises(ValueError):
                proof_body(candidate)

    def test_general_replay_refuses_certificate_for_a_different_problem(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            previous, out = root / "previous", root / "new"
            (previous / "sources").mkdir(parents=True)
            out.mkdir()
            for name in ("conjectures.json", "definitions.json"):
                (previous / "sources" / name).write_text("{}", encoding="utf-8")
            (previous / "graph-certificate.json").write_text(
                '{"problem_id":"310","rule":"minimum_transmission"}', encoding="utf-8"
            )
            with patch("portfolio_run.attempt_proof") as model, patch("builtins.print"):
                self.assertEqual(
                    run_proof_replay(out, previous, None, 4, None, general_check=model), 1
                )
            model.assert_not_called()
            self.assertIn("第 343 题", (out / "run.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
