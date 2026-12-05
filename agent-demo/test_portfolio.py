from collections import Counter
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, urlparse
import unittest
from unittest.mock import patch

from portfolio_run import run_portfolio
from priority_search import (
    assess,
    hard_gate,
    lookup,
    parse_arxiv,
    parse_lookup,
    plan_queries,
    source_queries,
)
from research_pool import attention, merge_cards, normalize_left, shortlist

ARXIV_EMPTY = b"""<feed xmlns="http://www.w3.org/2005/Atom"
 xmlns:opensearch="http://a9.com/-/spec/opensearch/1.1/">
 <opensearch:totalResults>0</opensearch:totalResults>
 </feed>"""


def card(native_id, domain="number-theory", **properties):
    return normalize_left(
        {
            "id": native_id,
            "title": "Sample research problem",
            "kind": "open",
            "source": "Papers",
            "statement": "For each positive integer n, consider the stated condition.",
            "lean": "theorem sample : True",
            "fame": 30,
            **properties,
        },
        domain,
    )


def search_report(problem_id, **changes):
    return {
        "id": problem_id,
        "lookups": [
            {"platform": "left_to_solve", "status": "completed", "hits": []},
            {"platform": "arxiv", "status": "completed", "hits": [], **changes},
        ],
    }


class PortfolioTests(unittest.TestCase):
    def test_attention_is_separate_from_proof_difficulty(self):
        self.assertEqual(attention({"fame": 31, "difficulty": 100})["tier"], "long-tail")
        self.assertEqual(attention({"fame": 31, "liveAgents": 1})["tier"], "active")
        self.assertEqual(attention({"fame": 31, "liveAgents": 2})["tier"], "high")
        self.assertEqual(attention({"prize": "$500"})["tier"], "high")
        self.assertEqual(attention({})["tier"], "unmeasured")

    def test_exact_aliases_merge_but_a_variant_keeps_its_own_identity(self):
        native = "WrittenOnTheWallII.GraphConjecture310.conjecture310"
        exact = card(native, "combinatorics", solved=True)
        variant = card(native + ".variants.tree", "graph-theory")
        official = {
            **exact,
            "url": "https://www.uhd.edu/",
            "source": "wowii",
            "platform_solved": False,
        }
        result = merge_cards([official, exact, variant])
        self.assertEqual(
            [entry["id"] for entry in result], ["wowii:310", "lts:" + variant["native_id"]]
        )
        self.assertTrue(result[0]["platform_solved"])
        self.assertEqual(len(result[0]["source_urls"]), 2)

    def test_shortlist_filters_domains_tiers_and_prior_results(self):
        pool = [
            {**card("A", "number-theory", fame=95), "catalogue_decision": "candidate"},
            {**card("B", "computer-science"), "catalogue_decision": "candidate"},
            {**card("C", "number-theory", fame=78), "catalogue_decision": "local_result_exists"},
            {**card("D", "number-theory", fame=68), "catalogue_decision": "candidate"},
        ]
        self.assertEqual([x["id"] for x in shortlist(pool, limit=2)], ["lts:A", "lts:B"])
        self.assertEqual([x["id"] for x in shortlist(pool, "number-theory", "active")], ["lts:D"])

    def test_shortlist_rotates_between_batches(self):
        entries = [
            card("A", "analysis", fame=90),
            card("B", "number-theory", fame=50),
            card("C", "graph-theory", fame=10),
        ]
        for entry in entries:
            entry["catalogue_decision"] = "candidate"
        visits = Counter({("analysis", "high"): 4, ("number-theory", "active"): 2})
        self.assertEqual(
            [x["id"] for x in shortlist(entries, limit=2, visits=visits)], ["lts:C", "lts:B"]
        )

    def test_failed_source_and_platform_result_block_automatic_clearance(self):
        self.assertEqual(hard_gate(search_report("p", status="failed")), "incomplete_search")
        report = search_report("p")
        report["lookups"][0]["hits"] = [{"catalogue_result": True}]
        self.assertEqual(hard_gate(report), "platform_result_exists")

    def test_native_reduction_and_arxiv_theme_are_retrievable(self):
        native = "BabaiSeressConjectures.babai_seress_conjecture"
        candidate = card(native, title="Babai–Seress Conjecture (Conjecture 1.7)")
        url = source_queries(candidate, ("finite simple groups", "polylogarithmic diameter"))[
            "arxiv"
        ]
        query = parse_qs(urlparse(url).query)["search_query"][0]
        self.assertIn('all:"Babai Seress Conjecture"', query)
        self.assertIn('all:"diameter"', query)
        issue = {
            "title": native + ".R1.H1",
            "html_url": "https://github.com/lefttosolve2/open-math-agents/pull/9",
        }
        response = json.dumps({"total_count": 1, "items": [issue], "incomplete_results": False})
        _, hits, _ = parse_lookup("github", response, candidate)
        report = search_report(candidate["id"])
        report["lookups"].append({"platform": "github", "status": "completed", "hits": hits})
        self.assertEqual(hard_gate(report), "existing_work_needs_review")

    def test_unusable_topic_does_not_drop_other_cases(self):
        a, b = card("A"), card("B")
        response = {
            "topic_1_object": "finite groups",
            "topic_1_property": "Cayley graph’s diameter",
            "topic_2_object": "∞",
            "topic_2_property": "density",
        }
        with patch("priority_search.call_codex", return_value=response):
            plan = plan_queries([a, b], "test")
        self.assertEqual(plan, {a["id"]: ["finite groups", "Cayley graphs diameter"]})
        report = search_report(b["id"])
        report["topic_query_missing"] = True
        self.assertEqual(hard_gate(report), "incomplete_search")

    def test_wowii_without_a_solver_uses_its_actual_topic(self):
        candidate = card("WrittenOnTheWallII.GraphConjecture189.conjecture189")
        reply = {"topic_1_object": "Hamiltonian paths", "topic_1_property": "vertex connectivity"}
        with patch("priority_search.call_codex", return_value=reply):
            plan = plan_queries([candidate], "test")
        url = source_queries(candidate, plan[candidate["id"]])["arxiv"]
        query = parse_qs(urlparse(url).query)["search_query"][0]
        self.assertIn("Hamiltonian paths", query)
        self.assertNotIn("total domination", query)

    def test_coverage_review_rejects_invented_evidence_urls(self):
        candidate = card("A")
        report = search_report(candidate["id"], hits=[{"url": "https://arxiv.org/abs/2609.10795"}])
        raw = {
            "case_1_verdict": "solved_exact",
            "case_1_evidence": "https://example.org/",
            "case_1_reason": "同题已解",
        }
        with patch("priority_search.call_codex", return_value=raw):
            result = assess([candidate], [report], "test")
        self.assertEqual(result[0]["decision"]["status"], "uncertain")

    def test_bad_arxiv_payload_and_incomplete_github_are_explicit(self):
        self.assertEqual(parse_arxiv(ARXIV_EMPTY), (0, [], False))
        with self.assertRaises(ValueError):
            parse_arxiv(b"<invalid/>")
        candidate = card("A")
        with (
            TemporaryDirectory() as temp,
            patch(
                "priority_search.capture",
                return_value=(b'{"total_count":0,"items":[],"incomplete_results":true}', {}),
            ),
        ):
            result = lookup(Path(temp), candidate, "github", source_queries(candidate)["github"], 1)
        self.assertEqual(result["status"], "partial_response")

    def test_discovery_from_public_catalogue_to_separate_model_review(self):
        item = {
            "id": "ResearchTopic.example",
            "title": "Research Topic",
            "kind": "open",
            "source": "Papers",
            "statement": "A specified mathematical problem",
            "fame": 30,
        }
        captured = []

        def fetch(directory, filename, url):
            captured.append(url)
            if filename == "erdos-problems.yaml":
                data = b"[]"
            elif filename.startswith("left-"):
                data = json.dumps({"total": 1, "items": [item]}).encode()
            elif filename.endswith("arxiv.xml"):
                data = ARXIV_EMPTY
            elif filename.endswith("github.json"):
                data = b'{"total_count":0,"items":[],"incomplete_results":false}'
            elif filename.endswith("github-repo-search.json"):
                data = b'{"total_count":0,"items":[],"incomplete_results":false}'
            elif filename.endswith("left_to_solve.json"):
                data = json.dumps(item).encode()
            elif filename.endswith("palomar.json"):
                data = b'{"entries":[]}'
            else:
                data = b'{"message":{"items":[]}}'
            (directory / filename).write_bytes(data)
            return data, {"file": filename, "url": url}

        replies = [
            {
                "action": "lts:ResearchTopic.example",
                "reason": "范围明确",
                "approach": "先证一个引理",
            },
            {"argument": "局部推导", "gap": "剩余量词待证"},
            {"assessment": "仅局部论证", "remaining_check": "缺少一般构造"},
        ]
        with (
            TemporaryDirectory() as temp,
            patch("research_pool.capture", side_effect=fetch),
            patch("research_pool.sample_mathoverflow", return_value=([], {})),
            patch("priority_search.capture", side_effect=fetch),
            patch("github_priority.capture", side_effect=fetch),
            patch("priority_search.check_interval", return_value=lambda: None),
            patch(
                "priority_search.call_codex",
                side_effect=[
                    {"topic_1_object": "integers", "topic_1_property": "invariant"},
                    {
                        "case_1_verdict": "no_exact_match",
                        "case_1_evidence": "none",
                        "case_1_reason": "查询没有同题结果",
                    },
                ],
            ),
            patch("portfolio_run.call_codex", side_effect=replies),
        ):
            out = Path(temp)
            self.assertEqual(run_portfolio(out, "test", "number-theory", "long-tail"), 0)
            record = json.loads((out / "run.json").read_bytes())
        self.assertEqual(record["status"], "proof_attempt_reviewed")
        self.assertEqual(record["observation"]["strata"], {"number-theory/long-tail": 1})
        self.assertEqual(record["verification"]["method"], "independent_model_review")
        self.assertTrue(any("export.arxiv.org" in url for url in captured))
        self.assertEqual(
            record["query_plans"]["lts:ResearchTopic.example"], ["integers", "invariant"]
        )
        self.assertTrue(any("export.arxiv.org" in url and "invariant" in url for url in captured))
        self.assertTrue(any("api.github.com" in url for url in captured))
        self.assertTrue(any("search/repositories" in url for url in captured))

    def test_resume_rotates_and_paginates_until_an_eligible_attempt(self):
        def record(name, fame):
            return {
                "id": name,
                "title": f"Problem {name}",
                "statement": "Integer property",
                "kind": "open",
                "fame": fame,
            }

        old, first, second = (record("old", 90), record("first", 61), record("second", 30))
        offsets = []

        def capture(directory, filename, url):
            if filename == "erdos-problems.yaml":
                raw = b"[]"
            else:
                offset = int(parse_qs(urlparse(url).query)["offset"][0])
                offsets.append(offset)
                items = [old, first] if offset == 0 else [second]
                raw = json.dumps({"items": items, "total": 5}).encode()
            (directory / filename).write_bytes(raw)
            return raw, {"file": filename, "url": url}

        def verify_batch(cards, reports, model):
            for entry, row in zip(cards, reports, strict=True):
                row["decision"] = {
                    "status": "partial" if entry["native_id"] == "first" else "no_exact_match"
                }

        with (
            TemporaryDirectory() as temp,
            patch("research_pool.capture", side_effect=capture),
            patch("research_pool.sample_mathoverflow", return_value=([], {})),
            patch("portfolio_run.check_interval"),
            patch("portfolio_run.plan_queries", return_value={}),
            patch(
                "portfolio_run.retrieve",
                side_effect=lambda _, cards, *args, **kwargs: [{"id": x["id"]} for x in cards],
            ),
            patch("portfolio_run.assess", side_effect=verify_batch),
            patch("portfolio_run.select_case", return_value={"action": "lts:second"}),
            patch("portfolio_run.external_attempt", return_value="proof_attempt_reviewed"),
        ):
            output = Path(temp)
            prior = output / "previous.json"
            prior.write_text(
                json.dumps(
                    {
                        "priority_review": [
                            {"id": "lts:old", "decision": {"status": "covered_exact"}}
                        ]
                    }
                ),
                encoding="utf-8",
            )
            self.assertEqual(
                run_portfolio(output, "test", "analysis", resume=prior, batch_size=1), 0
            )
            result = json.loads((output / "run.json").read_bytes())
        self.assertEqual(result["status"], "proof_attempt_reviewed")
        self.assertEqual(
            [row["id"] for row in result["priority_review"]], ["lts:first", "lts:second"]
        )
        self.assertEqual([row["id"] for row in result["carried_priority"]], ["lts:old"])
        self.assertEqual(len(result["batches"]), 2)
        self.assertEqual(set(offsets), {0, 4})


if __name__ == "__main__":
    unittest.main()
