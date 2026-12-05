from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import networkx as nx

from discover import run_discovery
from graph_trial import reference_values, search_values, solve, verify_certificate
from wowii_catalog import DEGREE_TWO_TREE_RULE, blair_claims, parse_rule, screen, village_claims


def problem(problem_id=900, **changes):
    return {
        "id": problem_id,
        "status": "open",
        "definitions": [79, 94],
        "statement": (
            "<p>If G is a simple connected graph such that n(G)&gt; 2, "
            "then &gamma;<sub>t</sub>(G) &le; CEIL[1 + Tdist<sub>min</sub>(v)/3]</p>"
        ),
        **changes,
    }


class PublicDiscoveryTests(unittest.TestCase):
    def test_parser_requires_exact_hypotheses_and_unambiguous_notation(self):
        entry = problem()
        self.assertEqual(parse_rule(entry), "minimum_transmission")
        self.assertIsNone(parse_rule(problem(definitions=[94])))
        self.assertIsNone(
            parse_rule(problem(statement=entry["statement"].replace("&gt; 2", "&gt; 5")))
        )
        altered = entry["statement"].replace(
            "(v)", '<span style="text-decoration: overline">(v)</span>'
        )
        self.assertIsNone(parse_rule(problem(statement=altered)))

    def test_novelty_checks_official_comments_and_blair_prior_results(self):
        catalog = {"conjecture": [problem(i) for i in range(900, 903)]}
        comments = {"comments": [{"id": 901, "comment": ["A contributor submitted a proof."]}]}
        prior = blair_claims("| Graffiti.pc #902, proof | [theorem](p.lean) |")
        outcome = screen(catalog, comments, prior)
        self.assertEqual([case["id"] for case in outcome["eligible"]], ["900"])
        self.assertEqual(
            outcome["counts"], {"searchable": 1, "official_review": 1, "blair_result": 1}
        )

    def test_graph_evaluators_agree_on_paths_and_noninduced_four_cycles(self):
        for evaluate in (search_values, reference_values):
            self.assertEqual(evaluate(nx.path_graph(3), "minimum_transmission"), (2, 2))
            self.assertEqual(evaluate(nx.path_graph(4), "minimum_transmission"), (2, 3))
            self.assertEqual(evaluate(nx.complete_graph(4), "annihilation_c4"), (2, 2))

    def test_radius_lower_bound_replays_original_statement_and_checks_sign(self):
        entry = problem(
            232,
            definitions=[13, 21, 52, 55, 94],
            statement=(
                "<p>If G is a simple connected graph, then &gamma;<sub>t</sub>(G) "
                "&ge; 0.5*[radius(G) + ecc(B)].</p>"
            ),
        )
        self.assertEqual(parse_rule(entry), "radius_periphery")
        self.assertIsNone(
            parse_rule({**entry, "statement": entry["statement"].replace("ge", "le")})
        )
        for evaluate in (search_values, reference_values):
            self.assertEqual(evaluate(nx.path_graph(5), "radius_periphery"), (3, 2))
            self.assertEqual(evaluate(nx.cycle_graph(4), "radius_periphery"), (2, 1))
        catalogue = json.dumps({"conjecture": [entry]}).encode()
        certificate = solve(
            {"id": "232", "rule": "radius_periphery"}, 3, sha256(catalogue).hexdigest()
        )
        result = verify_certificate(certificate, catalogue)
        self.assertEqual(result["checked"], 3)
        self.assertEqual(result["tightest"]["slack"], 1)

    def test_village_heading_ties_public_result_to_exact_problem_id(self):
        report = (
            "## 7bh. Conjecture 401b of *Written on the Wall II* is false\n"
            "## 7bz. WOWII #900: counterexample\n"
            "## WOWII #901: questions for future work\n"
            "## Conjecture 902 elsewhere is false\n"
        )
        known = village_claims(report)
        self.assertEqual(set(known), {"401b", "900"})
        outcome = screen({"conjecture": [problem()]}, {"comments": []}, {}, known)
        self.assertEqual(outcome["counts"], {"village_result": 1})
        self.assertIn("#900", outcome["exclusions"][0]["village"]["heading"])

    def test_degree_two_tree_certificate_preserves_complement_and_hypothesis(self):
        entry = problem(
            343,
            definitions=[31, 89, 94, 117],
            statement=(
                "<p>If T is a tree on n &gt; 2 vertices with degree 2 vertices, then "
                '&gamma;<sub>t</sub> &le; A(<span style="text-decoration: overline">T</span>)+ '
                "&lceil;half of number of components of &lt;D<sub>2</sub>&gt;&rceil;, "
                "where D<sub>2</sub>={v| deg(v) = 2}</p>"
            ),
        )
        self.assertEqual(parse_rule(entry), DEGREE_TWO_TREE_RULE)
        without_complement = entry["statement"].replace(
            '<span style="text-decoration: overline">T</span>', "T"
        )
        self.assertIsNone(parse_rule({**entry, "statement": without_complement}))
        catalogue = json.dumps({"conjecture": [entry]}).encode()
        certificate = solve(
            {"id": "343", "rule": DEGREE_TWO_TREE_RULE}, 5, sha256(catalogue).hexdigest()
        )
        result = verify_certificate(certificate, catalogue)
        self.assertEqual(result["checked"], 4)
        self.assertEqual(result["coverage"]["4"]["checked"], 1)
        self.assertEqual(result["status"], "no_counterexample_in_scope")

    def test_verifier_rejects_tampered_coverage_and_problem_id(self):
        catalogue = json.dumps({"conjecture": [problem()]}).encode("utf-8")
        certificate = solve(
            {"id": "900", "rule": "minimum_transmission"}, 3, sha256(catalogue).hexdigest()
        )
        result = verify_certificate(certificate, catalogue)
        self.assertEqual(result["checked"], 2)
        wrong_id = {**certificate, "problem_id": "901"}
        with self.assertRaisesRegex(ValueError, "与题库原式不符"):
            verify_certificate(wrong_id, catalogue)
        certificate["result"]["coverage"]["3"]["checked"] += 1
        with self.assertRaisesRegex(ValueError, "与证书不一致"):
            verify_certificate(certificate, catalogue)

    def test_end_to_end_uses_fetched_catalogue_and_independent_verifier(self):
        payloads = {
            "conjectures.json": {"conjecture": [problem(900), problem(901)]},
            "comments.json": {
                "comments": [{"id": 901, "comment": ["A contributor sent a proof."]}]
            },
            "definitions.json": {"definition": [{"id": i} for i in (73, 79, 89, 94)]},
            "blair-index.md": "| Graffiti.pc #255, counterexample | [theorem](proof.lean) |",
            "palomar-900.json": {"entries": []},
            "crossref-900.json": {"message": {"items": []}},
        }

        def capture(directory, filename, url):
            body = payloads[filename]
            data = (body if isinstance(body, str) else json.dumps(body)).encode("utf-8")
            (directory / filename).write_bytes(data)
            return data, {"url": url, "file": filename, "sha256": sha256(data).hexdigest()}

        replies = [
            {"action": "900", "reason": "输入检查通过", "approach": "比较路径与星图"},
            {"argument": "测试推导", "gap": "有待证明"},
        ]
        with (
            TemporaryDirectory() as temp,
            patch("wowii_catalog.capture", side_effect=capture),
            patch("discover.call_codex", side_effect=replies) as planner,
        ):
            folder = Path(temp)
            self.assertEqual(run_discovery(folder, "test"), 0)
            run = json.loads((folder / "run.json").read_bytes())
            self.assertEqual(planner.call_count, 2)
            self.assertEqual(run["decision"]["action"], "900")
            self.assertEqual(run["verified_result"]["checked"], 994)
            self.assertEqual(run["status"], "no_counterexample_in_scope")
            self.assertEqual(run["proof_attempt"]["review"], "pending")
            self.assertTrue((folder / "graph-certificate.json").is_file())


if __name__ == "__main__":
    unittest.main()
