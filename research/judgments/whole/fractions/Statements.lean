import Fractions

namespace Lexfold.Fractions

example : ∀ (xs : List Judgment) (s : Search) (a b : Nat),
    (∃ ys, Choice xs ys ∧ ys.countP s = a ∧ ys.length = a + b) ↔
      (cells xs s).h ≤ a ∧ a ≤ (cells xs s).h + (cells xs s).u ∧
      (cells xs s).m ≤ b ∧ b ≤ (cells xs s).m + (cells xs s).v := rectangle

example : ∀ (xs : List Judgment) (s : Search),
    (∃ ys, Choice xs ys ∧ 0 < ys.length) ↔
    0 < (cells xs s).h + (cells xs s).m + (cells xs s).u + (cells xs s).v := nonempty

example : ∀ (xs : List Judgment) (s : Search), 0 < (cells xs s).possible →
    (∀ ys, Feasible xs ys →
      (cells xs s).lower.1 * ys.length ≤ ys.countP s * (cells xs s).lower.2 ∧
      ys.countP s * (cells xs s).upper.2 ≤ (cells xs s).upper.1 * ys.length) ∧
    (∃ ys, Feasible xs ys ∧ ys.countP s = (cells xs s).lower.1 ∧
      ys.length = (cells xs s).lower.2) ∧
    (∃ ys, Feasible xs ys ∧ ys.countP s = (cells xs s).upper.1 ∧
      ys.length = (cells xs s).upper.2) := sharp

example : ∀ (xs ys : List Judgment) (narrow wide : Search),
    (∀ x ∈ xs, narrow x = true → wide x = true) → Choice xs ys →
    ys.countP wide = ys.countP narrow + ys.countP (fun x => wide x && !narrow x) := split_hits

example : ∀ (xs : List Judgment) (narrow wide : Search), Nested xs narrow wide →
    0 < (cells xs (extra narrow wide)).possible →
    Sharp xs (fun ys => ys.countP wide - ys.countP narrow)
      (cells xs (extra narrow wide)).lower (cells xs (extra narrow wide)).upper := gain

example : ∀ (xs : List Judgment) (s t : Search),
    0 < (cells xs s).h → 0 < (cells xs t).h →
    (∃ x ∈ xs, x.reading = none ∧ s x = false ∧ t x = false) →
    ∀ ys, Feasible xs ys →
      (cells xs s).lower.1 * ys.length < ys.countP s * (cells xs s).lower.2 ∨
      ys.countP t * (cells xs t).upper.2 < (cells xs t).upper.1 * ys.length := incompatible

end Lexfold.Fractions
