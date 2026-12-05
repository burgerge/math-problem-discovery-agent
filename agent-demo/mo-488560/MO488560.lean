import Mathlib.LinearAlgebra.Matrix.SemiringInverse
import Mathlib.RingTheory.Binomial
import Lean.Elab.Tactic.Omega

open scoped BigOperators

namespace MO488560

/-- 原题给定的整数三角表。行号为 n，列号为 k。 -/
def FirstRecurrence (f : ℕ → ℤ) (T : ℕ → ℕ → ℤ) : Prop :=
  (∀ n, 0 < n → T n n = 1) ∧
  ∀ n k, 0 < k → k < n →
    T n k = ∑ j ∈ Finset.Icc 2 (n - k + 1),
      f j * Ring.choose (-(k : ℤ)) j * T n (k + j - 1)

/-- 原题猜想的第二条递推。 -/
def SecondRecurrence (f : ℕ → ℤ) (T : ℕ → ℕ → ℤ) : Prop :=
  (∀ n, 0 < n → T n n = 1) ∧
  ∀ n k, 0 < k → k < n →
    T n k = ∑ j ∈ Finset.Icc 2 (n - k + 1),
      f j * (n.choose j : ℤ) * T (n - j + 1) k * (-1 : ℤ) ^ j

/-- 矩阵行列从零开始，统一用下标加一对应原题。 -/
private def upper {N : ℕ} (f : ℕ → ℤ) : Matrix (Fin N) (Fin N) ℤ :=
  fun i l =>
    if i < l then
      let j := l.val - i.val + 1
      f j * ((l.val + 1).choose j : ℤ) * (-1 : ℤ) ^ j
    else 0

private def triangle {N : ℕ} (T : ℕ → ℕ → ℤ) : Matrix (Fin N) (Fin N) ℤ :=
  fun i l => if i ≤ l then T (l.val + 1) (i.val + 1) else 0

private theorem sum_from_left {N : ℕ} (i l : Fin N) (g : ℕ → ℤ) :
    (∑ u : Fin N, if i < u ∧ u ≤ l then g u.val else 0) =
      ∑ j ∈ Finset.Icc 2 (l.val + 1 - (i.val + 1) + 1), g (i.val + j - 1) := by
  rw [← Finset.sum_filter]
  refine Finset.sum_bij (fun u _ => u.val - i.val + 1) ?_ ?_ ?_ ?_
  · intro u hu
    simp only [Finset.mem_filter, Finset.mem_univ, true_and, Fin.lt_def, Fin.le_def] at hu
    rw [Finset.mem_Icc]
    omega
  · intro u hu v hv heq
    simp only [Finset.mem_filter, Finset.mem_univ, true_and, Fin.lt_def, Fin.le_def] at hu hv
    exact Fin.ext (by omega)
  · intro j hj
    rw [Finset.mem_Icc] at hj
    refine ⟨⟨i.val + j - 1, by omega⟩, ?_, ?_⟩
    · simp only [Finset.mem_filter, Finset.mem_univ, true_and, Fin.lt_def, Fin.le_def]
      exact ⟨by omega, by omega⟩
    · change i.val + j - 1 - i.val + 1 = j
      omega
  · intro u hu
    simp only [Finset.mem_filter, Finset.mem_univ, true_and, Fin.lt_def, Fin.le_def] at hu
    congr 1
    omega

private theorem sum_from_right {N : ℕ} (i l : Fin N) (g : ℕ → ℤ) :
    (∑ u : Fin N, if i ≤ u ∧ u < l then g u.val else 0) =
      ∑ j ∈ Finset.Icc 2 (l.val + 1 - (i.val + 1) + 1), g (l.val + 1 - j) := by
  rw [← Finset.sum_filter]
  refine Finset.sum_bij (fun u _ => l.val - u.val + 1) ?_ ?_ ?_ ?_
  · intro u hu
    simp only [Finset.mem_filter, Finset.mem_univ, true_and, Fin.lt_def, Fin.le_def] at hu
    rw [Finset.mem_Icc]
    omega
  · intro u hu v hv heq
    simp only [Finset.mem_filter, Finset.mem_univ, true_and, Fin.lt_def, Fin.le_def] at hu hv
    exact Fin.ext (by omega)
  · intro j hj
    rw [Finset.mem_Icc] at hj
    refine ⟨⟨l.val + 1 - j, by omega⟩, ?_, ?_⟩
    · simp only [Finset.mem_filter, Finset.mem_univ, true_and, Fin.lt_def, Fin.le_def]
      exact ⟨by omega, by omega⟩
    · change l.val - (l.val + 1 - j) + 1 = j
      omega
  · intro u hu
    simp only [Finset.mem_filter, Finset.mem_univ, true_and, Fin.lt_def, Fin.le_def] at hu
    congr 1
    omega

