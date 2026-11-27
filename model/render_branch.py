"""从整数证书生成 Lean 表，并把全路径定理的深度与数值固定下来。"""

import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if not (HERE / "render_four_machine_lean.py").is_file():
    sys.path.insert(0, str(HERE.parent / "or-four-publication" / "repo"))
from render_four_machine_lean import render  # noqa: E402
from verify_four_machines import verify  # noqa: E402


def generate(cert, directory):
    stats = verify(cert)
    render(cert, directory)
    h = stats["maximum_jobs"]
    num, den = cert["ratio"]
    milestone = ""
    if num * 400 > den * 693:
        milestone = """theorem exceedsOnePoint7325 : 693 * denominator < 400 * numerator := by
  decide +kernel

#print axioms exceedsOnePoint7325

"""
    contents = f"""import FourMachineCertificate
import FourMachinePaths

namespace FourMachine

def maxJobs : Nat := {h}

def shortRow (i : Nat) : Bool :=
  match table.lookup i with
  | none => false
  | some row => decide (row.history.length < maxJobs)

set_option maxRecDepth 8192 in
set_option maxHeartbeats 0 in
theorem allShort : (List.range table.size).all shortRow = true := by decide +kernel

/-- 从空前缀四台空机器出发，每条合法选择路径在给定作业数内达到真实最优值的倍数。 -/
theorem allChoicesBound :
    (table.lookup 0 |>.map fun row => (row.history, row.loads)) = some ([], [0,0,0,0]) ∧
    CoversEveryMove table numerator denominator maxJobs 0 := by
  refine ⟨rootState, covers_of_checked table _ _ _ checkedRows ?_ 0 ?_⟩
  · intro i hi row hr
    have small := List.all_eq_true.mp allShort i (List.mem_range.mpr hi)
    simpa [shortRow, hr] using small
  · rw [tableSize]
    decide

theorem improvesNovemberBaseline : 20189087501 * denominator < 11653226056 * numerator := by
  decide +kernel

theorem crossesTarget : 173249 * denominator < 100000 * numerator := by
  decide +kernel

#print axioms allChoicesBound
#print axioms improvesNovemberBaseline
#print axioms crossesTarget

{milestone}end FourMachine
"""
    (directory / "FourMachineStrategy.lean").write_text(contents, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    cert = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    target = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "lean"
    generate(cert, target)
