import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from github_priority import API, RAW, matcher, repository_lookup, repository_query
from priority_search import assess, retrieve
from research_pool import PRIOR_PUBLICATIONS, add_pages, shortlist

CARD = {
    "id": "wowii:343",
    "native_id": None,
    "erdos_number": None,
    "title": "WOWII 343",
    "statement": "总支配数由补图湮灭数和度二顶点分量数界定。",
    "formal_statement": "",
    "rule": "complement_annihilation_degree_two_components",
}
IDENTITY = "Graffiti conjecture 343"
PROJECT_REPO = "sample/math-results"
PRIOR_REPO = "earlier/open-problems"
PRIMARY_SHA = "a" * 40
PRIOR_SHA = "b" * 40
TREE_SHA = "c" * 40


class GithubPriorityTests(unittest.TestCase):
    def test_alias_matches_lean_filename_without_matching_other_problem_numbers(self):
        match = matcher(CARD, IDENTITY)
        self.assertIsNotNone(match.search("graphs/Graffiti343.lean"))
        self.assertIsNotNone(match.search("Proof for WOW II #343"))
        self.assertIsNone(match.search("Graffiti3434"))
        self.assertIsNone(match.search("there are 343 cases"))

    def test_repository_readme_leads_to_pinned_lean_source_without_an_issue(self):
        repo_path = "graffiti-343/README.md"
        proof_path = "Graffiti343.lean"
        visited = []
        citation = (
            f"Internal review \x60astra/CROSS_REVIEW.md\x60 at commit \x60{PRIMARY_SHA[:7]}\x60\n"
            f"Earlier proof by \x60{PRIOR_REPO}\x60 at commit \x60{PRIOR_SHA[:10]}\x60"
        )
        proof = (
            "theorem graffiti343 : totalDominationNumber T ≤\n"
            "    annihilationNumber Tᶜ + (degreeTwoComponents T + 1) / 2 := by\n"
            "  exact proved_bound\n"
        )
        returns = {
            repository_query(CARD, IDENTITY): {
                "total_count": 1,
                "incomplete_results": False,
                "items": [{"full_name": PROJECT_REPO, "default_branch": "main"}],
            },
            f"{API}/repos/{PROJECT_REPO}/commits/main": {
                "sha": PRIMARY_SHA,
                "commit": {"tree": {"sha": TREE_SHA}, "committer": {"date": "2026-11-28"}},
            },
            f"{API}/repos/{PRIOR_REPO}/commits/{PRIOR_SHA[:10]}": {
                "sha": PRIOR_SHA,
                "commit": {"tree": {"sha": TREE_SHA}, "committer": {"date": "2026-11-27"}},
            },
            f"{API}/repos/{PROJECT_REPO}/git/trees/{TREE_SHA}?recursive=1": {
                "truncated": False,
                "tree": [{"type": "blob", "path": repo_path}],
            },
            f"{API}/repos/{PRIOR_REPO}/git/trees/{TREE_SHA}?recursive=1": {
                "truncated": False,
                "tree": [{"type": "blob", "path": proof_path}],
            },
            f"{RAW}/{PROJECT_REPO}/{PRIMARY_SHA}/{repo_path}": citation,
            f"{RAW}/{PRIOR_REPO}/{PRIOR_SHA}/{proof_path}": proof,
        }

        def capture(directory, filename, url):
            visited.append(url)
            response = returns[url]
            data = (response if isinstance(response, str) else json.dumps(response)).encode("utf-8")
            (directory / filename).write_bytes(data)
            return data, {"file": filename, "url": url, "sha256": f"fixture-{len(visited)}"}

        def empty_source(directory, card, platform, url, index):
            return {"platform": platform, "status": "completed", "hits": []}

        older_file = f"https://github.com/{PRIOR_REPO}/blob/{PRIOR_SHA}/{proof_path}"
        verdict = {
            "case_1_verdict": "solved_exact",
            "case_1_evidence": older_file,
            "case_1_reason": "Lean 源码给出题目的一般不等式",
        }
        with (
            TemporaryDirectory() as folder,
            patch("github_priority.capture", side_effect=capture),
            patch("priority_search.lookup", side_effect=empty_source),
            patch("priority_search.call_codex", return_value=verdict),
        ):
            result = retrieve(Path(folder), [CARD], {}, wait_for_slot=lambda: None)
            assess([CARD], result, "test")
        github = next(row for row in result[0]["lookups"] if row["platform"] == "github")
        self.assertEqual(github["hits"], [])
        self.assertEqual(result[0]["decision"]["status"], "solved_exact")
        self.assertEqual(result[0]["decision"]["evidence"], older_file)
        repo = next(row for row in result[0]["lookups"] if row["platform"] == "github_repositories")
        self.assertEqual(repo["status"], "completed")
        self.assertEqual(repo["repositories_read"], 2)
        self.assertEqual(len(repo["snapshots"]), len(visited))
        self.assertIn(f"{API}/repos/{PRIOR_REPO}/commits/{PRIOR_SHA[:10]}", visited)

    def test_empty_error_is_not_treated_as_no_prior_art(self):
        with (
            TemporaryDirectory() as folder,
            patch("github_priority.capture", side_effect=OSError("GitHub 限流")),
        ):
            repo = repository_lookup(Path(folder), CARD, IDENTITY, 1)
        self.assertEqual(repo["status"], "failed")
        review = {
            "id": CARD["id"],
            "lookups": [
                {"platform": "left_to_solve", "status": "completed", "hits": []},
                repo,
            ],
        }
        self.assertEqual(
            assess([CARD], [review], "test")[0]["decision"]["status"], "incomplete_search"
        )

    def test_known_publication_is_not_eligible_for_discovery(self):
        identifier = CARD["id"]
        entry = {
            **CARD,
            "url": "https://www.uhd.edu/",
            "domains": ["graph-theory"],
            "attention": {"tier": "unmeasured"},
        }
        observation = {"wowii": None, "catalogue_sources": [], "candidates": [entry]}
        add_pages(observation, [], b"[]")
        admitted = observation["candidates"][0]
        self.assertEqual(admitted["catalogue_decision"], "published_proof_exists")
        self.assertEqual(admitted["prior_evidence"], PRIOR_PUBLICATIONS[identifier])
        self.assertEqual(shortlist(observation["candidates"]), [])


if __name__ == "__main__":
    unittest.main()
