import Opening

open Lexfold.Fractions Lexfold.Opening

-- Expand the application claims without using Report or Margin.
private def expected (rows : List Row) (population first second : Nat)
    (a b c d e f : Share) (missMin gap : Nat) : Prop :=
  let xs := rows.map entry
  xs.length = population ∧ xs.countP narrow = first ∧ xs.countP wide = second ∧
  Sharp xs (fun ys => ys.countP narrow) a b ∧
  Sharp xs (fun ys => ys.countP wide) c d ∧
  Sharp xs (fun ys => ys.countP wide - ys.countP narrow) e f ∧
  (∀ ys, Choice xs ys →
    (a.1 ≤ ys.countP narrow ∧ ys.countP narrow ≤ b.1) ∧
    (c.1 ≤ ys.countP wide ∧ ys.countP wide ≤ d.1) ∧
    (ys.countP narrow + e.1 ≤ ys.countP wide ∧
      ys.countP wide ≤ ys.countP narrow + f.1) ∧
    ys.countP wide + missMin ≤ ys.length) ∧
  (∀ ys, Choice xs ys →
    ys.countP wide * xs.countP narrow + gap ≤ ys.countP narrow * xs.countP wide) ∧
  (∃ ys, Choice xs ys ∧
    ys.countP wide * xs.countP narrow + gap = ys.countP narrow * xs.countP wide)

/-- The statement is locked independently of the definition of Margin. -/
example : ∀ (xs : List Judgment) (s t : Search) (d : Nat),
    (∀ x ∈ xs, s x = true → t x = true) →
    0 < xs.countP s → xs.countP s ≤ xs.countP t →
    ((cells xs (extra s t)).h + (cells xs (extra s t)).u) * xs.countP s + d =
      (cells xs s).h * (xs.countP t - xs.countP s) →
    0 < xs.countP t ∧
    (∀ ys, Choice xs ys →
      ys.countP t * xs.countP s + d ≤ ys.countP s * xs.countP t) ∧
    (∃ ys, Choice xs ys ∧
      ys.countP t * xs.countP s + d = ys.countP s * xs.countP t) := least_margin

example : expected rows2025 49 6 21
    (6, 23) (6, 18) (10, 20) (13, 21) (4, 20) (7, 21) 8 48 := primary

example : expected rows2024 43 8 26
    (6, 26) (7, 25) (15, 24) (18, 27) (9, 25) (11, 26) 9 20 := previous

example : expected rows2026 38 12 20
    (8, 17) (8, 15) (9, 17) (9, 15) (1, 17) (1, 15) 6 52 := through_december_first

example : expected (rows2024 ++ rows2025 ++ rows2026) 130 26 67
    (20, 66) (21, 58) (34, 61) (40, 63) (14, 62) (19, 62) 23 326 := combined
