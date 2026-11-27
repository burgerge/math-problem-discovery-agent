"""核对两个最轻响应、舍入边界、局部见证及完整整数证书。"""

from fractions import Fraction
from itertools import combinations_with_replacement
import json
import unittest

from lattice_design import HERE
from two_moves import single_tail, try_probe
from audit_labelled import audit
from verify_four_machines import offline_bound, verify


def replay_suffix(nodes, jobs, loads):
    def visit(i, js, ls):
        row = nodes[i]
        p = row["job"]
        assert p > 0
        nxt = js + [p]
        b = offline_bound(row["offline"], nxt) if "offline" in row else None
        payoffs = []
        for m in range(4):
            a = ls.copy()
            a[m] += p
            pay = Fraction(max(a), b) if b is not None else 0
            child = row.get("continue", {}).get(str(ls[m]))
            if child is not None:
                assert i < child < len(nodes)
                pay = max(pay, visit(child, nxt, a))
            payoffs.append(pay)
        return min(payoffs)

    return visit(0, jobs, loads)


class InverseTests(unittest.TestCase):
    def test_last_job_boundaries(self):
        self.assertIsNone(single_tail((4, 4, 4, 4), 1, Fraction(3, 2)))
        cert = try_probe((1, 1, 1, 1), [1, 1, 1, 1], 4, Fraction(5, 4))
        self.assertGreaterEqual(replay_suffix(cert, [1] * 4, [1] * 4), Fraction(5, 4))

    def test_two_lightest(self):
        for loads in combinations_with_replacement(range(4), 4):
            for p in range(1, 4):
                vals = []
                for m in range(4):
                    a = list(loads)
                    a[m] += p
                    vals.append(max(Fraction(max(a), 5), Fraction(min(a) + 4, 6)))
                self.assertEqual(min(vals), min(vals[:2]))

    def test_conditional_certificate(self):
        data = json.loads((HERE / "two-move-results.json").read_text())
        self.assertEqual(len(data["jobs"]), 35)
        for goal, suffix in data["successes"].items():
            self.assertGreaterEqual(
                replay_suffix(suffix, data["jobs"], data["loads"]), Fraction(goal)
            )

    def test_surviving_path_and_certificates(self):
        for folder in ("main-proof", "compact-proof"):
            cert = json.loads((HERE / folder / "certificate.json").read_text())
            canonical, labelled = verify(cert), audit(cert)
            self.assertEqual(canonical["maximum_jobs"], 37)
            self.assertEqual(Fraction(labelled["minimum"]), Fraction(*cert["ratio"]))
            self.assertGreater(Fraction(*cert["ratio"]), Fraction(43313, 25000))
            if folder == "compact-proof":
                self.assertEqual(max(n["job"] for n in cert["nodes"]), 279677)
