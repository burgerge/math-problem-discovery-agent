import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from graph_trial import solve
from lean_check import (
    DEGREE_LEMMA,
    THEOREM,
    TEMPLATE,
    inspect_axioms,
    render_lean,
    verify_with_lean,
)
from portfolio_run import run_proof_replay
from proof_cycle import attempt_proof
from wowii_catalog import DEGREE_TWO_TREE_RULE

CASE = {"id": "343", "statement": "检查树上的总支配数上界。"}
SEED = {"argument": "第一轮候选。", "gap": "缺少一般树的论证。"}
REVISED = {"argument": "修订后的论证。", "gap": "需独立审查"}
REJECTED = {"verdict": "revise", "analysis": "量词未覆盖", "required_fix": "处理所有非路径树"}
SOUND = {"verdict": "sound", "analysis": "逐项核对通过", "required_fix": "none"}
RULE_CASE = {"id": "343", "rule": DEGREE_TWO_TREE_RULE}


class ProofCycleTests(unittest.TestCase):
    def test_final_reviewer_rejection_is_sent_back_to_solver(self):
        replies = [SOUND, REJECTED, REVISED, SOUND, SOUND]
        with (
            TemporaryDirectory() as folder,
            patch("proof_cycle.try_proof") as generate,
            patch("proof_cycle.call_codex", side_effect=replies) as codex,
        ):
            out = Path(folder)
            result = attempt_proof(out, CASE, {}, {}, "test", 2, seed=SEED)
            self.assertEqual(json.loads((out / "proof-loop.json").read_bytes()), result)
        generate.assert_not_called()
        self.assertEqual(result["accepted_round"], 2)
        self.assertEqual(result["status"], "model_review_passed")
        self.assertIn(REJECTED["required_fix"], codex.call_args_list[2].args[0])
        self.assertNotIn(REJECTED["required_fix"], codex.call_args_list[4].args[0])

    def test_budget_returns_explicit_incomplete_status(self):
        with (
            TemporaryDirectory() as folder,
            patch("proof_cycle.try_proof", return_value=SEED),
            patch("proof_cycle.call_codex", return_value=REJECTED),
        ):
            result = attempt_proof(Path(folder), CASE, {}, {}, "test", 1)
        self.assertEqual(result["status"], "proof_budget_exhausted")
        self.assertNotIn("accepted_round", result)
        self.assertEqual(len(result["rounds"]), 1)

    def test_axiom_report_rejects_a_missing_theorem_and_unsupported_axiom(self):
        safe = f"'{THEOREM}' depends on axioms: [propext, Quot.sound]"
        self.assertEqual(inspect_axioms(safe, [THEOREM])[THEOREM], ["Quot.sound", "propext"])
        with self.assertRaisesRegex(ValueError, "全部定理"):
            inspect_axioms(safe, [THEOREM, "trees_0_checked"])
        with self.assertRaisesRegex(ValueError, "公理记录"):
            inspect_axioms(safe.replace("propext", "sorryAx"), [THEOREM])

    def test_renderer_rejects_bad_coverage(self):
        certificate = solve(RULE_CASE, 4, "")
        source, names = render_lean(certificate, TEMPLATE.read_text(encoding="utf-8"))
        self.assertIn("all check = true := by decide", source)
        self.assertEqual(names, [THEOREM, DEGREE_LEMMA, "trees_0_checked"])
        certificate["result"]["coverage"]["4"]["checked"] = 13
        with self.assertRaisesRegex(ValueError, "分阶数量"):
            render_lean(certificate, "")

    def test_replay_reads_only_original_inputs_and_runs_both_stages(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            original, out = root / "original", root / "out"
            (original / "sources").mkdir(parents=True)
            out.mkdir()
            (original / "sources/conjectures.json").write_text(
                json.dumps(
                    {
                        "conjecture": [
                            {"id": 343, "statement": CASE["statement"], "definitions": [31]}
                        ]
                    }
                ),
                encoding="utf-8",
            )
            (original / "sources/definitions.json").write_text(
                json.dumps({"definition": [{"id": 31, "def": "补图定义"}]}), encoding="utf-8"
            )
            (original / "graph-certificate.json").write_text(
                json.dumps({"problem_id": "343"}), encoding="utf-8"
            )
            (original / "run.json").write_text("这里有不应读入的旧证明", encoding="utf-8")
            with (
                patch(
                    "portfolio_run.verify_certificate",
                    return_value={"status": "no_counterexample_in_scope"},
                ),
                patch("proof_cycle.try_proof", return_value=REVISED) as writer,
                patch("proof_cycle.call_codex", side_effect=[SOUND, SOUND]),
                patch("lean_check.verify_with_lean", return_value={"status": "verified_finite"}),
            ):
                self.assertEqual(run_proof_replay(out, original, "test", 4, Path("lean")), 0)
            target = writer.call_args.args[0]
            self.assertEqual(set(target), {"id", "statement", "definitions"})
            run = json.loads((out / "run.json").read_bytes())
        self.assertEqual(run["mode"], "blind_proof_replay")
        self.assertEqual(run["proof_attempt"]["status"], "model_review_passed")
        self.assertEqual(run["lean"]["status"], "verified_finite")

    @unittest.skipUnless(os.getenv("RESEARCH_TEST_LEAN"), "设置 RESEARCH_TEST_LEAN 可实测 Lean")
    def test_real_kernel_rejects_tampered_witness(self):
        lean = Path(os.environ["RESEARCH_TEST_LEAN"]).resolve()
        with TemporaryDirectory() as folder:
            directory = Path(folder)
            archive = directory / "graph-certificate.json"
            archive.write_text(json.dumps(solve(RULE_CASE, 4, "")), encoding="utf-8")
            report = verify_with_lean(directory, lean, recheck=False)
            self.assertEqual(report["cases"], 2)
            from lean_check import render_witness

            def corrupt(graph):
                line = render_witness(graph)
                fields = line.rsplit(", [", maxsplit=2)
                return fields[0] + ", [], [" + fields[2]

            with patch("lean_check.render_witness", side_effect=corrupt):
                with self.assertRaisesRegex(ValueError, "Lean 核验失败"):
                    verify_with_lean(directory, lean, recheck=False)
            self.assertIn("error", (directory / "lean.log").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
