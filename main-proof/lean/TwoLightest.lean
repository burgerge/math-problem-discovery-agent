import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Linarith

namespace FourMachine

/-- 当前可以停止，或者发出一件末作业，使所有机器落点都达到目标。 -/
def finish (r B : ℝ) (K : ℝ → ℝ) (least largest : ℝ) : Prop :=
  r*B ≤ largest ∨ ∃ y : ℝ, 0 < y ∧ r*K y ≤ max largest (least + y)

theorem finish_mono {r B a b u v : ℝ} {K : ℝ → ℝ}
    (h : finish r B K a u) (ha : a ≤ b) (hu : u ≤ v) : finish r B K b v := by
  rcases h with h | ⟨y, pos, h⟩
  · exact Or.inl (h.trans hu)
  · exact Or.inr ⟨y, pos, h.trans (max_le_max hu (add_le_add_left ha y))⟩

/-- 在同一作业历史下，末作业只需检查最轻机器上的在线代价。 -/
theorem last_iff_least (r K M y : ℝ) (loads : List ℝ) (a : ℝ)
    (member : a ∈ loads) (least : ∀ l ∈ loads, a ≤ l) :
    (∀ l ∈ loads, r*K ≤ max M (l+y)) ↔ r*K ≤ max M (a+y) := by
  constructor
  · exact fun h => h a member
  · exact fun h l hl => h.trans (max_le_max le_rfl (add_le_add_left (least l hl) y))

/-- 对给定的倒数第二件 x，四种首步响应等价于检查最轻及次轻机器。
    B 和 K y 只依赖已发作业，与在线机器选择无关。 -/
theorem two_lightest (a b c d x r B : ℝ) (K : ℝ → ℝ)
    (hab : a ≤ b) (hbc : b ≤ c) (hcd : c ≤ d) (hx : 0 ≤ x) :
    (finish r B K (min (a+x) (min b (min c d))) (max (a+x) (max b (max c d))) ∧
     finish r B K (min a (min (b+x) (min c d))) (max a (max (b+x) (max c d))) ∧
     finish r B K (min a (min b (min (c+x) d))) (max a (max b (max (c+x) d))) ∧
     finish r B K (min a (min b (min c (d+x)))) (max a (max b (max c (d+x))))) ↔
    finish r B K (min (a+x) b) (max (a+x) d) ∧ finish r B K a (max (b+x) d) := by
  have hac := hab.trans hbc
  have had := hac.trans hcd
  have hbd := hbc.trans hcd
  have hbx : a ≤ b+x := by linarith
  have hcx : b ≤ c+x := by linarith
  have hdx : d ≤ d+x := by linarith
  have hmax : a ≤ max (b+x) d := le_trans had (le_max_right ..)
  have hmax' : b ≤ max (c+x) d := le_trans hbd (le_max_right ..)
  have e₂ : min a (min (b+x) (min c d)) = a :=
    min_eq_left (le_min hbx (le_min hac had))
  have e₃ : min a (min b (min (c+x) d)) = a :=
    min_eq_left (le_min hab (le_min (hab.trans hcx) had))
  have e₄ : min a (min b (min c (d+x))) = a :=
    min_eq_left (le_min hab (le_min hac (had.trans hdx)))
  rw [e₂, e₃, e₄, min_eq_left hcd, min_eq_left hbc, max_eq_right hcd,
    max_eq_right hbd, max_eq_right hmax, max_eq_right hmax', max_eq_right (hab.trans hmax'),
    max_eq_right (hcd.trans hdx), max_eq_right (hbd.trans hdx), max_eq_right (had.trans hdx)]
  constructor
  · rintro ⟨h₁,h₂,_,_⟩
    exact ⟨h₁,h₂⟩
  · rintro ⟨h₁,h₂⟩
    refine ⟨h₁,h₂,finish_mono h₂ le_rfl ?_,finish_mono h₂ le_rfl ?_⟩
    · exact max_le_max (add_le_add_left hbc x) le_rfl
    · exact max_le (add_le_add_left hbd x) hdx

#print axioms two_lightest
end FourMachine
