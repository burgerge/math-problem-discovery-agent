import Std

/- 第 343 题的有限树证书。顶点编号由 0 开始。 -/
namespace Wowii343

structure Witness where
  order : Nat
  neighbors : List (List Nat)
  traversal : List Nat
  dominating : List Nat
  lowDegree : List Nat

def unique [BEq α] : List α → Bool
  | [] => true
  | x :: xs => !xs.contains x && unique xs

def adjacentVertices (w : Witness) (v : Nat) : List Nat :=
  w.neighbors[v]?.getD []

def connectedOrder (w : Witness) : List Nat → List Nat → Bool
  | _, [] => true
  | seen, v :: rest =>
      (seen.isEmpty || (adjacentVertices w v).any seen.contains) &&
        connectedOrder w (v :: seen) rest

def boundedDistinct (n : Nat) (xs : List Nat) : Bool :=
  unique xs && xs.all (fun v => v < n)

def degreeTwoComponents (w : Witness) (vertices : List Nat) : Nat :=
  let twiceEdges := (vertices.map fun v =>
    ((adjacentVertices w v).filter vertices.contains).length).sum
  vertices.length - twiceEdges / 2

def check (w : Witness) : Bool :=
  let n := w.order
  let vertexList := List.range n
  let degree v := (adjacentVertices w v).length
  let c := degreeTwoComponents w (vertexList.filter (fun v => degree v == 2))
  let twiceEdges := (w.neighbors.map List.length).sum
  let complementEdges := n * (n - 1) / 2 - twiceEdges / 2
  n > 2 && w.neighbors.length == n && twiceEdges == 2 * (n - 1) &&
  vertexList.all (fun v =>
    let row := adjacentVertices w v
    boundedDistinct n row && !row.contains v &&
      row.all (fun u => (adjacentVertices w u).contains v)) &&
  w.traversal.length == n && boundedDistinct n w.traversal &&
  connectedOrder w [] w.traversal && c > 0 &&
  boundedDistinct n w.dominating &&
  vertexList.all (fun v => (adjacentVertices w v).any w.dominating.contains) &&
  boundedDistinct n w.lowDegree &&
  (w.lowDegree.map (fun v => n - 1 - degree v)).sum ≤ complementEdges &&
  w.dominating.length ≤ w.lowDegree.length + (c + 1) / 2

/- 一般证明中的计数部分。顶点之外的邻居按开邻域打包分量计数。 -/
inductive Part where
  | single (degree : Nat)
  | edge (firstDegree secondDegree : Nat)

def validPart : Part → Prop
  | .single d => 1 ≤ d
  | .edge a b => 1 ≤ a ∧ 1 ≤ b ∧ 3 ≤ a + b

def packingSize : Part → Nat
  | .single _ => 1
  | .edge _ _ => 2

def outsideCount : Part → Nat
  | .single d => d
  | .edge a b => (a - 1) + (b - 1)

def exceptionCount : Part → Nat
  | .single _ => 0
  | .edge a b => if a + b = 3 then 1 else 0

theorem partCharge (p : Part) (hp : validPart p) :
    packingSize p ≤ outsideCount p + exceptionCount p := by
  cases p with
  | single d => simpa [validPart, packingSize, outsideCount, exceptionCount] using hp
  | edge a b =>
    simp only [validPart] at hp
    simp only [packingSize, outsideCount, exceptionCount]
    split <;> omega

theorem packingCharge (parts : List Part) (h : ∀ p ∈ parts, validPart p) :
    (parts.map packingSize).sum ≤
      (parts.map outsideCount).sum + (parts.map exceptionCount).sum := by
  induction parts with
  | nil => simp
  | cons p ps ih =>
    have hp := partCharge p (h p (by simp))
    have hps := ih (fun q hq => h q (by simp [hq]))
    simp only [List.map_cons, List.sum_cons]
    omega

theorem lowerDegreesSumLe (low high : List Nat)
    (lengthBound : low.length ≤ high.length)
    (ordered : ∀ x ∈ low, ∀ y ∈ high, x ≤ y) :
    low.sum ≤ high.sum := by
  induction low generalizing high with
  | nil => simp
  | cons a rest ih =>
    cases high with
    | nil => simp at lengthBound
    | cons b tail =>
      have hhead := ordered a (by simp) b (by simp)
      have htail := ih tail (by simpa using lengthBound)
        (fun x hx y hy => ordered x (by simp [hx]) y (by simp [hy]))
      simpa only [List.sum_cons] using Nat.add_le_add hhead htail

theorem lowestHalfFitsEdgeBudget (low high : List Nat) (edges : Nat)
    (lengthBound : low.length ≤ high.length)
    (ordered : ∀ x ∈ low, ∀ y ∈ high, x ≤ y)
    (degreeSum : low.sum + high.sum = 2 * edges) :
    low.sum ≤ edges := by
  have := lowerDegreesSumLe low high lengthBound ordered
  omega

theorem generalBoundFromPacking
    (parts : List Part) (n c gamma annihilation : Nat)
    (partsValid : ∀ p ∈ parts, validPart p)
    (dominationUpper : gamma ≤ (parts.map packingSize).sum)
    (outsideDisjoint : (parts.map outsideCount).sum + (parts.map packingSize).sum ≤ n)
    (annihilationLower : n / 2 ≤ annihilation)
    (componentLimit : (parts.map exceptionCount).sum ≤ c ∨
      c = 1 ∧ (parts.map exceptionCount).sum ≤ 2) :
    gamma ≤ annihilation + (c + 1) / 2 := by
  have hcharge := packingCharge parts partsValid
  rcases componentLimit with h | ⟨hc, h⟩ <;> omega

end Wowii343
