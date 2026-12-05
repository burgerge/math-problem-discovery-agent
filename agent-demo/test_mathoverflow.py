"""核对 MathOverflow 原题身份、查新来源与自动证明分支。"""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit

from github_priority import mathoverflow_commits, mathoverflow_gists
from mathoverflow_catalog import normalize_question
from portfolio_run import run_portfolio
from priority_search import assess, lookup, parse_lookup, source_queries
from research_pool import merge_cards, normalize_left


def question(number, body="<p>Prove that $a &lt; b$.</p>", **overrides):
    return {
        "answer_count": 0,
        "is_answered": False,
        "title": f"Original problem {number}",
        "body": body,
        "question_id": number,
        "score": 1,
        "view_count": 120,
        "creation_date": number,
        **overrides,
    }


def write_snapshot(directory, filename, url, value):
    raw = value if isinstance(value, bytes) else json.dumps(value).encode()
    (directory / filename).write_bytes(raw)
    return raw, {"url": url, "file": filename}


class MathOverflowTests(unittest.TestCase):
    def test_normalization_prefers_original_and_distinguishes_attention(self):
        archive = normalize_left(
            {"id": "mo-123", "title": "Mirror", "kind": "open", "lean": "partial formulation"},
            "number-theory",
        )
        row = normalize_question(
            question(123, '<p>Prove $a &lt; b$.</p><a href="https://example.org/p">paper</a>'),
            "combinatorics",
        )
        self.assertEqual(row["attention"]["tier"], "long-tail")
        self.assertIn("$a < b$", row["statement"])
        self.assertEqual(row["mathoverflow"]["reference_links"], ["https://example.org/p"])
        (merged,) = merge_cards([archive, row])
        self.assertEqual(merged["id"], "mo:123")
        self.assertEqual(merged["domains"], ["combinatorics", "number-theory"])
        self.assertEqual(merged["formal_statement"], "")
        self.assertIn(archive["url"], merged["source_urls"])
        self.assertIsNone(normalize_question(question(123, answer_count=1), "combinatorics"))
        self.assertIsNone(normalize_question(question(123, closed_date=1), "combinatorics"))
        self.assertEqual(
            normalize_question(question(123, score=5), "combinatorics")["attention"]["tier"],
            "active",
        )

    def test_github_exact_commit_loads_pinned_patch(self):
        sha = "a" * 40

        def capture(directory, name, url):
            if "/search/" in url:
                value = {
                    "total_count": 1,
                    "incomplete_results": False,
                    "items": [
                        {
                            "sha": sha,
                            "repository": {"full_name": "proofs/library"},
                            "commit": {"message": "Prove MO 123"},
                        }
                    ],
                }
            else:
                self.assertTrue(url.endswith(sha))
                value = {"files": [{"filename": "MO123.lean", "patch": "+theorem original"}]}
            return write_snapshot(directory, name, url, value)

        with TemporaryDirectory() as tmp, patch("github_priority.capture", side_effect=capture):
            card = normalize_question(question(123), "combinatorics")
            report = mathoverflow_commits(Path(tmp), card, index=1)
        self.assertEqual(report["status"], "completed")
        self.assertEqual(report["hits"][0]["artifact"], "source")
        self.assertIn("theorem original", report["hits"][0]["summary"])

    def test_gist_and_cross_catalogue_aliases_are_read_with_exact_ids(self):
        gist_id, version = "b" * 32, "c" * 40
        card = normalize_question(question(123, "<p>OEIS A007097 conjecture.</p>"), "number-theory")
        self.assertIn("left_to_solve_alias_a007097", source_queries(card))
        alias_payload = {
            "items": [
                {"id": "mo-123", "title": "Different listing", "solved": False},
                {"id": "oeis-a007097", "title": "Original sequence", "solved": True},
            ]
        }
        _, hits, _ = parse_lookup("left_to_solve_alias_a007097", json.dumps(alias_payload), card)
        self.assertEqual([hit["url"] for hit in hits], ["https://lefttosolve.com/p/oeis-a007097"])

        def capture(directory, name, url):
            if "/search?" in url:
                other_id = "a" * 32
                value = (
                    f'<title>Search · 123 · GitHub</title><div class="gist-snippet">'
                    f'<a href="/unrelated/{other_id}">Numeric coincidence 123</a></div>'
                    f'<div class="gist-snippet"><a href="/proofs/{gist_id}">'
                    "MathOverflow 123 proof</a></div>"
                ).encode()
            elif url.endswith(gist_id):
                value = f'<a href="/proofs/{gist_id}/raw/{version}/example.lean">Raw</a>'.encode()
            else:
                raw = f"/proofs/{gist_id}/raw/{version}/example.lean"
                self.assertEqual(url, "https://gist.githubusercontent.com" + raw)
                value = b"theorem checked"
            return write_snapshot(directory, name, url, value)

        with TemporaryDirectory() as tmp, patch("github_priority.capture", side_effect=capture):
            report = mathoverflow_gists(Path(tmp), card, index=1)
        self.assertEqual(report["status"], "completed")
        self.assertEqual((report["reported_hits"], report["inspected_hits"]), (2, 1))
        self.assertEqual(
            report["hits"][0]["url"], f"https://gist.github.com/proofs/{gist_id}/{version}"
        )

    def test_no_exact_match_does_not_clear_new_prior_art_link(self):
        card = normalize_question(question(123), "number-theory")
        row = {
            "id": card["id"],
            "lookups": [{"platform": "left_to_solve", "status": "completed", "hits": []}],
        }
        proof = "https://lefttosolve.com/p/oeis-a007097"
        with patch(
            "priority_search.call_codex",
            return_value={
                "case_1_verdict": "no_exact_match",
                "case_1_evidence": "none",
                "case_1_reason": f"输入外发现同题证明 [记录]({proof})。",
            },
        ):
            assess([card], [row], "test")
        self.assertEqual(row["decision"]["status"], "uncertain")
        self.assertEqual(row["decision"]["evidence"], proof)

    def test_left_to_solve_missing_mirror_is_not_a_network_error(self):
        url = "https://lefttosolve.com/api/problems/mo-123"
        card = normalize_question(question(123), "combinatorics")
        with patch("priority_search.capture", side_effect=HTTPError(url, 404, "missing", {}, None)):
            result = lookup(None, card, "left_to_solve", url, 1)
        self.assertEqual((result["status"], result["reported_hits"]), ("completed", 0))

    def test_live_entry_shape_uses_comments_pages_and_proof_revisions(self):
        checked_pages = []
        urls = []
        comment_link = "https://mathoverflow.net/questions/123#comment33_123"

        def capture(directory, name, url):
            urls.append(url)
            endpoint = urlsplit(url)
            if "/questions/no-answers" in endpoint.path:
                page = int(parse_qs(endpoint.query)["page"][0])
                checked_pages.append(page)
                value = {
                    "items": [question(123 if page == 1 else 124)],
                    "has_more": page == 1,
                }
            elif endpoint.netloc == "api.stackexchange.com":
                items = (
                    [{"body": "Here is a complete proof.", "comment_id": 33, "post_id": 123}]
                    if endpoint.path.endswith("/123/comments")
                    else []
                )
                value = {"items": items, "has_more": False}
            elif endpoint.netloc == "lefttosolve.com":
                raise HTTPError(url, 404, "no mirror", {}, None)
            elif endpoint.netloc == "api.github.com":
                value = {"items": [], "total_count": 0, "incomplete_results": False}
            elif endpoint.netloc == "gist.github.com":
                number = parse_qs(endpoint.query)["q"][0]
                value = f"<title>Search · {number} · GitHub</title>".encode()
            elif endpoint.netloc == "api.crossref.org":
                value = {"message": {"items": []}}
            elif endpoint.netloc == "data.palomar-registry.org":
                value = {"entries": []}
            elif endpoint.netloc == "export.arxiv.org":
                value = (
                    b'<feed xmlns="http://www.w3.org/2005/Atom" '
                    b'xmlns:o="http://a9.com/-/spec/opensearch/1.1/">'
                    b"<o:totalResults>0</o:totalResults></feed>"
                )
            else:
                raise AssertionError(url)
            return write_snapshot(directory, name, url, value)

        def review_or_plan(prompt, shape, model):
            if "topic_1_object" in shape:
                return {"topic_1_object": "integers", "topic_1_property": "inequality"}
            if comment_link in prompt:
                return {
                    "case_1_verdict": "solved_exact",
                    "case_1_evidence": comment_link,
                    "case_1_reason": "原帖评论已证",
                }
            return {
                "case_1_verdict": "no_exact_match",
                "case_1_evidence": "none",
                "case_1_reason": "本轮无同题证据",
            }

        sound = {"verdict": "sound", "analysis": "已覆盖", "required_fix": "none"}
        with (
            TemporaryDirectory() as tmp,
            patch("mathoverflow_catalog.capture", side_effect=capture),
            patch("priority_search.capture", side_effect=capture),
            patch("github_priority.capture", side_effect=capture),
            patch("portfolio_run.check_interval", return_value=lambda: None),
            patch("priority_search.call_codex", side_effect=review_or_plan),
            patch(
                "portfolio_run.call_codex",
                return_value={"action": "mo:124", "reason": "范围精确", "approach": "比较"},
            ),
            patch(
                "proof_cycle.call_codex",
                side_effect=[
                    {"argument": "草稿", "gap": "缺一个条件"},
                    {"verdict": "revise", "analysis": "有缺口", "required_fix": "验证边界"},
                    {"argument": "修订", "gap": "需独立审查"},
                    sound,
                    sound,
                ],
            ),
        ):
            out = Path(tmp)
            exit_code = run_portfolio(
                out,
                "test",
                "combinatorics",
                source="mathoverflow",
                batch_size=1,
                max_batches=2,
                proof_rounds=2,
            )
            result = json.loads((out / "run.json").read_bytes())
            proof = json.loads((out / "mo-124/proof-loop.json").read_bytes())
        self.assertEqual(exit_code, 0)
        self.assertEqual(set(checked_pages), {1, 2})
        self.assertEqual(result["batches"][0]["verdicts"], {"mo:123": "solved_exact"})
        self.assertEqual(result["status"], "model_review_passed")
        self.assertEqual(result["decision"]["action"], "mo:124")
        self.assertEqual(proof["accepted_round"], 2)
        self.assertTrue(any("/search/commits?" in url for url in urls))
        self.assertTrue(any("gist.github.com/search?" in url for url in urls))


if __name__ == "__main__":
    unittest.main()
