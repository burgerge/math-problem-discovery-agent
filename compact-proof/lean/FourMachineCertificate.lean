import FourMachineData0
import FourMachineData1
import FourMachineData2
import FourMachineData3
import FourMachineData4
import FourMachineData5
import FourMachineData6
import FourMachineData7

namespace FourMachine

def lookup (i : Nat) : Option Row :=
  if i < 48 then dataChunk0[i - 0]?
  else if i < 96 then dataChunk1[i - 48]?
  else if i < 144 then dataChunk2[i - 96]?
  else if i < 192 then dataChunk3[i - 144]?
  else if i < 240 then dataChunk4[i - 192]?
  else if i < 288 then dataChunk5[i - 240]?
  else if i < 336 then dataChunk6[i - 288]?
  else if i < 384 then dataChunk7[i - 336]?
  else if i < 432 then dataChunk8[i - 384]?
  else if i < 480 then dataChunk9[i - 432]?
  else if i < 528 then dataChunk10[i - 480]?
  else if i < 576 then dataChunk11[i - 528]?
  else if i < 624 then dataChunk12[i - 576]?
  else if i < 672 then dataChunk13[i - 624]?
  else if i < 720 then dataChunk14[i - 672]?
  else if i < 768 then dataChunk15[i - 720]?
  else if i < 816 then dataChunk16[i - 768]?
  else if i < 864 then dataChunk17[i - 816]?
  else if i < 912 then dataChunk18[i - 864]?
  else if i < 960 then dataChunk19[i - 912]?
  else if i < 1008 then dataChunk20[i - 960]?
  else if i < 1056 then dataChunk21[i - 1008]?
  else none

def table : Table := ⟨1017, lookup⟩
def numerator : Nat := 235001
def denominator : Nat := 135641

def checkedRange (start length : Nat) : Bool :=
  (List.range length).all (fun offset => CheckRow table numerator denominator (start + offset))

set_option maxRecDepth 8192
set_option maxHeartbeats 0

theorem range0 : checkedRange 0 32 = true := by
  decide +kernel

theorem range1 : checkedRange 32 32 = true := by
  decide +kernel

theorem range2 : checkedRange 64 32 = true := by
  decide +kernel

theorem range3 : checkedRange 96 32 = true := by
  decide +kernel

theorem range4 : checkedRange 128 32 = true := by
  decide +kernel

theorem range5 : checkedRange 160 32 = true := by
  decide +kernel

theorem range6 : checkedRange 192 32 = true := by
  decide +kernel

theorem range7 : checkedRange 224 32 = true := by
  decide +kernel

theorem range8 : checkedRange 256 32 = true := by
  decide +kernel

theorem range9 : checkedRange 288 32 = true := by
  decide +kernel

theorem range10 : checkedRange 320 32 = true := by
  decide +kernel

theorem range11 : checkedRange 352 32 = true := by
  decide +kernel

theorem range12 : checkedRange 384 32 = true := by
  decide +kernel

theorem range13 : checkedRange 416 32 = true := by
  decide +kernel

theorem range14 : checkedRange 448 32 = true := by
  decide +kernel

theorem range15 : checkedRange 480 32 = true := by
  decide +kernel

theorem range16 : checkedRange 512 32 = true := by
  decide +kernel

theorem range17 : checkedRange 544 32 = true := by
  decide +kernel

theorem range18 : checkedRange 576 32 = true := by
  decide +kernel

theorem range19 : checkedRange 608 32 = true := by
  decide +kernel

theorem range20 : checkedRange 640 32 = true := by
  decide +kernel

theorem range21 : checkedRange 672 32 = true := by
  decide +kernel

theorem range22 : checkedRange 704 32 = true := by
  decide +kernel

theorem range23 : checkedRange 736 32 = true := by
  decide +kernel

theorem range24 : checkedRange 768 32 = true := by
  decide +kernel

theorem range25 : checkedRange 800 32 = true := by
  decide +kernel

theorem range26 : checkedRange 832 32 = true := by
  decide +kernel

theorem range27 : checkedRange 864 32 = true := by
  decide +kernel

theorem range28 : checkedRange 896 32 = true := by
  decide +kernel

theorem range29 : checkedRange 928 32 = true := by
  decide +kernel

theorem range30 : checkedRange 960 32 = true := by
  decide +kernel

theorem range31 : checkedRange 992 25 = true := by
  decide +kernel

theorem tableSize : table.size = 1017 := by decide +kernel

