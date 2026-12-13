import Membership

open Lexfold.Membership

-- Require each complete claim independently, including the premises, exceptions
-- and witnesses. The executable checks also test the underlying definitions.
example : ∀ f q m, q ≤ f → m ≤ q → premises f q →
    (membership f q m ↔ enough f m) := sufficient_number

example : ∀ f q, q ≤ f → premises f q →
    minimum f ≤ q ∧ ∀ m ≤ q, membership f q m ↔ minimum f ≤ m := lower_bound

example : ∀ f q m, q ≤ f → m ≤ q → ((membership f q m ∧ ¬ enough f m) ↔
    (f = 0 ∧ q = 0 ∧ m = 0) ∨ (1 ≤ f ∧ f ≤ 2 ∧ q = 1 ∧ m = 1) ∨
    (5 ≤ f ∧ q = 2 ∧ m = 2)) := outside

example : ∀ f q m, m ≤ q → enough f m → membership f q m := converse

example : ∀ f q m, q ≤ f → m ≤ q → premises f q →
    (byFlats f m ↔ membership f q m) := two_flats

example : ∀ f q m, q ≤ f → m ≤ q → premises f q →
    ((f ≤ 2 * m ∧ ¬ membership f q m) ↔ f = 2 ∧ q = 2 ∧ m = 1) := half_alone

example : ∀ f q m, q ≤ f → membership f q m → shorthand q m := one_way

example : ∀ f q m, (shorthand q m ∧ ¬ membership f q m) ↔
    q ≠ 2 ∧ q ≤ 2 * m ∧ 2 * m < f := changed

example : ∀ f q m, q ≤ f → m ≤ q → premises f q → f ≤ 5 →
    ((shorthand q m ∧ ¬ membership f q m) ↔ f = 5 ∧ q = 4 ∧ m = 2) := first_case

example : ∀ f q, q ≤ f → premises f q →
    ((∀ m ≤ q, membership f q m ↔ shorthand q m) ↔
      q = 2 ∨ f = q ∨ (f = q + 1 ∧ f % 2 = 0)) := always_agree

example : ∀ f, 4 ≤ f →
    (∀ q m, q ≤ f → m ≤ q → premises f q → shorthand q m →
      minimum f - m ≤ (f + 1) / 2 - (f + 2) / 3) ∧
    (∃ q m, q ≤ f ∧ m ≤ q ∧ premises f q ∧ shorthand q m ∧
      minimum f - m = (f + 1) / 2 - (f + 2) / 3) := greatest_gap

example : ∀ k, 0 < k → premises (6 * k) (4 * k) ∧ shorthand (4 * k) (2 * k) ∧
    ¬ membership (6 * k) (4 * k) (2 * k) ∧ minimum (6 * k) - 2 * k = k := any_gap

example : ∀ f q r m, m ≤ q → q ≤ r → (premises f q ∧ membership f q m) →
    premises f r ∧ membership f r m := later_evidence

example : ∀ q r m, 2 < q → q ≤ r →
    ((shorthand q m ∧ ¬ shorthand r m) ↔ q ≤ 2 * m ∧ 2 * m < r) := reverse_direction
