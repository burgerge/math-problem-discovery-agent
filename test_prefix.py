"""验证提前分支的对照组、续搜恢复、主证书及从整数证书到 Lean 表的链路。"""

from fractions import Fraction
import json
from pathlib import Path
import tempfile
import unittest

from lattice_design import BASE, HERE
from branch_search import REPO, tree
from refine_four_machine import restore_certificate
from render_branch import generate
from verify_four_machines import verify


class PrefixTests(unittest.TestCase):
    def test_exact_comparisons(self):
        candidates = ["shared", "only28", "layer27"]
        paths = [HERE / "experiments" / (f + ".json") for f in candidates]
        paths.append(HERE / "main-proof" / "certificate.json")
        ratios = [verify(json.loads(f.read_text()))["ratio"] for f in paths]
        self.assertEqual(ratios[-1], Fraction(289614394969, 167161814774))
        self.assertTrue(all(a < b for a, b in zip(ratios, ratios[1:])))
        self.assertGreater(ratios[0], Fraction(27982368542479, 16151115280662))

    def test_restart_with_unused_variables(self):
        nodes, sizes = tree(REPO, [27, 28], 0, [], seed_before=HERE / "seeds" / "pivot.json")
        used = {n.variable for n in nodes}
        spare = [i for i in range(len(sizes)) if i not in used]
        self.assertTrue(spare)
        old = [sizes[i] for i in spare]
        restore_certificate(nodes, sizes, HERE / "experiments" / "layer27.json")
        self.assertEqual([sizes[i] for i in spare], old)
        self.assertTrue(all(isinstance(x, int) and x > 0 for x in sizes))

    def test_rendered_table(self):
        proof = HERE / "main-proof"
        data = json.loads((proof / "certificate.json").read_text())
        with tempfile.TemporaryDirectory() as folder:
            dest = Path(folder)
            generate(data, dest)
            files = list(dest.glob("*.lean"))
            self.assertTrue(any(f.name == "FourMachineCertificate.lean" for f in files))
            for file in files:
                self.assertEqual(
                    file.read_text(encoding="utf-8"),
                    (proof / "lean" / file.name).read_text(encoding="utf-8"),
                )
        self.assertTrue((BASE / "verify_four_machines.py").is_file())
