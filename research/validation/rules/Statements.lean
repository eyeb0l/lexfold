/- The six claims an independent review of the arithmetic should reproduce. -/
import Boundaries

open Lexfold Lexfold.Review

example : ∀ a d, reading false false false a d = Tax.source a d := matchesOriginal
example : ∀ a d, (Tax.source a d ≠ reading true true false a d) ↔
    (a = d + 100000 ∧ 5 * d ≤ 4 * a) ∨
    (a ≥ d + 100000 ∧ 5 * d = 4 * a) := difference
example : ∀ a d, (Tax.source a d = true ∧ reading true false false a d = false ∧
    reading false true false a d = false) ↔
    a = 500000 ∧ d = 400000 := bothEqualities
example : ∀ c p g, panel c p g = (!c, !p, g) := answers
example : ∀ c p g c' p' g',
    panel c p g = panel c' p' g' ↔ c = c' ∧ p = p' ∧ g = g' := distinct
example : ∀ f : Bool → Bool → Bool → Bool × Bool,
    ¬ (∀ c p g c' p' g', f c p g = f c' p' g' → c = c' ∧ p = p' ∧ g = g') :=
  cannotUseTwo