private theorem mul_left {N : ℕ} (f : ℕ → ℤ) (T : ℕ → ℕ → ℤ) (i l : Fin N) :
    (upper (N := N) f * triangle T : Matrix (Fin N) (Fin N) ℤ) i l =
      ∑ j ∈ Finset.Icc 2 (l.val + 1 - (i.val + 1) + 1),
        f j * Ring.choose (-((i.val + 1 : ℕ) : ℤ)) j *
          T (l.val + 1) (i.val + 1 + j - 1) := by
  rw [Matrix.mul_apply]
  let g : ℕ → ℤ := fun u =>
    f (u - i.val + 1) * ((u + 1).choose (u - i.val + 1) : ℤ) *
      (-1 : ℤ) ^ (u - i.val + 1) * T (l.val + 1) (u + 1)
  calc
    _ = ∑ u : Fin N, if i < u ∧ u ≤ l then g u.val else 0 := by
      apply Finset.sum_congr rfl
      intro u _
      by_cases hi : i < u <;> by_cases hl : u ≤ l <;> simp [upper, triangle, g, hi, hl]
    _ = ∑ j ∈ Finset.Icc 2 (l.val + 1 - (i.val + 1) + 1), g (i.val + j - 1) :=
      sum_from_left i l g
    _ = _ := by
      apply Finset.sum_congr rfl
      intro j hj
      rw [Finset.mem_Icc] at hj
      have hstep : i.val + j - 1 - i.val + 1 = j := by omega
      have hcol : i.val + j - 1 + 1 = i.val + 1 + j - 1 := by omega
      have hcast : (((i.val + 1 + j - 1 : ℕ) : ℤ)) = (i.val + 1 : ℕ) + (j : ℤ) - 1 := by
        omega
      simp only [g, hstep, hcol]
      rw [Ring.choose_neg, ← hcast, Ring.choose_natCast]
      simp only [Units.smul_def, Int.coe_negOnePow_natCast, smul_eq_mul]
      ac_rfl

private theorem mul_right {N : ℕ} (f : ℕ → ℤ) (T : ℕ → ℕ → ℤ) (i l : Fin N) :
    (triangle (N := N) T * upper f : Matrix (Fin N) (Fin N) ℤ) i l =
      ∑ j ∈ Finset.Icc 2 (l.val + 1 - (i.val + 1) + 1),
        f j * ((l.val + 1).choose j : ℤ) * T (l.val + 1 - j + 1) (i.val + 1) *
          (-1 : ℤ) ^ j := by
  rw [Matrix.mul_apply]
  let g : ℕ → ℤ := fun u =>
    T (u + 1) (i.val + 1) * (f (l.val - u + 1) *
      ((l.val + 1).choose (l.val - u + 1) : ℤ) * (-1 : ℤ) ^ (l.val - u + 1))
  calc
    _ = ∑ u : Fin N, if i ≤ u ∧ u < l then g u.val else 0 := by
      apply Finset.sum_congr rfl
      intro u _
      by_cases hi : i ≤ u <;> by_cases hl : u < l <;> simp [upper, triangle, g, hi, hl]
    _ = ∑ j ∈ Finset.Icc 2 (l.val + 1 - (i.val + 1) + 1), g (l.val + 1 - j) :=
      sum_from_right i l g
    _ = _ := by
      apply Finset.sum_congr rfl
      intro j hj
      rw [Finset.mem_Icc] at hj
      have hstep : l.val - (l.val + 1 - j) + 1 = j := by omega
      simp only [g, hstep]
      ac_rfl

/-- 原题的完整猜想，对任意整数系数函数以及所有正整数三角表下标成立。 -/
theorem original (f : ℕ → ℤ) (T : ℕ → ℕ → ℤ)
    (h : FirstRecurrence f T) : SecondRecurrence f T := by
  refine ⟨h.1, ?_⟩
  intro n k hk hkn
  let N := n
  let A : Matrix (Fin N) (Fin N) ℤ := upper f
  let U : Matrix (Fin N) (Fin N) ℤ := triangle T
  have hleft : (1 - A) * U = 1 := by
    rw [sub_mul, one_mul]
    ext i l
    change U i l - (A * U) i l = (1 : Matrix (Fin N) (Fin N) ℤ) i l
    rw [mul_left]
    rcases lt_trichotomy i l with hij | rfl | hji
    · have hn : i.val + 1 < l.val + 1 := by
        have : i.val < l.val := hij
        omega
      simp [U, triangle, hij.le, hij.ne, h.2 _ _ (by omega) hn]
    · simp [U, triangle, h.1]
    · have hval : l.val < i.val := hji
      have hz : l.val + 1 - (i.val + 1) + 1 = 1 := by omega
      rw [hz]
      simp [U, triangle, not_le.mpr hji, hji.ne.symm]
  have hright : U * (1 - A) = 1 := mul_eq_one_comm.mp hleft
  rw [mul_sub, mul_one] at hright
  let i : Fin N := ⟨k - 1, by dsimp [N]; omega⟩
  let l : Fin N := ⟨n - 1, by dsimp [N]; omega⟩
  have hi : i.val + 1 = k := by dsimp [i]; omega
  have hl : l.val + 1 = n := by dsimp [l]; omega
  have hil : i < l := by change k - 1 < n - 1; omega
  have he := congrArg (fun M : Matrix (Fin N) (Fin N) ℤ => M i l) hright
  change U i l - (U * A) i l = (1 : Matrix (Fin N) (Fin N) ℤ) i l at he
  rw [mul_right] at he
  simpa [U, triangle, hil.le, hil.ne, hi, hl, sub_eq_zero] using he

#print axioms original

end MO488560