theorem checkedRows : ∀ i < table.size, CheckRow table numerator denominator i = true := by
  intro i hi
  rw [tableSize] at hi
  by_cases h0 : i < 32
  ·
    have offset : i - 0 ∈ List.range 32 := by
      rw [List.mem_range]
      omega
    have row := (List.all_eq_true.mp range0) (i - 0) offset
    have index : 0 + (i - 0) = i := by omega
    rwa [index] at row
  by_cases h1 : i < 64
  ·
    have offset : i - 32 ∈ List.range 32 := by
      rw [List.mem_range]
      omega
    have row := (List.all_eq_true.mp range1) (i - 32) offset
    have index : 32 + (i - 32) = i := by omega
    rwa [index] at row
  by_cases h2 : i < 96
  ·
    have offset : i - 64 ∈ List.range 32 := by
      rw [List.mem_range]
      omega
    have row := (List.all_eq_true.mp range2) (i - 64) offset
    have index : 64 + (i - 64) = i := by omega
    rwa [index] at row
  by_cases h3 : i < 128
  ·
    have offset : i - 96 ∈ List.range 32 := by
      rw [List.mem_range]
      omega
    have row := (List.all_eq_true.mp range3) (i - 96) offset
    have index : 96 + (i - 96) = i := by omega
    rwa [index] at row
  by_cases h4 : i < 160
  ·
    have offset : i - 128 ∈ List.range 32 := by
      rw [List.mem_range]
      omega
    have row := (List.all_eq_true.mp range4) (i - 128) offset
    have index : 128 + (i - 128) = i := by omega
    rwa [index] at row
  by_cases h5 : i < 192
  ·
    have offset : i - 160 ∈ List.range 32 := by
      rw [List.mem_range]
      omega
    have row := (List.all_eq_true.mp range5) (i - 160) offset
    have index : 160 + (i - 160) = i := by omega
    rwa [index] at row
  by_cases h6 : i < 224
  ·
    have offset : i - 192 ∈ List.range 32 := by
      rw [List.mem_range]
      omega
    have row := (List.all_eq_true.mp range6) (i - 192) offset
    have index : 192 + (i - 192) = i := by omega
    rwa [index] at row
  by_cases h7 : i < 256
  ·
    have offset : i - 224 ∈ List.range 32 := by
      rw [List.mem_range]
      omega
    have row := (List.all_eq_true.mp range7) (i - 224) offset
    have index : 224 + (i - 224) = i := by omega
    rwa [index] at row
  by_cases h8 : i < 288
  ·
    have offset : i - 256 ∈ List.range 32 := by
      rw [List.mem_range]
      omega
    have row := (List.all_eq_true.mp range8) (i - 256) offset
    have index : 256 + (i - 256) = i := by omega
    rwa [index] at row
  by_cases h9 : i < 320
  ·
    have offset : i - 288 ∈ List.range 32 := by
      rw [List.mem_range]
      omega
    have row := (List.all_eq_true.mp range9) (i - 288) offset
    have index : 288 + (i - 288) = i := by omega
    rwa [index] at row
  by_cases h10 : i < 352
  ·
    have offset : i - 320 ∈ List.range 32 := by
      rw [List.mem_range]
      omega
    have row := (List.all_eq_true.mp range10) (i - 320) offset
    have index : 320 + (i - 320) = i := by omega
    rwa [index] at row
  by_cases h11 : i < 384
  ·
    have offset : i - 352 ∈ List.range 32 := by
      rw [List.mem_range]
      omega
    have row := (List.all_eq_true.mp range11) (i - 352) offset
    have index : 352 + (i - 352) = i := by omega
    rwa [index] at row
  by_cases h12 : i < 416
  ·
    have offset : i - 384 ∈ List.range 32 := by
      rw [List.mem_range]
      omega
    have row := (List.all_eq_true.mp range12) (i - 384) offset
    have index : 384 + (i - 384) = i := by omega
    rwa [index] at row
  by_cases h13 : i < 448
  ·
    have offset : i - 416 ∈ List.range 32 := by
      rw [List.mem_range]
      omega
    have row := (List.all_eq_true.mp range13) (i - 416) offset
    have index : 416 + (i - 416) = i := by omega
    rwa [index] at row
  by_cases h14 : i < 480
  ·
    have offset : i - 448 ∈ List.range 32 := by
      rw [List.mem_range]
      omega
    have row := (List.all_eq_true.mp range14) (i - 448) offset
    have index : 448 + (i - 448) = i := by omega
    rwa [index] at row
  by_cases h15 : i < 512
  ·
    have offset : i - 480 ∈ List.range 32 := by
      rw [List.mem_range]
      omega
    have row := (List.all_eq_true.mp range15) (i - 480) offset
    have index : 480 + (i - 480) = i := by omega
    rwa [index] at row
  by_cases h16 : i < 544
  ·
    have offset : i - 512 ∈ List.range 32 := by
      rw [List.mem_range]
      omega
    have row := (List.all_eq_true.mp range16) (i - 512) offset
    have index : 512 + (i - 512) = i := by omega
    rwa [index] at row
  by_cases h17 : i < 576
  ·
    have offset : i - 544 ∈ List.range 32 := by
      rw [List.mem_range]
      omega
    have row := (List.all_eq_true.mp range17) (i - 544) offset
    have index : 544 + (i - 544) = i := by omega
    rwa [index] at row
  by_cases h18 : i < 608
  ·
    have offset : i - 576 ∈ List.range 32 := by
      rw [List.mem_range]
      omega
    have row := (List.all_eq_true.mp range18) (i - 576) offset
    have index : 576 + (i - 576) = i := by omega
    rwa [index] at row
  by_cases h19 : i < 640
  ·
    have offset : i - 608 ∈ List.range 32 := by
      rw [List.mem_range]
      omega
    have row := (List.all_eq_true.mp range19) (i - 608) offset
    have index : 608 + (i - 608) = i := by omega
    rwa [index] at row
  by_cases h20 : i < 672
  ·
    have offset : i - 640 ∈ List.range 32 := by
      rw [List.mem_range]
      omega
    have row := (List.all_eq_true.mp range20) (i - 640) offset
    have index : 640 + (i - 640) = i := by omega
    rwa [index] at row
  by_cases h21 : i < 704
  ·
    have offset : i - 672 ∈ List.range 32 := by
      rw [List.mem_range]
      omega
    have row := (List.all_eq_true.mp range21) (i - 672) offset
    have index : 672 + (i - 672) = i := by omega
    rwa [index] at row
  by_cases h22 : i < 736
  ·
    have offset : i - 704 ∈ List.range 32 := by
      rw [List.mem_range]
      omega
    have row := (List.all_eq_true.mp range22) (i - 704) offset
    have index : 704 + (i - 704) = i := by omega
    rwa [index] at row
  by_cases h23 : i < 768
  ·
    have offset : i - 736 ∈ List.range 32 := by
      rw [List.mem_range]
      omega
    have row := (List.all_eq_true.mp range23) (i - 736) offset
    have index : 736 + (i - 736) = i := by omega
    rwa [index] at row
  by_cases h24 : i < 800
  ·
    have offset : i - 768 ∈ List.range 32 := by
      rw [List.mem_range]
      omega
    have row := (List.all_eq_true.mp range24) (i - 768) offset
    have index : 768 + (i - 768) = i := by omega
    rwa [index] at row
  by_cases h25 : i < 832
  ·
    have offset : i - 800 ∈ List.range 32 := by
      rw [List.mem_range]
      omega
    have row := (List.all_eq_true.mp range25) (i - 800) offset
    have index : 800 + (i - 800) = i := by omega
    rwa [index] at row
  by_cases h26 : i < 864
  ·
    have offset : i - 832 ∈ List.range 32 := by
      rw [List.mem_range]
      omega
    have row := (List.all_eq_true.mp range26) (i - 832) offset
    have index : 832 + (i - 832) = i := by omega
    rwa [index] at row
  by_cases h27 : i < 896
  ·
    have offset : i - 864 ∈ List.range 32 := by
      rw [List.mem_range]
      omega
    have row := (List.all_eq_true.mp range27) (i - 864) offset
    have index : 864 + (i - 864) = i := by omega
    rwa [index] at row
  by_cases h28 : i < 928
  ·
    have offset : i - 896 ∈ List.range 32 := by
      rw [List.mem_range]
      omega
    have row := (List.all_eq_true.mp range28) (i - 896) offset
    have index : 896 + (i - 896) = i := by omega
    rwa [index] at row
  by_cases h29 : i < 960
  ·
    have offset : i - 928 ∈ List.range 32 := by
      rw [List.mem_range]
      omega
    have row := (List.all_eq_true.mp range29) (i - 928) offset
    have index : 928 + (i - 928) = i := by omega
    rwa [index] at row
  by_cases h30 : i < 992
  ·
    have offset : i - 960 ∈ List.range 32 := by
      rw [List.mem_range]
      omega
    have row := (List.all_eq_true.mp range30) (i - 960) offset
    have index : 960 + (i - 960) = i := by omega
    rwa [index] at row
  have offset : i - 992 ∈ List.range 25 := by
    rw [List.mem_range]
    omega
  have row := (List.all_eq_true.mp range31) (i - 992) offset
  have index : 992 + (i - 992) = i := by omega
  rwa [index] at row

theorem rootState : (table.lookup 0 |>.map fun row => (row.history, row.loads)) =
    some ([], [0, 0, 0, 0]) := by decide +kernel

theorem certificateForcesLowerBound (policy : Policy) (admissible : Admissible policy) :
    ForcedLoss table numerator denominator policy 0 :=
  forcedLoss_of_checkedRows table numerator denominator policy admissible checkedRows 0 (by
    rw [tableSize]
    decide)

theorem improvesPublishedBound : 14350 * denominator < 8283 * numerator := by
  decide +kernel

theorem improvesPreviousBound : 97014569 * denominator < 55997635 * numerator := by
  decide +kernel

theorem belowKnownUpperBound : 15 * numerator < 26 * denominator := by
  decide +kernel

#print axioms certificateForcesLowerBound
#print axioms rootState
#print axioms improvesPublishedBound
#print axioms improvesPreviousBound
#print axioms belowKnownUpperBound

end FourMachine
