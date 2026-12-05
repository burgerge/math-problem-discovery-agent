import Wowii343General

namespace Wowii343Full

/-- 用库的原始图论定义独立核对最终定理的签名。 -/
theorem checked_statement {V : Type*} [Fintype V] [DecidableEq V]
    (G : SimpleGraph V) [DecidableRel G.Adj]
    (hT : G.IsTree) (hn : 2 < Fintype.card V) (hdegree : ∃ v, G.degree v = 2) :
    G.totalDominationNumber ≤ Gᶜ.annihilationNumber +
      (Nat.card (G.induce {v | G.degree v = 2}).ConnectedComponent + 1) / 2 :=
  wowii343 G hT hn hdegree

#print axioms Wowii343Full.checked_statement

end Wowii343Full
