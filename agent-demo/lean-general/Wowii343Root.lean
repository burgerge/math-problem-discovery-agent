import Mathlib.Combinatorics.SimpleGraph.Acyclic
import Mathlib.Data.Finset.Max

open Finset

namespace Wowii343Full

variable {V : Type*} {G : SimpleGraph V}

theorem lower_neighbor_unique (hT : G.IsTree) (r : V) {v x y : V}
    (hx : G.Adj v x) (hy : G.Adj v y)
    (dx : G.dist r x < G.dist r v) (dy : G.dist r y < G.dist r v) : x = y := by
  classical
  obtain ⟨p, hp, lp⟩ := hT.connected.exists_path_of_dist r v
  have parent_eq (z : V) (hz : G.Adj v z) (dz : G.dist r z < G.dist r v) :
      z = p.penultimate := by
    obtain ⟨q, hq, lq⟩ := hT.connected.exists_path_of_dist r z
    have hn : v ∉ q.support := by
      intro hv
      have := G.dist_le (q.takeUntil v hv)
      have := q.length_takeUntil_le_length hv
      omega
    have hm := hT.isAcyclic.mem_support_of_ne_mem_support_of_adj_of_isPath hp hq hz hn
    exact hT.isAcyclic.eq_penultimate_of_adj_end hp hz hm
  exact (parent_eq x hx dx).trans (parent_eq y hy dy).symm

theorem exists_lower_neighbor (hT : G.IsTree) (r : V) {v : V} (hv : v ≠ r) :
    ∃ p, G.Adj v p ∧ G.dist r p < G.dist r v := by
  obtain ⟨w, _, hw⟩ := hT.connected.exists_path_of_dist r v
  have hpos : 0 < G.dist r v := Nat.pos_of_ne_zero fun hz =>
    hv (hT.connected.dist_eq_zero_iff.mp hz).symm
  have hn : ¬ w.Nil := fun h => by have := h.length_eq_zero; omega
  refine ⟨w.penultimate, (w.adj_penultimate hn).symm, ?_⟩
  have h := G.dist_le w.dropLast
  rw [w.length_dropLast, hw] at h
  omega

theorem tree_degree_positive [Fintype V] [DecidableRel G.Adj]
    (hT : G.IsTree) (hn : 2 < Fintype.card V) (v : V) : 0 < G.degree v := by
  classical
  have hns : Nontrivial V := Fintype.one_lt_card_iff_nontrivial.mp (by omega)
  obtain ⟨w, hw⟩ := exists_ne v
  obtain ⟨p, hp⟩ := exists_lower_neighbor hT w hw.symm
  exact hp.1.degree_pos_left

def Packed (G : SimpleGraph V) (P : Finset V) : Prop :=
  ∀ ⦃x y z : V⦄, x ∈ P → y ∈ P → G.Adj z x → G.Adj z y → x = y

theorem greedy_cover [DecidableEq V] (hT : G.IsTree) (r : V)
    (rootCovered : ∃ p, G.Adj r p) (U : Finset V) :
    ∃ D P : Finset V, P ⊆ U ∧ Packed G P ∧ D.card ≤ P.card ∧
      ∀ v ∈ U, ∃ p ∈ D, G.Adj v p := by
  classical
  induction U using Finset.strongInductionOn with
  | _ U ih =>
    by_cases hU : U.Nonempty
    · obtain ⟨v, hv, hmax⟩ := U.exists_max_image (G.dist r) hU
      have hex : ∃ p, G.Adj v p ∧ (v = r ∨ G.dist r p < G.dist r v) := by
        by_cases hvr : v = r
        · subst v
          obtain ⟨p, hp⟩ := rootCovered
          exact ⟨p, hp, Or.inl rfl⟩
        · obtain ⟨p, hp, hlt⟩ := exists_lower_neighbor hT r hvr
          exact ⟨p, hp, Or.inr hlt⟩
      obtain ⟨p, hp, hdepth⟩ := hex
      let U' := U.filter fun x => ¬ G.Adj x p
      have hsub : U' ⊂ U := by
        apply Finset.ssubset_iff_subset_ne.mpr ⟨Finset.filter_subset _ _, ?_⟩
        intro h
        have hh : v ∈ U' := by simpa only [U', h] using hv
        exact (Finset.mem_filter.mp hh).2 hp
      obtain ⟨D, P, hP, hpack, hcards, hcover⟩ := ih U' hsub
      have huv : v ∉ P := fun h => (Finset.mem_filter.mp (hP h)).2 hp
      have noShare (w : V) (hw : w ∈ P) (z : V) (hzv : G.Adj z v) (hzw : G.Adj z w) :
          v = w := by
        have hmem := Finset.mem_filter.mp (hP hw)
        have hmaxw := hmax w hmem.1
        rcases hdepth with rfl | hlt
        · exact ((hT.connected.dist_eq_zero_iff).mp (by simpa using hmaxw))
        rcases hT.dist_eq_dist_add_one_of_adj r hzv with hza | hzb
        · have hwz : G.dist r w < G.dist r z := by omega
          exact lower_neighbor_unique hT r hzv hzw (by omega) hwz
        · have heq := lower_neighbor_unique hT r hp hzv.symm hlt (by omega)
          exact False.elim (hmem.2 (by simpa only [heq] using hzw.symm))
      refine ⟨insert p D, insert v P, ?_, ?_, ?_, ?_⟩
      · exact Finset.insert_subset_iff.mpr ⟨hv, hP.trans (Finset.filter_subset _ _)⟩
      · intro x y z hx hy hzx hzy
        rcases Finset.mem_insert.mp hx with ex | hxP
        · subst x
          rcases Finset.mem_insert.mp hy with ey | hyP
          · exact ey.symm
          · exact noShare y hyP z hzx hzy
        · rcases Finset.mem_insert.mp hy with ey | hyP
          · subst y
            exact (noShare x hxP z hzy hzx).symm
          · exact hpack hxP hyP hzx hzy
      · rw [Finset.card_insert_of_notMem huv]
        exact (Finset.card_insert_le _ _).trans (Nat.succ_le_succ hcards)
      · intro w hw
        by_cases ha : G.Adj w p
        · exact ⟨p, Finset.mem_insert_self _ _, ha⟩
        · obtain ⟨q, hq, hh⟩ := hcover w (Finset.mem_filter.mpr ⟨hw, ha⟩)
          exact ⟨q, Finset.mem_insert_of_mem hq, hh⟩
    · have h : U = ∅ := Finset.not_nonempty_iff_eq_empty.mp hU
      subst U
      exact ⟨∅, ∅, le_rfl, by simp [Packed], le_rfl, by simp⟩

end Wowii343Full
