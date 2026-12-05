"""核对完整原题的范围拒绝、Lean 完成条件和公开题库走查。"""

from io import BytesIO
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit

from agent_runtime import read_json, write_json
from mathoverflow_catalog import (
    discussion_lookup,
    load_api,
    mathoverflow_views,
    normalize_question,
    public_mathoverflow_discussion,
    same_title_math,
)
from open_lean import formalize_from_run, library_notes, render, source_digest, verify_open
from portfolio_run import run_portfolio, try_mathoverflow
from priority_search import source_queries
from test_mathoverflow import question, write_snapshot
from wowii_catalog import public_request

CANDIDATE = {
    "proposition": "∀ n : ℕ, n = 0",
    "imports": "Lean.Elab.Tactic.Omega",
    "proof": "  intro h\n  exact Nat.one_ne_zero (h 1)",
    "polarity": "disprove",
    "argument": "取 n=1。",
}
ORIGINAL = normalize_question(question(12, "<p>Is every natural number zero?</p>"), "number-theory")


class OpenLeanTests(unittest.TestCase):
    def test_render_locks_negation_of_complete_statement_and_rejects_top_level(self):
        result = render(CANDIDATE, [])
        self.assertIn("def Original : Prop := (\n  ∀ n : ℕ, n = 0\n)", result)
        self.assertIn("theorem result : ¬ Original := by", result)
        with self.assertRaises(ValueError):
            render({**CANDIDATE, "proposition": "True)\n#eval 1"}, [])
        with self.assertRaises(ValueError):
            render({**CANDIDATE, "proof": "  exact sorry"}, [])
        with self.assertRaises(ValueError):
            render({**CANDIDATE, "imports": "Untrusted.Extra"}, [])

    def test_rejected_original_never_reaches_compiler(self):
        with (
            TemporaryDirectory() as tmp,
            patch("open_lean.project_libraries", return_value=[]),
            patch("open_lean.repair") as compiler,
            patch(
                "open_lean.call_codex",
                side_effect=[CANDIDATE, {"verdict": "mismatch", "analysis": "缺一个条件"}],
            ),
        ):
            result = verify_open(
                Path(tmp),
                ORIGINAL,
                {"approach": "演示"},
                None,
                lean=Path("lean"),
                project=Path("project"),
                drafts=1,
            )
        compiler.assert_not_called()
        self.assertEqual(result["status"], "no_complete_proof")

    def test_crosspost_discussions_link_to_original_site(self):
        card = normalize_question(
            question(
                42, '<p>Cross-posted from <a href="https://math.stackexchange.com/q/88">MSE</a></p>'
            ),
            "combinatorics",
        )
        url = source_queries(card)["mathoverflow_crosspost_answers"]
        self.assertEqual(parse_qs(urlsplit(url).query)["site"], ["math"])
        other_order = normalize_question(
            question(
                42, '<p><a href="https://math.stackexchange.com/q/88">Cross-posted on MSE</a></p>'
            ),
            "combinatorics",
        )
        self.assertEqual(source_queries(other_order)["mathoverflow_crosspost_answers"], url)

        with (
            TemporaryDirectory() as tmp,
            patch(
                "mathoverflow_catalog.capture",
                side_effect=lambda folder, name, url: write_snapshot(
                    folder,
                    name,
                    url,
                    {
                        "items": [{"answer_id": 99, "body": "<p>Here is a proof.</p>"}],
                        "has_more": False,
                    },
                ),
            ),
        ):
            report = discussion_lookup(Path(tmp), card, "mathoverflow_crosspost_answers", url, 1)
        self.assertEqual(report["hits"][0]["url"], "https://math.stackexchange.com/a/99")

    def test_stack_exchange_rate_limit_obeys_retry_after(self):
        url = "https://api.stackexchange.com/2.3/questions"
        limited = HTTPError(url, 429, "limited", {"Retry-After": "5"}, None)
        result = (b'{"items": [], "has_more": false}', {"url": url})
        with (
            patch("mathoverflow_catalog._backoff_until", 0),
            patch("mathoverflow_catalog.monotonic", return_value=100),
            patch("mathoverflow_catalog.sleep") as wait,
            patch("mathoverflow_catalog.capture", side_effect=[limited, result]) as fetch,
        ):
            data, _ = load_api(None, "fixture.json", url)
        wait.assert_called_once_with(5)
        self.assertEqual(fetch.call_count, 2)
        self.assertEqual(data["items"], [])

    def test_public_html_fallback_sees_comments_and_keeps_hidden_comments_unclear(self):
        raw = b"""<h2 data-answercount="0"></h2>
        <div id="comments-12" data-post-id="12">
          <li class="comment" data-comment-id="123">
            <span class="comment-copy">Proof link.</span></li>
        </div>
        <div id="comments-link-12"><a class="js-show-link comments-link">More</a></div>"""

        def capture(folder, file, url):
            return write_snapshot(folder, file, url, raw)

        with (
            TemporaryDirectory() as tmp,
            patch("mathoverflow_catalog.capture", side_effect=capture),
        ):
            folder = Path(tmp)
            comments = public_mathoverflow_discussion(folder, ORIGINAL, "mathoverflow_comments", 1)
            answers = public_mathoverflow_discussion(folder, ORIGINAL, "mathoverflow_answers", 1)
        self.assertEqual(comments["status"], "partial_response")
        self.assertEqual(comments["hits"][0]["url"], ORIGINAL["original_url"] + "#comment123_12")
        self.assertEqual(answers["status"], "completed")
        self.assertEqual(answers["reported_hits"], 0)

    def test_title_lookup_checks_matching_thread_and_skips_related_titles(self):
        def capture(folder, name, url):
            if "/search/advanced" in url:
                items = [
                    {"title": ORIGINAL["title"], "question_id": 88},
                    {"title": ORIGINAL["title"] + " (modified)", "question_id": 77},
                ]
            elif "/88/answers" in url:
                items = [{"answer_id": 101, "body": "<p>Complete proof.</p>"}]
            else:
                self.assertIn("/88/comments", url)
                items = []
            return write_snapshot(folder, name, url, {"items": items, "has_more": False})

        with (
            TemporaryDirectory() as tmp,
            patch("mathoverflow_catalog.capture", side_effect=capture),
        ):
            result = same_title_math(Path(tmp), ORIGINAL, 1)
        self.assertEqual(result["status"], "completed")
        self.assertEqual(
            [hit["url"] for hit in result["hits"]], ["https://math.stackexchange.com/a/101"]
        )

    def test_authenticated_search_limits_access_to_public_repositories(self):
        with (
            patch("wowii_catalog._github_token", "mock-token"),
            patch("wowii_catalog._public_repositories", set()),
            patch(
                "wowii_catalog.urlopen",
                return_value=BytesIO(b'{"visibility":"private","private":true}'),
            ),
        ):
            with self.assertRaises(PermissionError):
                public_request("https://api.github.com/repos/example/private/commits/main")
            with self.assertRaises(ValueError):
                public_request("https://api.github.com/search/issues?q=keyword")
            search = public_request("https://api.github.com/search/issues?q=keyword+is:public")
            self.assertEqual(search.get_header("Authorization"), "Bearer mock-token")
            external = public_request("https://raw.githubusercontent.com/example/foo/main/a")
            self.assertIsNone(external.get_header("Authorization"))

    def test_selection_timeout_records_failure_and_leaves_the_portfolio_running(self):
        with (
            TemporaryDirectory() as tmp,
            patch("portfolio_run.select_case", side_effect=subprocess.TimeoutExpired("codex", 2)),
        ):
            trace = {"status": "no_candidate_cleared"}
            batch = {"number": 1}
            result = try_mathoverflow(Path(tmp), [ORIGINAL], "test", trace, batch, 2)
        self.assertFalse(result)
        self.assertEqual(batch["selection_error"], "选择模型超时")
        self.assertEqual(trace["mathoverflow_proofs"], [])

    def test_catalogue_reuse_keeps_audit_provenance_and_avoids_redownloading(self):
        with (
            TemporaryDirectory() as tmp,
            patch("portfolio_run.collect_portfolio") as fetch,
            patch("portfolio_run.next_pages", return_value=False),
        ):
            archive = Path(tmp) / "catalogue.json"
            write_json(
                archive,
                {
                    "filters": {"source": "mathoverflow", "field": None},
                    "observation": {"candidates": [{**ORIGINAL, "catalogue_decision": "known"}]},
                },
            )
            output = Path(tmp) / "new"
            output.mkdir()
            self.assertEqual(
                run_portfolio(output, "test", source="mathoverflow", catalogue_from=archive), 0
            )
            trace = read_json(output / "run.json")
        fetch.assert_not_called()
        self.assertEqual(trace["catalogue_from"], str(archive))
        self.assertEqual(trace["observation"]["candidates"][0]["id"], "mo:12")

    def test_timed_out_priority_review_keeps_the_candidate_unverified(self):
        card = {**ORIGINAL, "catalogue_decision": "candidate"}
        with (
            TemporaryDirectory() as tmp,
            patch("portfolio_run.collect_portfolio", return_value={"candidates": [card]}),
            patch("portfolio_run.scout", return_value={"ranked": [card["id"]]}),
            patch("portfolio_run.plan_queries", return_value={}),
            patch("portfolio_run.retrieve", return_value=[{"id": card["id"], "lookups": []}]),
            patch("portfolio_run.assess", side_effect=subprocess.TimeoutExpired("codex", 2)),
            patch("portfolio_run.next_pages", return_value=False),
            patch("portfolio_run.try_mathoverflow") as proof,
        ):
            output = Path(tmp)
            self.assertEqual(run_portfolio(output, "test", open_check=proof), 2)
            trace = read_json(output / "run.json")
        proof.assert_not_called()
        self.assertEqual(trace["phase"], "complete")
        verdict = trace["priority_review"][0]["decision"]["status"]
        self.assertEqual(verdict, "review_unavailable")

    def test_lean_source_digest_survives_git_newline_normalization(self):
        with TemporaryDirectory() as tmp:
            source = Path(tmp) / "Proof.lean"
            source.write_bytes(b"first\r\nsecond\r\n")
            original = source_digest(source)
            source.write_bytes(b"first\nsecond\n")
            self.assertEqual(source_digest(source), original)

    def test_mathlib_notes_keep_named_parameters(self):
        with TemporaryDirectory() as tmp:
            project = Path(tmp)
            sources = project / ".lake/packages/mathlib/Mathlib/RingTheory/PowerSeries"
            sources.mkdir(parents=True)
            (sources / "Basic.lean").write_text(
                "@[simp] theorem coeff_mk (n : Nat) : coeff (R := Rat) n p = n := by\n" "  rfl\n",
                encoding="utf-8",
            )
            self.assertIn("coeff (R := Rat) n p", library_notes(project, "形式幂级数"))
            self.assertFalse(library_notes(project, "有限群"))

    def test_formal_resume_uses_only_prior_cleared_originals_and_their_own_arguments(self):
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            source = directory / "run.json"
            proof = directory / "draft.json"
            write_json(proof, {"rounds": [{"candidate": {"argument": "原推导"}}]})
            write_json(
                source,
                {
                    "priority_review": [{"id": "mo:12", "decision": {"status": "no_exact_match"}}],
                    "observation": {"candidates": [ORIGINAL]},
                    "mathoverflow_proofs": [
                        {
                            "id": "mo:12",
                            "status": "no_complete_proof",
                            "file": proof.name,
                            "decision": {"approach": "比较"},
                        }
                    ],
                },
            )
            with (
                patch("open_lean.call_codex", return_value={"action": "mo:12", "analysis": "完整"}),
                patch(
                    "open_lean.verify_open", return_value={"status": "kernel_verified_general"}
                ) as verify,
            ):
                verified = formalize_from_run(
                    source, directory / "output", Path("lean"), Path("project"), "test"
                )
            self.assertEqual(verified["id"], "mo:12")
            self.assertEqual(verify.call_args.kwargs["seed"], "原推导")

    def test_complete_mode_scours_distinct_strata_and_continues_after_unproved_original(self):
        self.assertIn("tag-modular-arithmetic", list(mathoverflow_views("number-theory", True)))
        second = {
            **ORIGINAL,
            "id": "mo:13",
            "native_id": "mo-13",
            "domains": ["analysis"],
            "attention": {"tier": "active"},
        }
        cards = [{**card, "catalogue_decision": "candidate"} for card in (ORIGINAL, second)]
        completed = {
            "status": "kernel_verified_general",
            "rounds": [],
            "theorem": "OpenProblem.result",
            "polarity": "disprove",
            "source_sha256": "hash",
        }

        def judge(cards, reports, model, **kwargs):
            for report in reports:
                report["decision"] = {"status": "no_exact_match"}

        def select(prompt, schema, model, **kwargs):
            if "ranked" in schema:
                return {"ranked": "mo:12,mo:13", "reason": "测试自动初筛"}
            return {
                "action": schema["action"]["enum"][0],
                "reason": "查新后选择",
                "approach": "构造反例",
            }

        with (
            TemporaryDirectory() as tmp,
            patch("portfolio_run.collect_portfolio", return_value={"candidates": cards}) as collect,
            patch("portfolio_run.plan_queries", return_value={}),
            patch(
                "portfolio_run.retrieve",
                side_effect=lambda _, cards, *args, **kwargs: [
                    {"id": card["id"], "lookups": []} for card in cards
                ],
            ),
            patch("portfolio_run.assess", side_effect=judge),
            patch("portfolio_run.call_codex", side_effect=select),
            patch("portfolio_run.attempt_proof") as model_only,
        ):

            def review(folder, card, decision, model):
                copy = (
                    completed
                    if card["id"] == "mo:13"
                    else {
                        "rounds": [],
                        "status": "no_complete_proof",
                    }
                )
                write_json(folder / "open-lean.json", copy)
                return copy

            output = Path(tmp)
            self.assertEqual(
                run_portfolio(
                    output,
                    "test",
                    source="mathoverflow",
                    batch_size=1,
                    lean=Path("lean"),
                    open_check=review,
                ),
                0,
            )
            trace = read_json(output / "run.json")
        model_only.assert_not_called()
        self.assertTrue(collect.call_args.kwargs["topical"])
        self.assertEqual(len(trace["batches"]), 2)
        self.assertCountEqual(
            [tier for b in trace["batches"] for tier in b["strata"].values()],
            ["analysis/active", "number-theory/long-tail"],
        )
        self.assertEqual(trace["decision"]["action"], "mo:13")
        self.assertEqual(trace["verification"]["method"], "lean_kernel_and_independent_replay")


if __name__ == "__main__":
    unittest.main()
