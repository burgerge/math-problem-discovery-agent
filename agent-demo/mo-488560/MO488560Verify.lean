import MO488560

open scoped BigOperators

/-- 按原帖重新写出正整数下标、两条递推和对角条件。 -/
theorem mo488560_source_statement
    (f : ℕ → ℤ) (T : ℕ → ℕ → ℤ)
    (diagonal : ∀ n, 0 < n → T n n = 1)
    (given : ∀ n k, 0 < k → k < n →
      T n k = ∑ j ∈ Finset.Icc 2 (n - k + 1),
        f j * Ring.choose (-(k : ℤ)) j * T n (k + j - 1)) :
    (∀ n, 0 < n → T n n = 1) ∧
    ∀ n k, 0 < k → k < n →
      T n k = ∑ j ∈ Finset.Icc 2 (n - k + 1),
        f j * (n.choose j : ℤ) * T (n - j + 1) k * (-1 : ℤ) ^ j :=
  MO488560.original f T ⟨diagonal, given⟩

#print axioms mo488560_source_statement
