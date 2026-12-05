import Wowii343Components

open Finset

namespace Wowii343Full

variable {V : Type*} [Fintype V] [DecidableEq V] {G : SimpleGraph V}
  [DecidableRel G.Adj]

theorem adjacent_leaves_impossible (hT : G.IsTree) (hn : 2 < Fintype.card V)
    {x y : V} (ha : G.Adj x y) (hx : G.degree x = 1) (hy : G.degree y = 1) : False := by
  classical
  have hcard : ({x, y} : Finset V).card < (Finset.univ : Finset V).card :=
    (Finset.card_le_two.trans_lt hn).trans_le (by simp)
  obtain ⟨r, _, hr⟩ := Finset.exists_mem_notMem_of_card_lt_card hcard
  have hrx : r ≠ x := fun h => hr (by simp [h])
  have hry : r ≠ y := fun h => hr (by simp [h])
  obtain ⟨u, hu, dx⟩ := exists_lower_neighbor hT r hrx.symm
  obtain ⟨v, hv, dy⟩ := exists_lower_neighbor hT r hry.symm
  rw [only_neighbor hx hu ha] at dx
  rw [only_neighbor hy hv ha.symm] at dy
  omega

noncomputable def exceptional (G : SimpleGraph V) [DecidableRel G.Adj] (P : Finset V) : Finset V :=
  P.filter fun x => G.degree x = 1 ∧ ∃ y ∈ P, G.Adj x y ∧ G.degree y = 2

theorem packed_count (hT : G.IsTree) (hn : 2 < Fintype.card V)
    (P : Finset V) (hP : Packed G P) :
    2 * P.card ≤ Fintype.card V + (exceptional G P).card := by
  classical
  let out (v : V) := G.neighborFinset v \ P
  let miss := P.filter fun v => (out v).card = 0
  let rich := P.filter fun v => 2 ≤ (out v).card
  let E := exceptional G P
  have hin (v : V) : (G.neighborFinset v ∩ P).card ≤ 1 := by
    refine Finset.card_le_one.mpr fun x hx y hy => ?_
    have hx' := Finset.mem_inter.mp hx
    have hy' := Finset.mem_inter.mp hy
    exact hP hx'.2 hy'.2 (by simpa using hx'.1) (by simpa using hy'.1)
  have hparts (v : V) : (out v).card + (G.neighborFinset v ∩ P).card = G.degree v := by
    rw [← G.card_neighborFinset_eq_degree]
    exact Finset.card_sdiff_add_card_inter _ _
  have chooseRich (v : V) (hv : v ∈ miss \ E) :
      ∃ w ∈ rich, G.Adj v w := by
    have hmiss := Finset.mem_filter.mp (Finset.mem_sdiff.mp hv).1
    have hdeg := tree_degree_positive hT hn v
    have hvone : G.degree v = 1 := by
      have := hparts v
      have := hin v
      omega
    obtain ⟨w, hw⟩ := (G.degree_pos_iff_exists_adj v).mp hdeg
    have hwP : w ∈ P := by
      by_contra hnot
      have hm : w ∈ out v := Finset.mem_sdiff.mpr ⟨by simpa using hw, hnot⟩
      have := Finset.card_pos.mpr ⟨w, hm⟩
      omega
    have hwtwo : G.degree w ≠ 2 := fun he => (Finset.mem_sdiff.mp hv).2
      (Finset.mem_filter.mpr ⟨hmiss.1, hvone, w, hwP, hw, he⟩)
    have hwone : G.degree w ≠ 1 := fun he => adjacent_leaves_impossible hT hn hw hvone he
    have hwpos := hw.degree_pos_right
    refine ⟨w, Finset.mem_filter.mpr ⟨hwP, ?_⟩, hw⟩
    have := hparts w
    have := hin w
    omega
  let f (v : V) := if hv : v ∈ miss \ E then Classical.choose (chooseRich v hv) else v
  have hmap (v : V) (hv : v ∈ miss \ E) : f v ∈ rich ∧ G.Adj v (f v) := by
    simp only [f, dif_pos hv]
    exact Classical.choose_spec (chooseRich v hv)
  have hmr : (miss \ E).card ≤ rich.card := by
    apply Finset.card_le_card_of_injOn f (fun v hv => (hmap v hv).1)
    intro x hx y hy he
    have hp (v : V) (hv : v ∈ miss \ E) : v ∈ P :=
      (Finset.mem_filter.mp (Finset.mem_sdiff.mp hv).1).1
    exact hP (hp x hx) (hp y hy) (hmap x hx).2.symm (he ▸ (hmap y hy).2.symm)
  have hmissbound : miss.card ≤ rich.card + E.card := by
    have hc := Finset.card_sdiff_add_card_inter miss E
    have hme : (miss ∩ E).card ≤ E.card := Finset.card_le_card Finset.inter_subset_right
    omega
  have hout : (∑ v ∈ P, (out v).card) ≤ Fintype.card V - P.card := by
    have hd : ∀ x ∈ P, ∀ y ∈ P, x ≠ y → Disjoint (out x) (out y) := by
      intro x hx y hy hxy
      refine Finset.disjoint_left.mpr fun w hwx hwy => hxy ?_
      have ax : G.Adj x w := by simpa using (Finset.mem_sdiff.mp hwx).1
      have ay : G.Adj y w := by simpa using (Finset.mem_sdiff.mp hwy).1
      exact hP hx hy ax.symm ay.symm
    rw [← Finset.card_biUnion hd, ← Finset.card_univ (α := V),
      ← Finset.card_sdiff_of_subset (Finset.subset_univ P)]
    exact Finset.card_le_card fun w hw =>
      Finset.mem_sdiff.mpr ⟨Finset.mem_univ _, (Finset.mem_sdiff.mp
        (Finset.mem_biUnion.mp hw).choose_spec.2).2⟩
  have hsum : P.card + rich.card ≤ (∑ v ∈ P, (out v).card) + miss.card := by
    have hh : (∑ v ∈ P, (1 + if 2 ≤ (out v).card then 1 else 0)) ≤
        ∑ v ∈ P, ((out v).card + if (out v).card = 0 then 1 else 0) := by
      apply Finset.sum_le_sum
      intro v _
      split <;> split <;> omega
    simpa [Finset.sum_add_distrib, Finset.sum_ite, rich, miss] using hh
  have hp := Finset.card_le_univ P
  change 2 * P.card ≤ Fintype.card V + E.card
  omega

end Wowii343Full
