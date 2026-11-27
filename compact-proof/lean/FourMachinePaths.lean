import FourMachineCore
import Mathlib.Data.List.Perm.Subperm
import Mathlib.Order.Lattice.Nat
import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Linarith

namespace FourMachine

/-- 在四组作业编号的所有完整划分中取最小完工时间。 -/
noncomputable def trueOpt (row : Row) : Nat :=
  sInf {c | ∃ parts : List (List Nat), parts.length = 4 ∧
    parts.flatten.Perm (List.range row.jobs.length) ∧ row.offlineCost parts = c}

theorem opt_le_witness (row : Row) (parts : List (List Nat))
    (h : row.packingValid parts = true) : trueOpt row ≤ row.offlineCost parts := by
  simp only [Row.packingValid, Bool.and_eq_true, beq_iff_eq, List.all_eq_true] at h
  have hs : List.range row.jobs.length ⊆ parts.flatten := by
    intro i hi
    simpa using h.2 i hi
  have hp := List.subperm_of_subset (List.nodup_range (n := row.jobs.length)) hs
  exact Nat.sInf_le ⟨parts, h.1.1, (hp.perm_of_length_le (by simpa using h.1.2.le)).symm, rfl⟩

/-- 在线端的每次合法选择都必须在有限树上达到真实离线最优值的不等式。
    后继节点显式固定历史和四机负载，下一动作可依赖此前的全部选择。 -/
def CoversEveryMove (t : Table) (num den : Nat) : Nat → Nat → Prop
  | 0, _ => False
  | f+1, i => ∃ r, t.lookup i = some r ∧ 0 < r.job ∧ r.loads.length = 4 ∧
      ∀ load ∈ r.loads,
        num * trueOpt r ≤ den * max (r.loads.foldl max 0) (load + r.job) ∨
        ∃ j next, i < j ∧ t.lookup j = some next ∧ next.history = r.jobs ∧
          next.loads = r.advance load ∧ CoversEveryMove t num den f j

theorem covers_of_checked (t : Table) (num den limit : Nat)
    (checked : ∀ i < t.size, CheckRow t num den i = true)
    (height : ∀ i < t.size, ∀ r, t.lookup i = some r → r.history.length < limit)
    (i : Nat) (hi : i < t.size) : CoversEveryMove t num den limit i := by
  have go (fuel : Nat) : ∀ k < t.size, ∀ r, t.lookup k = some r →
      limit ≤ r.history.length + fuel → CoversEveryMove t num den fuel k := by
    induction fuel with
    | zero =>
      intro k hk r hr h
      have less := height k hk r hr
      omega
    | succ f ih =>
      intro k hk r hr h
      have good := checked k hk
      simp only [CheckRow, hr, Bool.and_eq_true, beq_iff_eq, decide_eq_true_eq,
        List.all_eq_true] at good
      refine ⟨r, hr, good.1.1, good.1.2, ?_⟩
      intro load hm
      rcases Bool.or_eq_true_iff.mp (good.2 load hm) with lost | link
      · left
        cases hp : r.packing with
        | none => simp [Row.loss, hp] at lost
        | some parts =>
          simp only [Row.loss, hp, Bool.and_eq_true, decide_eq_true_eq] at lost
          exact (Nat.mul_le_mul_left num (opt_le_witness r parts lost.1)).trans lost.2
      · right
        cases hj : r.link load with
        | none => simp [Row.linkValid, hj] at link
        | some j =>
          cases hn : t.lookup j with
          | none => simp [Row.linkValid, hj, hn] at link
          | some next =>
            simp only [Row.linkValid, hj, hn, Bool.and_eq_true, decide_eq_true_eq,
              beq_iff_eq] at link
            have len := congrArg List.length link.1.2
            simp only [Row.jobs, List.length_append, List.length_cons, List.length_nil] at len
            exact ⟨j, next, link.1.1.1, hn, link.1.2, link.2,
              ih j link.1.1.2 next hn (by omega)⟩
  cases hr : t.lookup i with
  | none =>
    have h := checked i hi
    simp [CheckRow, hr] at h
  | some r => exact go limit i hi r hr (by omega)

/-- 拆分初始四件等长作业时，两小层中首次重复分配的真实下界。 -/
theorem split_collision (r s e : ℝ) (hr : r ≤ 2) (he : 0 ≤ e) (hs : e ≤ (2-r)*s) :
    r*e ≤ 2*e ∧ r*s ≤ e + 2*(s-e) := by
  exact ⟨by nlinarith only [mul_nonneg (sub_nonneg.mpr hr) he], by linarith⟩

#print axioms covers_of_checked
#print axioms split_collision

end FourMachine
