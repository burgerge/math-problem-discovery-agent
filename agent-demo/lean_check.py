"""生成第 343 题的 Lean 证书并运行内核与公理检查。"""

import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path
import re
import subprocess

import networkx as nx

from agent_runtime import read_json, write_json
from graph_trial import minimum_total_dominating_set, trial_graphs, verify_certificate
from wowii_catalog import DEGREE_TWO_TREE_RULE

TEMPLATE = Path(__file__).with_name("Wowii343.lean")
ALLOWED_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}
THEOREM = "Wowii343.generalBoundFromPacking"
DEGREE_LEMMA = "Wowii343.lowestHalfFitsEdgeBudget"
CHUNK_SIZE = 12
WITNESSES_PER_LINE = 4


def supports_lean(problem_id, rule):
    return problem_id == "343" and rule == DEGREE_TWO_TREE_RULE


def degree_witness(graph):
    complement = nx.complement(graph)
    budget = complement.number_of_edges()
    allowed = []
    for vertex, degree in sorted(complement.degree(), key=lambda pair: pair[1]):
        if degree > budget:
            break
        allowed.append(vertex)
        budget -= degree
    return allowed


def render_witness(graph):
    neighbors = [sorted(graph[v]) for v in range(len(graph))]
    order = list(nx.bfs_tree(graph, 0))
    selected = list(minimum_total_dominating_set(graph))
    return f"  ⟨{len(graph)}, {neighbors}, {order}, {selected}, {degree_witness(graph)}⟩"


def render_lean(certificate, template):
    if not supports_lean(certificate["problem_id"], certificate["rule"]):
        raise ValueError("目前的 Lean 证书生成器只支持 WOWII 第 343 题")
    expected = certificate["result"]["coverage"]
    amounts = Counter()
    lines = [
        template,
        "set_option maxRecDepth 8192",
        "set_option maxHeartbeats 2000000",
        "open Wowii343",
    ]
    witnesses = []
    for _, graph in trial_graphs(DEGREE_TWO_TREE_RULE, certificate["max_order"]):
        witnesses.append(render_witness(graph))
        amounts[str(len(graph))] += 1
    if amounts != Counter({n: row["checked"] for n, row in expected.items()}):
        raise ValueError("Lean 输入的分阶数量与证书不一致")
    names = [THEOREM, DEGREE_LEMMA]
    for start in range(0, len(witnesses), CHUNK_SIZE):
        group = witnesses[start : start + CHUNK_SIZE]
        rows = [
            "  " + ", ".join(group[i : i + WITNESSES_PER_LINE])
            for i in range(0, len(group), WITNESSES_PER_LINE)
        ]
        definition = f"trees_{start // CHUNK_SIZE}"
        proof = definition + "_checked"
        names.append(proof)
        lines.extend(
            [
                f"def {definition} : List Witness := [\n" + ",\n".join(rows) + "\n]",
                f"theorem {proof} : {definition}.all check = true := by decide +kernel",
            ]
        )
    lines.extend(f"#print axioms {name}" for name in names)
    return "\n\n".join(lines) + "\n", names


def inspect_axioms(log, names):
    checked = {}
    for line in log.splitlines():
        match = re.fullmatch(
            r"'([\w.]+)' (?:does not depend on any axioms|depends on axioms: \[([^\]]*)\])",
            line.strip(),
        )
        if match and match[1] in names:
            values = set(match[2].split(", ")) if match[2] else set()
            if values - ALLOWED_AXIOMS or match[1] in checked:
                raise ValueError(f"Lean 定理的公理记录不合要求：{line}")
            checked[match[1]] = sorted(values)
    if set(checked) != set(names):
        raise ValueError("Lean 未输出全部定理的公理检查结果")
    return checked


def verify_with_lean(directory, executable, *, recheck=True):
    certificate = read_json(directory / "graph-certificate.json")
    if recheck:
        verify_certificate(certificate, (directory / "sources/conjectures.json").read_bytes())
    source, names = render_lean(certificate, TEMPLATE.read_text(encoding="utf-8"))
    lean_file = directory / "lean-certificate.lean"
    lean_file.write_text(source, encoding="utf-8")
    version = subprocess.run(
        [str(executable), "--version"],
        capture_output=True,
        encoding="utf-8",
        timeout=15,
        check=True,
    ).stdout.strip()
    try:
        result = subprocess.run(
            [str(executable), "-DwarningAsError=true", str(lean_file.resolve())],
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=240,
        )
    except subprocess.TimeoutExpired as error:
        (directory / "lean.log").write_bytes((error.stdout or b"") + (error.stderr or b""))
        raise
    log = result.stdout + result.stderr
    (directory / "lean.log").write_text(log, encoding="utf-8")
    if result.returncode:
        raise ValueError("Lean 核验失败，详见 lean.log")
    axioms = inspect_axioms(log, names)
    report = {
        "status": "verified_finite",
        "cases": certificate["result"]["checked"],
        "orders": sorted(map(int, certificate["result"]["coverage"])),
        "finite_scope": "逐一核对证书列出的树及上界见证。非同构枚举的完备性由 Python 图生成器提供",
        "general_scope": "核验开邻域打包计数与补图度数预算。任意树的支配见证构造与分量对应仍是显式前提",
        "lean_version": version,
        "source_sha256": sha256(lean_file.read_bytes()).hexdigest(),
        "axioms": axioms,
    }
    write_json(directory / "lean-check.json", report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_dir", type=Path)
    parser.add_argument("--lean", type=Path, required=True)
    args = parser.parse_args()
    report = verify_with_lean(args.run_dir, args.lean.resolve())
    print(f"{report['status']} · {report['cases']} 棵树 · {args.run_dir / 'lean.log'}")


if __name__ == "__main__":
    main()
