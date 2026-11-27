import FourMachineCertificate
import FourMachinePaths

namespace FourMachine

def maxJobs : Nat := 37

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

theorem exceedsOnePoint7325 : 693 * denominator < 400 * numerator := by
  decide +kernel

#print axioms exceedsOnePoint7325

end FourMachine
