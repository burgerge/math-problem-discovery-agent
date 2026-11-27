"""将已核验的 JSON 对抗树转成 Lean 数据表和逐块检查。"""

import json
from pathlib import Path

from verify_four_machines import offline_bound, verify


def reachable_rows(certificate):
    nodes = certificate["nodes"]
    numerator, denominator = certificate["ratio"]
    states = {}

    def visit(index, history, loads):
        if index in states:
            assert states[index][:2] == (history, loads)
            return
        node = nodes[index]
        job = node["job"]
        jobs = history + (job,)
        packing = node.get("offline")
        bound = offline_bound(packing, jobs) if packing is not None else None
        links = []
        states[index] = history, loads, job, packing, links
        for load in sorted(set(loads)):
            if bound is not None and denominator * max(loads[-1], load + job) >= numerator * bound:
                continue
            child = node["continue"][str(load)]
            links.append((load, child))
            successor = list(loads)
            successor[successor.index(load)] += job
            visit(child, jobs, tuple(sorted(successor)))

    visit(0, (), (0, 0, 0, 0))
    order = sorted(states)
    return [states[i] for i in order], {i: j for j, i in enumerate(order)}


def lean_list(values):
    return "[" + ", ".join(str(value) for value in values) + "]"


def render(certificate, directory):
    verify(certificate)
    rows, positions = reachable_rows(certificate)
    num, den = certificate["ratio"]
    block_size = 48
    blocks_per_module = 3
    span = block_size * blocks_per_module
    modules = []
    data_names = []
    for module_start in range(0, len(rows), span):
        module = f"FourMachineData{len(modules)}"
        modules.append(module)
        text = [
            "import FourMachineCore",
            "",
            "namespace FourMachine",
            "",
            "set_option maxRecDepth 8192",
            "",
        ]
        for start in range(module_start, min(len(rows), module_start + span), block_size):
            name = f"dataChunk{len(data_names)}"
            data_names.append(name)
            text.append(f"def {name} : Array Row := #[")
            for history, loads, job, packing, links in rows[start : start + block_size]:
                pack = "none" if packing is None else f"(some {lean_list(map(lean_list, packing))})"
                following = lean_list(f"({load}, {positions[i]})" for load, i in links)
                text.append(
                    f"  ⟨{lean_list(history)}, {lean_list(loads)}, {job}, {pack}, {following}⟩,"
                )
            text.extend(["]", ""])
        text.extend(["end FourMachine", ""])
        (directory / f"{module}.lean").write_text("\n".join(text), encoding="utf-8", newline="\n")
    text = [f"import {name}" for name in modules]
    text.extend(["", "namespace FourMachine", "", "def lookup (i : Nat) : Option Row :="])
    for index, module in enumerate(data_names):
        start = index * block_size
        stop = start + block_size
        lead = "if" if index == 0 else "else if"
        text.append(f"  {lead} i < {stop} then {module}[i - {start}]?")
    text.extend(["  else none", ""])
    text.extend(
        [
            f"def table : Table := ⟨{len(rows)}, lookup⟩",
            f"def numerator : Nat := {num}",
            f"def denominator : Nat := {den}",
            "",
            "def checkedRange (start length : Nat) : Bool :=",
            "  (List.range length).all "
            "(fun offset => CheckRow table numerator denominator (start + offset))",
            "",
            "set_option maxRecDepth 8192",
            "set_option maxHeartbeats 0",
            "",
        ]
    )
    ranges = list(range(0, len(rows), 32))
    for index, start in enumerate(ranges):
        length = min(32, len(rows) - start)
        text.extend(
            [
                f"theorem range{index} : checkedRange {start} {length} = true := by",
                "  decide +kernel",
                "",
            ]
        )
    text.extend(
        [
            f"theorem tableSize : table.size = {len(rows)} := by decide +kernel",
            "",
            "theorem checkedRows : ∀ i < table.size, "
            "CheckRow table numerator denominator i = true := by",
            "  intro i hi",
            "  rw [tableSize] at hi",
        ]
    )
    for index, start in enumerate(ranges):
        length = min(32, len(rows) - start)
        if index != len(ranges) - 1:
            text.extend([f"  by_cases h{index} : i < {start + length}", "  ·"])
            indent = "    "
        else:
            indent = "  "
        text.extend(
            [
                f"{indent}have offset : i - {start} ∈ List.range {length} := by",
                f"{indent}  rw [List.mem_range]",
                f"{indent}  omega",
                f"{indent}have row := (List.all_eq_true.mp range{index}) (i - {start}) offset",
                f"{indent}have index : {start} + (i - {start}) = i := by omega",
                f"{indent}rwa [index] at row",
            ]
        )
    text.extend(
        [
            "",
            "theorem rootState : (table.lookup 0 |>.map fun row => (row.history, row.loads)) =",
            "    some ([], [0, 0, 0, 0]) := by decide +kernel",
            "",
            "theorem certificateForcesLowerBound (policy : Policy) "
            "(admissible : Admissible policy) :",
            "    ForcedLoss table numerator denominator policy 0 :=",
            "  forcedLoss_of_checkedRows table numerator denominator policy "
            "admissible checkedRows 0 (by",
            "    rw [tableSize]",
            "    decide)",
            "",
            "theorem improvesPublishedBound : 14350 * denominator < 8283 * numerator := by",
            "  decide +kernel",
            "",
            "theorem improvesPreviousBound : 97014569 * denominator < 55997635 * numerator := by",
            "  decide +kernel",
            "",
            "theorem belowKnownUpperBound : 15 * numerator < 26 * denominator := by",
            "  decide +kernel",
            "",
            "#print axioms certificateForcesLowerBound",
            "#print axioms rootState",
            "#print axioms improvesPublishedBound",
            "#print axioms improvesPreviousBound",
            "#print axioms belowKnownUpperBound",
            "",
            "end FourMachine",
            "",
        ]
    )
    (directory / "FourMachineCertificate.lean").write_text(
        "\n".join(text), encoding="utf-8", newline="\n"
    )


if __name__ == "__main__":
    root = Path(__file__).parent
    output = root / "lean"
    output.mkdir(exist_ok=True)
    data = json.loads(
        (root / "optimized_four_machine_certificate.json").read_text(encoding="utf-8")
    )
    render(data, output)
