import Holdings
open Lexfold.Membership Lexfold.Holdings

example : ∀ r : Flat, represented r + partialOnly r + additional r = (names r).length := one_flat

example : ∀ b : Block, tally represented b ≤ tally present b ∧ tally present b ≤ b.length := bounded

example : ∀ b : Block, tally represented b + tally partialOnly b + tally additional b =
    (entries b).length := accounted

example : ∀ xs : List Nat, people xs + repeats xs = xs.length := repeated

example : ∀ b : Block, tally represented b + tally additional b + tally partialOnly b =
    people (entries b) + repeats (entries b) := balance

example : ∀ b : Block, tally represented b < people (entries b) ↔
    repeats (entries b) < tally additional b + tally partialOnly b := headcount_high

example : ∀ b : Block, people (entries b) < tally represented b ↔
    tally additional b + tally partialOnly b < repeats (entries b) := headcount_low

example : ∀ b : Block, premises b.length (tally present b) →
    (supported b ↔ threshold b ≤ tally represented b) := required

example : ∀ b : Block, premises b.length (tally present b) →
    (supported b ↔ enough b.length (tally represented b)) := enough_agrees

example : ∀ b : Block, premises b.length (tally present b) →
    ((supported b ↔ threshold b ≤ people (entries b)) ↔
     (threshold b ≤ min (tally represented b) (people (entries b)) ∨
      max (tally represented b) (people (entries b)) < threshold b)) := wrong_headcount

example : ∀ b : Block, premises b.length (tally present b) →
    ((threshold b ≤ tally represented b + tally partialOnly b ∧ ¬ supported b) ↔
     (tally represented b < threshold b ∧
      threshold b - tally represented b ≤ tally partialOnly b)) := partial_credit
