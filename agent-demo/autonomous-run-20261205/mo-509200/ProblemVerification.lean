import ProblemProof

set_option autoImplicit false

namespace OpenProblem
theorem full_statement_checked : (∀ (A : PowerSeries ℚ) (T : ℕ → ℕ → ℤ), PowerSeries.constantCoeff A = 0 → PowerSeries.subst A (PowerSeries.exp ℚ) = 2 * A - PowerSeries.X + 1 → (∀ n : ℕ, 1 ≤ n → T n 1 = 1) → (∀ n : ℕ, 2 ≤ n → T n n = T n (n - 1)) → (∀ n k : ℕ, 2 ≤ k → k < n → T n k = T (n - 1) k + (↑(n - k + 1) : ℤ) * T n (k - 1) + (↑(n - k) : ℤ) * T (n - 1) (k - 1)) → ∀ n : ℕ, 1 ≤ n → (n.factorial : ℚ) * PowerSeries.coeff n A = (T n n : ℚ)) := result
end OpenProblem

#print axioms OpenProblem.full_statement_checked
