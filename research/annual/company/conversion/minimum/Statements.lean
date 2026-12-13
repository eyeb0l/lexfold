/- Restate the claims separately, expanding the order and separation
   conditions and spelling out the independent budget thresholds. -/
import Windows

namespace Lexfold.Windows

example : ∀ D C q r (x : Dates), (x.applied ≤ x.granted ∧ x.granted ≤ x.enquiry ∧
    D ≤ x.enquiry ∧ x.enquiry + q.toNat ≤ x.full ∧ x.full + r.toNat ≤ x.decision) →
    let b := encode D C x
    b.old ≤ 2 ∧ b.enquiry ≤ b.full ∧ b.full ≤ b.decision ∧ b.decision ≤ 2 ∧
    (b.enquiry = 1 → b.full = 1 → q = false) ∧
    (b.full = 1 → b.decision = 1 → r = false) := preserve_order

example : ∀ D C (t : Rule) (x : Dates), x.applied ≤ x.granted →
    answer D C t x = readCode t (encode D C x) := preserve_answer

example : ∀ D C (xs : List Dates), (∀ x ∈ xs, x.applied ≤ x.granted) →
    ((∀ s t : Rule, s ≠ t → ∃ x ∈ xs, answer D C s x ≠ answer D C t x) ↔
     (∀ s t : Rule, s ≠ t → ∃ b ∈ xs.map (encode D C), readCode s b ≠ readCode t b)) := preserve_lists

example : ∀ D C q r (xs : List Dates), works D C q r xs →
    (⟨1,0,0,0⟩ : Code) ∈ xs.map (encode D C) ∧ 0 < D ∧ D + q.toNat + r.toNat ≤ C := ordinary_contrast

example : ∀ D C q r (xs : List Dates),
    ((∀ x ∈ xs, ordered D q r x) ∧
     (∀ s t : Rule, s ≠ t → ∃ x ∈ xs, answer D C s x ≠ answer D C t x)) →
    4 + q.toNat + r.toNat ≤ xs.length ∧
    (xs.length = 4 + q.toNat + r.toNat →
      (xs.map (encode D C)).Perm (basis q r)) := minimum_shape

example : ∀ q r (xs : List Code), basis q r ⊆ xs →
    ∀ s t : Rule, s ≠ t → ∃ b ∈ xs, readCode s b ≠ readCode t b := sufficient

example : ∀ D C (q r : Bool), 0 < D → D + q.toNat + r.toNat ≤ C →
    ∀ b : Code, allowed q r b →
    let x := realise D C q r b
    (x.applied ≤ x.granted ∧ x.granted ≤ x.enquiry ∧ D ≤ x.enquiry ∧
     x.enquiry + q.toNat ≤ x.full ∧ x.full + r.toNat ≤ x.decision) ∧
    encode D C x = b := realise_code

example : ∀ D C (q r : Bool), 0 < D → D + q.toNat + r.toNat ≤ C →
    let xs := (basis q r).map (realise D C q r)
    ((∀ x ∈ xs, ordered D q r x) ∧
     (∀ s t : Rule, s ≠ t → ∃ x ∈ xs, answer D C s x ≠ answer D C t x)) ∧
    xs.map (encode D C) = basis q r ∧ xs.length = 4 + q.toNat + r.toNat := witness

example : ∀ D C q r n,
    ((∃ xs : List Dates, ((∀ x ∈ xs, ordered D q r x) ∧
      (∀ s t : Rule, s ≠ t → ∃ x ∈ xs, answer D C s x ≠ answer D C t x)) ∧ xs.length ≤ n) ↔
      0 < D ∧ D + q.toNat + r.toNat ≤ C ∧ 4 + q.toNat + r.toNat ≤ n) := feasible

example : ∀ n : Nat,
    ((∃ xs, works 739189 739370 false false xs ∧ xs.length ≤ n) ↔ 4 ≤ n) ∧
    ((∃ xs, works 739189 739370 false true xs ∧ xs.length ≤ n) ↔ 5 ≤ n) ∧
    ((∃ xs, works 739189 739370 true false xs ∧ xs.length ≤ n) ↔ 5 ≤ n) ∧
    ((∃ xs, works 739189 739370 true true xs ∧ xs.length ≤ n) ↔ 6 ≤ n) := april

example : ∀ D C, 0 < D → D ≤ C → ∃ xs, works D C false false xs ∧
    xs.map (encode D C) =
      [⟨0,0,0,1⟩, ⟨0,0,1,1⟩, ⟨0,0,1,2⟩, ⟨0,1,1,2⟩, ⟨0,1,2,2⟩, ⟨1,0,0,0⟩] := alternative

example : ∀ D C (q r : Bool), 0 < D → D + q.toNat + r.toNat ≤ C →
    ∀ b : Code, (∀ xs, works D C q r xs → b ∈ xs.map (encode D C)) ↔
      b ∈ ([⟨1,0,0,0⟩] ++ (if r then [⟨0,0,0,1⟩, ⟨0,0,0,2⟩] else []) ++
           (if q then [⟨0,0,2,2⟩, ⟨0,1,2,2⟩] else []) ++
           (if q && r then [⟨0,0,1,2⟩] else [])) := indispensable

example : ∀ D C (q r : Bool), 0 < D → D + q.toNat + r.toNat ≤ C →
    ∀ b : Code, b ∈ catalogue q r ↔
    ∃ x : Dates, ordered D q r x ∧ encode D C x = b := catalogue_exact

example : counts false false 30 17 ∧ counts false true 24 13 ∧
    counts true false 24 13 ∧ counts true true 21 11 := class_totals

end Lexfold.Windows
