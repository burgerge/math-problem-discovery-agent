import Wowii343Count
import Wowii343
import FormalConjecturesForMathlib.Combinatorics.SimpleGraph.AnnihilationNumber
import FormalConjecturesForMathlib.Combinatorics.SimpleGraph.Domination

open Finset

namespace Wowii343Full

variable {V : Type*} [Fintype V] [DecidableEq V]

omit [DecidableEq V] in
theorem annihilation_at_least_half (G : SimpleGraph V) [DecidableRel G.Adj] :
    Fintype.card V / 2 ≤ G.annihilationNumber := by
  classical
  let ds := G.degreeSequence
  let k := Fintype.card V / 2
  let lo := ds.take k
  let hi := ds.drop k
  have hlen : ds.length = Fintype.card V := by
    simp [ds, SimpleGraph.degreeSequence]
  have hlo : lo.length = k := by simp [lo, hlen, k, Nat.div_le_self]
  have hhi : hi.length = Fintype.card V - k := by simp [hi, hlen]
  have hsize : lo.length ≤ hi.length := by rw [hlo, hhi]; dsimp [k]; omega
  have hdecomp : lo ++ hi = ds := List.take_append_drop _ _
  have hsorted : ds.Pairwise (· ≤ ·) := by simp [ds, SimpleGraph.degreeSequence]
  have hsplit : (lo ++ hi).Pairwise (· ≤ ·) := by simpa only [hdecomp] using hsorted
  have horder := (List.pairwise_append.mp hsplit).2.2
  have hcoerce : (ds : Multiset Nat) = G.degreeMultiset := by
    simp [ds, SimpleGraph.degreeSequence, SimpleGraph.degreeMultiset]
  have hsum : lo.sum + hi.sum = 2 * G.edgeFinset.card := by
    rw [← List.sum_append, hdecomp]
    have he : ds.sum = G.degreeMultiset.sum := congrArg Multiset.sum hcoerce
    rw [he]
    exact G.sum_degrees_eq_twice_card_edges
  have hbudget := Wowii343.lowestHalfFitsEdgeBudget lo hi G.edgeFinset.card hsize horder hsum
  have hsub : (lo : Multiset Nat) ≤ G.degreeMultiset := by
    rw [← hcoerce, ← hdecomp]
    change (lo : Multiset Nat) ≤ (lo : Multiset Nat) + (hi : Multiset Nat)
    exact Multiset.le_add_right _ _
  have hmem : (lo : Multiset Nat) ∈ (Finset.Iic G.degreeMultiset).filter
      (fun S => S.sum ≤ G.edgeFinset.card) :=
    Finset.mem_filter.mpr ⟨Finset.mem_Iic.mpr hsub, hbudget⟩
  have hsup := Finset.le_sup (f := Multiset.card) hmem
  simpa [SimpleGraph.annihilationNumber, hlo, k] using hsup

theorem domination_at_most_half_plus_components (G : SimpleGraph V) [DecidableRel G.Adj]
    (hT : G.IsTree) (hn : 2 < Fintype.card V)
    (hdegree : ∃ v, G.degree v = 2) :
    G.totalDominationNumber ≤ Fintype.card V / 2 + (degreeTwoComponents G + 1) / 2 := by
  classical
  obtain ⟨r⟩ := hT.connected.nonempty
  have hr := (G.degree_pos_iff_exists_adj r).mp (tree_degree_positive hT hn r)
  obtain ⟨D, P, _, hp, hdp, hd⟩ := greedy_cover hT r hr (Finset.univ : Finset V)
  have hdom : G.totalDominationNumber ≤ D.card :=
    Nat.sInf_le ⟨D, fun v => hd v (Finset.mem_univ _), rfl⟩
  have hpack := packed_count hT hn P hp
  let E := exceptional G P
  have hE : ∀ x ∈ E, G.degree x = 1 ∧ ∃ y, G.Adj x y ∧ G.degree y = 2 := by
    intro v hv
    obtain ⟨_, h1, y, _, a, h2⟩ := Finset.mem_filter.mp hv
    exact ⟨h1, y, a, h2⟩
  change 2 * P.card ≤ Fintype.card V + E.card at hpack
  by_cases hb : ∃ v, 3 ≤ G.degree v
  · obtain ⟨v, hv⟩ := hb
    have hc := branch_leaf_bound hT v hv E hE
    omega
  · have hm (v : V) : G.degree v ≤ 2 := by
      by_contra! h; exact hb ⟨v, h⟩
    have he := degree_at_most_two_leaf_bound hT hn hm E (fun x hx => (hE x hx).1)
    obtain ⟨v, hv⟩ := hdegree
    have hne : Nonempty (G.induce (degreeTwo G)).ConnectedComponent :=
      ⟨(G.induce (degreeTwo G)).connectedComponentMk ⟨v, hv⟩⟩
    have hc : 0 < degreeTwoComponents G := Nat.card_pos
    omega

/- 原题上界的两个已核验步骤是 domination_at_most_half_plus_components 和
   annihilation_at_least_half。此处锁定的是任意有限简单树上的原不等式。 -/
theorem wowii343 (G : SimpleGraph V) [DecidableRel G.Adj]
    (hT : G.IsTree) (hn : 2 < Fintype.card V)
    (hdegree : ∃ v, G.degree v = 2) :
    G.totalDominationNumber ≤ Gᶜ.annihilationNumber + (degreeTwoComponents G + 1) / 2 := by
  -- AGENT_PROOF_BEGIN
  classical
  exact (domination_at_most_half_plus_components G hT hn hdegree).trans
    (Nat.add_le_add_right (annihilation_at_least_half Gᶜ) _)
  -- AGENT_PROOF_END

end Wowii343Full
