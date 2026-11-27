import Mathlib.Algebra.Order.BigOperators.Group.Finset
import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Linarith

namespace FourMachine

/-- 在每行预留坐标舍入误差的绝对值加权和后，整数化仍满足该行。 -/
theorem rounding_margin {n : Nat} (c x q e : Fin n → ℝ)
    (err : ∀ i, |q i - x i| ≤ e i)
    (margin : (∑ i, c i * x i) + (∑ i, |c i| * e i) ≤ 0) :
    (∑ i, c i * q i) ≤ 0 := by
  have each (i : Fin n) : c i * q i ≤ c i * x i + |c i| * e i := by
    have h : c i * (q i - x i) ≤ |c i| * e i := (le_abs_self (c i * (q i - x i))).trans
      (by rw [abs_mul]; exact mul_le_mul_of_nonneg_left (err i) (abs_nonneg _))
    linarith only [h]
  exact (Finset.sum_le_sum fun i _ => each i).trans (by rwa [Finset.sum_add_distrib])

#print axioms rounding_margin
end FourMachine
