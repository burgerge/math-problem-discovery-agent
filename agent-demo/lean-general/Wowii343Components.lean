import Wowii343Root
import Mathlib.Combinatorics.SimpleGraph.DegreeSum

open Finset

namespace Wowii343Full

variable {V : Type*} [Fintype V] [DecidableEq V] (G : SimpleGraph V)
  [DecidableRel G.Adj]

def degreeTwo : Set V := {v | G.degree v = 2}

noncomputable def degreeTwoComponents : Nat :=
  Nat.card (G.induce (degreeTwo G)).ConnectedComponent

variable {G}

omit [DecidableEq V] in
theorem only_neighbor {u v w : V} (hu : G.degree u = 1)
    (hv : G.Adj u v) (hw : G.Adj u w) : v = w := by
  obtain ⟨_, _, h⟩ := (G.degree_eq_one_iff_existsUnique_adj).mp hu
  exact (h v hv).trans (h w hw).symm

theorem sole_child (hT : G.IsTree) (r : V) {v : V} (hr : v ≠ r)
    (hd : G.degree v = 2) :
    ∃! w, G.Adj v w ∧ G.dist r v < G.dist r w := by
  classical
  obtain ⟨p, hp, hlt⟩ := exists_lower_neighbor hT r hr
  have hp' : p ∈ G.neighborFinset v := by simpa using hp
  have hcard : ((G.neighborFinset v).erase p).card = 1 := by
    rw [Finset.card_erase_of_mem hp', SimpleGraph.card_neighborFinset_eq_degree, hd]
  obtain ⟨w, hw⟩ := Finset.card_eq_one.mp hcard
  have near (x : V) (hx : x ≠ p) (ha : G.Adj v x) : x = w := by
    have hmem : x ∈ (G.neighborFinset v).erase p :=
      Finset.mem_erase.mpr ⟨hx, by simpa using ha⟩
    simpa [hw] using hmem
  have hm : w ∈ (G.neighborFinset v).erase p := by simp [hw]
  have hadj : G.Adj v w := by simpa using (Finset.mem_erase.mp hm).2
  have hne := (Finset.mem_erase.mp hm).1
  have hlong : G.dist r v < G.dist r w := by
    rcases hT.dist_eq_dist_add_one_of_adj r hadj with h | h
    · exact False.elim (hne ((lower_neighbor_unique hT r hp hadj hlt (by omega)).symm))
    · omega
  exact ⟨w, ⟨hadj, hlong⟩, fun x hx => near x (by
    intro h; rw [h] at hx; omega) hx.1⟩

theorem child_exists (hT : G.IsTree) (r : V) (hb : 3 ≤ G.degree r)
    (v : V) (hv : v ∈ degreeTwo G) : ∃ w, G.Adj v w ∧ G.dist r v < G.dist r w :=
  (sole_child hT r (v := v) (by
    intro h
    have ve : G.degree v = 2 := hv
    rw [h] at ve
    omega) hv).exists

noncomputable def child (hT : G.IsTree) (r : V) (hb : 3 ≤ G.degree r)
    (v : V) (hv : v ∈ degreeTwo G) : V :=
  Classical.choose (child_exists hT r hb v hv)

theorem child_spec (hT : G.IsTree) (r : V) (hb : 3 ≤ G.degree r)
    (v : V) (hv : v ∈ degreeTwo G) :
    G.Adj v (child hT r hb v hv) ∧ G.dist r v < G.dist r (child hT r hb v hv) := by
  exact Classical.choose_spec (child_exists hT r hb v hv)

noncomputable def componentEnd (hT : G.IsTree) (r : V) (hb : 3 ≤ G.degree r)
    (v : V) : V := by
  classical
  exact if hv : v ∈ degreeTwo G then componentEnd hT r hb (child hT r hb v hv) else v
termination_by (Finset.univ.sup (G.dist r)) - G.dist r v
decreasing_by
  have hbnd : G.dist r (child hT r hb v hv) ≤ Finset.univ.sup (G.dist r) :=
    Finset.le_sup (f := G.dist r) (Finset.mem_univ _)
  have hlt := (child_spec hT r hb v hv).2
  omega

theorem end_eq_of_upper (hT : G.IsTree) (r : V) (hb : 3 ≤ G.degree r)
    {v w : V} (hv : v ∈ degreeTwo G) (ha : G.Adj v w)
    (hlt : G.dist r v < G.dist r w) :
    componentEnd hT r hb v = componentEnd hT r hb w := by
  have hne : v ≠ r := by
    intro h; have he : G.degree v = 2 := hv; rw [h] at he; omega
  obtain ⟨w', _, hunique⟩ := sole_child hT r hne hv
  have heq : child hT r hb v hv = w :=
    (hunique _ (child_spec hT r hb v hv)).trans (hunique _ ⟨ha, hlt⟩).symm
  conv_lhs => rw [componentEnd, dif_pos hv, heq]

theorem end_eq_of_component (hT : G.IsTree) (r : V) (hb : 3 ≤ G.degree r)
    {u v : degreeTwo G}
    (he : (G.induce (degreeTwo G)).connectedComponentMk u =
      (G.induce (degreeTwo G)).connectedComponentMk v) :
    componentEnd hT r hb u = componentEnd hT r hb v := by
  have hreach := SimpleGraph.ConnectedComponent.exact he
  clear he
  rw [SimpleGraph.reachable_eq_reflTransGen] at hreach
  induction hreach with
  | refl => rfl
  | @tail a b _ ha ih =>
    have hab : G.Adj a.val b.val := ha
    apply ih.trans
    rcases hT.dist_eq_dist_add_one_of_adj r hab with hh | hh
    · exact (end_eq_of_upper hT r hb b.property hab.symm (by omega)).symm
    · exact end_eq_of_upper hT r hb a.property hab (by omega)

theorem branch_leaf_bound (hT : G.IsTree) (r : V) (hb : 3 ≤ G.degree r)
    (B : Finset V)
    (hB : ∀ x ∈ B, G.degree x = 1 ∧ ∃ y, G.Adj x y ∧ G.degree y = 2) :
    B.card ≤ degreeTwoComponents G := by
  classical
  let near (x : B) : degreeTwo G :=
    ⟨Classical.choose (hB x (Finset.mem_coe.mp x.property)).2,
      (Classical.choose_spec (hB x (Finset.mem_coe.mp x.property)).2).2⟩
  let f (x : B) := (G.induce (degreeTwo G)).connectedComponentMk (near x)
  have endLeaf (x : B) : componentEnd hT r hb (near x).val = x.val := by
    have hn : G.degree x.val = 1 := (hB x (Finset.mem_coe.mp x.property)).1
    have hxr : x.val ≠ r := by intro he; rw [he] at hn; omega
    obtain ⟨p, hp, pd⟩ := exists_lower_neighbor hT r hxr
    have hadj : G.Adj x.val (near x).val :=
      (Classical.choose_spec (hB x (Finset.mem_coe.mp x.property)).2).1
    have he := only_neighbor hn hp hadj
    rw [he] at pd
    have hh := end_eq_of_upper hT r hb (near x).property hadj.symm pd
    have hfixed : componentEnd hT r hb x.val = x.val := by
      conv_lhs =>
        rw [componentEnd, dif_neg (show x.val ∉ degreeTwo G from by
          intro h; change G.degree x.val = 2 at h; omega)]
    exact hh.trans hfixed
  have inj : Function.Injective f := by
    intro x y he
    apply Subtype.ext
    exact (endLeaf x).symm.trans ((end_eq_of_component hT r hb he).trans (endLeaf y))
  have := Nat.card_le_card_of_injective f inj
  simpa [degreeTwoComponents, Nat.card_eq_fintype_card] using this

theorem degree_at_most_two_leaf_bound (hT : G.IsTree) (hn : 2 < Fintype.card V)
    (hm : ∀ v, G.degree v ≤ 2)
    (B : Finset V) (hB : ∀ x ∈ B, G.degree x = 1) : B.card ≤ 2 := by
  classical
  let L := (Finset.univ : Finset V).filter fun v => G.degree v = 1
  have hsub : B ⊆ L := fun x hx => Finset.mem_filter.mpr ⟨Finset.mem_univ _, hB x hx⟩
  have hs : ∑ v : V, G.degree v = L.card + 2 * (Fintype.card V - L.card) := by
    have hh : ∑ v : V, G.degree v =
        (∑ v ∈ L, G.degree v) + ∑ v ∈ Finset.univ \ L, G.degree v := by
      rw [add_comm, Finset.sum_sdiff (Finset.subset_univ L)]
    rw [hh]
    have h1 : (∑ v ∈ L, G.degree v) = L.card := by
      rw [Finset.sum_congr rfl (g := fun _ => 1)
        (fun _ hx => (Finset.mem_filter.mp hx).2)]
      simp [L]
    have h2 : (∑ v ∈ Finset.univ \ L, G.degree v) = 2 * (Fintype.card V - L.card) := by
      rw [Finset.sum_congr rfl (g := fun _ => 2) (fun v hv => by
        have hnone : G.degree v ≠ 1 := fun he => (Finset.mem_sdiff.mp hv).2 (by simp [L, he])
        have := tree_degree_positive hT hn v
        have := hm v
        omega)]
      rw [Finset.sum_const, nsmul_eq_mul, Finset.card_sdiff_of_subset (Finset.subset_univ L)]
      simp [Nat.mul_comm]
    rw [h1, h2]
  have hedge := hT.card_edgeFinset
  have hsum := G.sum_degrees_eq_twice_card_edges
  have hcard := Finset.card_le_card hsub
  have hl := Finset.card_le_univ L
  omega

end Wowii343Full
