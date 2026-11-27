import FourMachineStrategy

namespace FourMachine

def maxJob : Nat := 2513791877937682

def withinCap (i : Nat) : Bool :=
  match table.lookup i with
  | none => false
  | some r => decide (r.job ≤ maxJob)

set_option maxRecDepth 8192 in
set_option maxHeartbeats 0 in
theorem allJobCaps : (List.range table.size).all withinCap = true := by decide +kernel

theorem improvedCappedBound :
    CoversEveryMove table numerator denominator maxJobs 0 ∧
    (∀ i < table.size, ∀ r, table.lookup i = some r → r.job ≤ maxJob) ∧
    3205245450212039 * denominator < 1850056783144590 * numerator := by
  refine ⟨allChoicesBound.2, ?_, by decide +kernel⟩
  intro i hi r hr
  have h := List.all_eq_true.mp allJobCaps i (List.mem_range.mpr hi)
  simpa [withinCap, hr] using h

#print axioms improvedCappedBound
end FourMachine

namespace FourMachine
theorem improvesPreviousRound :
    27982368542479 * denominator < 16151115280662 * numerator := by decide +kernel
#print axioms improvesPreviousRound
end FourMachine
