import Mathlib.Data.List.Basic

namespace FourMachine

abbrev Policy := List Nat → List Nat → Nat → Nat

def Admissible (policy : Policy) : Prop :=
  ∀ (history loads : List Nat) (job : Nat),
    loads ≠ [] → policy history loads job ∈ loads

structure Row where
  history : List Nat
  loads : List Nat
  job : Nat
  packing : Option (List (List Nat))
  next : List (Nat × Nat)

structure Table where
  size : Nat
  lookup : Nat → Option Row

def Row.jobs (row : Row) : List Nat := row.history ++ [row.job]

def Row.offlineCost (row : Row) (packing : List (List Nat)) : Nat :=
  packing.foldl (fun maximum ids =>
    max maximum ((ids.map fun i => row.jobs[i]?.getD 0).sum)) 0

def Row.packingValid (row : Row) (packing : List (List Nat)) : Bool :=
  let ids := packing.flatten
  packing.length == 4 && ids.length == row.jobs.length &&
    (List.range row.jobs.length).all ids.contains

/-- 核对离线排程及在线最大完工时间的整数不等式。 -/
def Row.loss (row : Row) (num den load : Nat) : Bool :=
  match row.packing with
  | none => false
  | some packing =>
    row.packingValid packing &&
      decide (num * row.offlineCost packing ≤ den * max (row.loads.foldl max 0) (load + row.job))

private def insertSorted (load : Nat) : List Nat → List Nat
  | [] => [load]
  | head :: rest => if load ≤ head then load :: head :: rest else head :: insertSorted load rest

/-- 四台同速机只需记录排序后的机器负载。 -/
def Row.advance (row : Row) (load : Nat) : List Nat :=
  insertSorted (load + row.job) (row.loads.erase load)

def Row.link (row : Row) (load : Nat) : Option Nat :=
  (row.next.find? (fun entry => entry.1 == load)).map Prod.snd

def Row.linkValid (row : Row) (table : Table) (index load : Nat) : Bool :=
  match row.link load with
  | none => false
  | some next =>
    match table.lookup next with
    | none => false
    | some target =>
      decide (index < next ∧ next < table.size) &&
        target.history == row.jobs && target.loads == row.advance load

def CheckRow (table : Table) (num den index : Nat) : Bool :=
  match table.lookup index with
  | none => false
  | some row => decide (row.job > 0) && (row.loads.length == 4) &&
    row.loads.all (fun load => row.loss num den load || row.linkValid table index load)

/-- 一条有限在线轨迹延续到被离线排程证书击败的节点。 -/
inductive ForcedLoss (table : Table) (num den : Nat) (policy : Policy) : Nat → Prop
  | stop (i : Nat) (row : Row) (lookup : table.lookup i = some row)
      (certificate : row.loss num den (policy row.history row.loads row.job) = true) :
      ForcedLoss table num den policy i
  | continue (i j : Nat) (row : Row) (lookup : table.lookup i = some row)
      (choice : row.link (policy row.history row.loads row.job) = some j)
      (transition : row.linkValid table i (policy row.history row.loads row.job) = true)
      (later : ForcedLoss table num den policy j) :
      ForcedLoss table num den policy i

theorem forcedLoss_of_checkedRows (table : Table) (num den : Nat) (policy : Policy)
    (admissible : Admissible policy)
    (checked : ∀ i < table.size, CheckRow table num den i = true)
    (i : Nat) (hi : i < table.size) : ForcedLoss table num den policy i := by
  have finish (fuel : Nat) :
      ∀ j < table.size, table.size - j ≤ fuel → ForcedLoss table num den policy j := by
    induction fuel with
    | zero =>
      intro j hj hf
      omega
    | succ fuel ih =>
      intro j hj hf
      have rule := checked j hj
      cases hr : table.lookup j with
      | none => simp [CheckRow, hr] at rule
      | some row =>
        simp only [CheckRow, hr, Bool.and_eq_true, beq_iff_eq] at rule
        have nonempty : row.loads ≠ [] := by
          intro empty
          have hlen := rule.1.2
          simp [empty] at hlen
        let load := policy row.history row.loads row.job
        have hmember : load ∈ row.loads := admissible row.history row.loads row.job nonempty
        have hbranches := (List.all_eq_true.mp rule.2) load hmember
        rcases Bool.or_eq_true_iff.mp hbranches with win | advance
        · exact ForcedLoss.stop j row hr win
        · cases hnext : row.link load with
          | none => simp [Row.linkValid, hnext] at advance
          | some next =>
            cases htarget : table.lookup next with
            | none => simp [Row.linkValid, hnext, htarget] at advance
            | some target =>
              have bounds := advance
              simp only [Row.linkValid, hnext, htarget, Bool.and_eq_true,
                decide_eq_true_eq] at bounds
              obtain ⟨increases, bounded⟩ := bounds.1.1
              exact ForcedLoss.continue j next row hr hnext advance
                (ih next bounded (by omega))
  exact finish (table.size - i) i hi (Nat.le_refl _)

end FourMachine
