import Mathlib.RingTheory.PowerSeries.Exp
import Mathlib.Tactic.LinearCombination
import Mathlib.Tactic.Ring
import Mathlib.Tactic.NormNum
import Lean.Elab.Tactic.Omega

set_option autoImplicit false

namespace OpenProblem

def Original : Prop := (
  ∀ (A : PowerSeries ℚ) (T : ℕ → ℕ → ℤ), PowerSeries.constantCoeff A = 0 → PowerSeries.subst A (PowerSeries.exp ℚ) = 2 * A - PowerSeries.X + 1 → (∀ n : ℕ, 1 ≤ n → T n 1 = 1) → (∀ n : ℕ, 2 ≤ n → T n n = T n (n - 1)) → (∀ n k : ℕ, 2 ≤ k → k < n → T n k = T (n - 1) k + (↑(n - k + 1) : ℤ) * T n (k - 1) + (↑(n - k) : ℤ) * T (n - 1) (k - 1)) → ∀ n : ℕ, 1 ≤ n → (n.factorial : ℚ) * PowerSeries.coeff n A = (T n n : ℚ)
)

theorem result : Original := by
  intro A T hA he hfirst hdiag hrec
  classical
  let X : PowerSeries ℚ := PowerSeries.X
  let D := PowerSeries.derivative ℚ
  let B : PowerSeries ℚ := 2 * A - X
  have hB : PowerSeries.constantCoeff B = 0 := by simp [B, X, hA]
  have sa : PowerSeries.HasSubst A := PowerSeries.HasSubst.of_constantCoeff_zero hA
  have sb : PowerSeries.HasSubst B := PowerSeries.HasSubst.of_constantCoeff_zero hB
  have he' : PowerSeries.subst A (PowerSeries.exp ℚ) = B + 1 := he
  have hdB : D B = 2 * D A - 1 := by simp [B, X, D, two_mul]
  have hex : D B = (1 + B) * D A := by
    have h := congrArg D he'
    dsimp only [D] at h ⊢
    rw [PowerSeries.derivative_subst sa, PowerSeries.derivative_exp, he'] at h
    simpa [add_comm] using h.symm
  have hu : (1 - B) * D A = 1 := by linear_combination hex - hdB
  let F (i : ℕ) : PowerSeries ℚ := PowerSeries.mk (fun d => (T (i + 1 + d) (i + 1) : ℚ))
  have cf (i d : ℕ) : PowerSeries.coeff d (F i) = (T (i + 1 + d) (i + 1) : ℚ) := by simp [F]
  have base : (1 - X) * F 0 = 1 := by
    apply PowerSeries.ext
    intro d
    cases d with
    | zero =>
      have h := cf 0 0
      change PowerSeries.coeff 0 (F 0) = (T 1 1 : ℚ) at h
      rw [hfirst 1 (by decide)] at h
      simpa [sub_mul, X] using h
    | succ d => simp [sub_mul, X, PowerSeries.coeff_succ_X_mul, cf, hfirst _ (by omega : 1 ≤ 0 + 1 + (d + 1)), hfirst _ (by omega : 1 ≤ 0 + 1 + d)]
  have step (i : ℕ) : (1 - X) * F (i+1) = (1 + X) * D (F i) := by
    apply PowerSeries.ext
    intro d
    cases d with
    | zero =>
      simp only [sub_mul, add_mul, one_mul, map_sub, map_add, X, PowerSeries.coeff_zero_X_mul, sub_zero, add_zero, D, PowerSeries.coeff_derivative, Nat.cast_zero, zero_add, mul_one, cf]
      rw [hdiag (i+1+1) (by omega)]
      simp
    | succ d =>
      simp only [sub_mul, add_mul, one_mul, map_sub, map_add, X, PowerSeries.coeff_succ_X_mul, D, PowerSeries.coeff_derivative, cf, Nat.cast_add, Nat.cast_one]
      have h := hrec (i+1+1+(d+1)) (i+1+1) (by omega) (by omega)
      rw [show i+1+1+(d+1)-1 = i+1+1+d by omega, show i+1+1+(d+1)-(i+1+1) = d+1 by omega, show i+1+1-1 = i+1 by omega] at h
      have q := congrArg (fun z : ℤ => (z : ℚ)) h
      push_cast at q
      simp only [Nat.add_comm, Nat.add_left_comm] at q ⊢
      linear_combination q
  let S : PowerSeries ℚ →ₐ[ℚ] PowerSeries ℚ := PowerSeries.substAlgHom sb
  have sx : S X = B := PowerSeries.substAlgHom_X sb
  have sapply (f : PowerSeries ℚ) : S f = PowerSeries.subst B f := by
    exact congrFun (PowerSeries.coe_substAlgHom (R := ℚ) sb) f
  have cs (f : PowerSeries ℚ) : PowerSeries.constantCoeff (S f) = PowerSeries.coeff 0 f := by
    rw [sapply]
    change MvPowerSeries.constantCoeff (PowerSeries.subst B f) = PowerSeries.coeff 0 f
    rw [PowerSeries.constantCoeff_subst sb]
    have hb' : MvPowerSeries.constantCoeff B = 0 := hB
    simp [map_pow, hb', zero_pow_eq, apply_ite]
    have ht (d : ℕ) : (if d = 0 then PowerSeries.coeff d f else 0) =
        (if d = 0 then PowerSeries.coeff 0 f else 0) := by
      by_cases hd : d = 0 <;> simp [hd]
    simp_rw [ht]
    let g (d : ℕ) : ℚ := if d = 0 then PowerSeries.coeff 0 f else 0
    change (∑ᶠ d, g d) = PowerSeries.constantCoeff f
    calc
      (∑ᶠ d, g d) = g 0 := by
        apply finsum_eq_single
        intro d hd
        simp [g, hd, Ne.symm hd]
      _ = PowerSeries.constantCoeff f := by simp [g]
  have H (i : ℕ) : S (F i) = D^[i+1] A := by
    induction i with
    | zero =>
      have h := congrArg S base
      simp only [map_mul, map_sub, map_one, sx] at h
      change S (F 0) = D A
      calc
        S (F 0) = ((1-B)*D A)*S (F 0) := by rw [hu, one_mul]
        _ = ((1-B)*S (F 0))*D A := by ring
        _ = D A := by rw [h, one_mul]
    | succ i ih =>
      have h := congrArg S (step i)
      simp only [map_mul, map_sub, map_add, map_one, sx] at h
      rw [Function.iterate_succ_apply', ← ih, sapply (F i)]
      change S (F (i+1)) = PowerSeries.derivative ℚ (PowerSeries.subst B (F i))
      rw [PowerSeries.derivative_subst sb, ← sapply]
      change S (F (i+1)) = S (D (F i)) * D B
      calc
        S (F (i+1)) = ((1-B)*D A)*S (F (i+1)) := by rw [hu, one_mul]
        _ = ((1-B)*S (F (i+1)))*D A := by ring
        _ = S (D (F i)) * D B := by rw [h, hex]; ring
  intro n hn
  obtain ⟨i, rfl⟩ := Nat.exists_eq_succ_of_ne_zero (by omega : n ≠ 0)
  have h := congrArg (PowerSeries.constantCoeff (R := ℚ)) (H i)
  rw [cs, cf] at h
  simpa only [D, PowerSeries.constantCoeff_iterate_derivative, Nat.add_zero] using h.symm
end OpenProblem

#print axioms OpenProblem.result
