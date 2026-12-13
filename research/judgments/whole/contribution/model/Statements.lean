import Contribution

open Lexfold.Contribution

-- Expand the four entries so a missing or reordered field cannot pass silently.
private def allDates (b : Bool) (xs : List Event) :=
  (earlier b xs, later xs, paymentOnly xs, judicial xs)

-- State each claim separately. The test for a first day uses the original
-- records and quantifies over all possible rival days.
example : ∀ (xs : List Event) (d : Nat), later xs = some d ↔
    .agreement d ∈ xs ∧ ∀ t, .agreement t ∈ xs → d ≤ t := agreement_date

example : ∀ (b : Bool) (xs : List Event) (d : Nat), earlier b xs = some d ↔
    b = true ∧ .agreement d ∈ xs ∧ ∀ t, .agreement t ∈ xs → d ≤ t := original_date

example : ∀ (xs : List Event) (d : Nat), paymentOnly xs = some d ↔
    .payment d ∈ xs ∧ ∀ t, .payment t ∈ xs → d ≤ t := payment_date

example : ∀ (xs : List Event) (d : Nat), judicial xs = some d ↔
    (.agreement d ∈ xs ∨ .payment d ∈ xs) ∧
    ∀ t, (.agreement t ∈ xs ∨ .payment t ∈ xs) → d ≤ t := judicial_date

example : ∀ xs, judicial xs = none ↔ ∀ t, .agreement t ∉ xs ∧ .payment t ∉ xs := no_date

example : ∀ b xs, earlier b xs ≠ later xs ↔ b = false ∧ ∃ a, .agreement a ∈ xs := admission_change

example : ∀ xs, later xs = judicial xs ↔
    ∀ p, .payment p ∈ xs → ∃ a, .agreement a ∈ xs ∧ a ≤ p := agreement_shortcut

example : ∀ xs, paymentOnly xs = judicial xs ↔
    ∀ a, .agreement a ∈ xs → ∃ p, .payment p ∈ xs ∧ p ≤ a := payment_shortcut

example : ∀ b xs, earlier b xs = judicial xs ↔
    (b = true ∧ ∀ p, .payment p ∈ xs → ∃ a, .agreement a ∈ xs ∧ a ≤ p) ∨
    (b = false ∧ ∀ d, .agreement d ∉ xs ∧ .payment d ∉ xs) := original_shortcut

example : ∀ xs d, later xs = none ∧ judicial xs = some d ↔
    (∀ a, .agreement a ∉ xs) ∧ paymentOnly xs = some d := missing_agreement

example : ∀ xs a p, later xs = some a → paymentOnly xs = some p →
    judicial xs = some (min a p) ∧ (judicial xs ≠ some a ↔ p < a) ∧
      (judicial xs ≠ some p ↔ a < p) := both_dates

example : ∀ (xs : List Event) (p : Nat), .payment p ∈ xs →
    (∀ t, .payment t ∈ xs → t = p) →
    judicial xs = some ((later xs).elim p (fun a => min a p)) := one_payment

example : ∀ (f : Bool → List Nat → Option Nat) (b : Bool) (p q : Nat), p ≠ q →
    f b [] ≠ judicial [.payment p] ∨ f b [] ≠ judicial [.payment q] := hidden_payment

example : ∀ (b : Bool) (xs ys : List Event),
    (∀ d, .agreement d ∈ xs ↔ .agreement d ∈ ys) →
    (∀ d, .payment d ∈ xs ↔ .payment d ∈ ys) →
    allDates b xs = allDates b ys := same_evidence

example : ∀ (b : Bool) (xs ys : List Event), xs.Perm ys →
    allDates b xs = allDates b ys := reorder

example : ∀ (b : Bool) (xs : List Event) (e : Event), e ∈ xs →
    allDates b (e :: xs) = allDates b xs := repeat_record

example : ∀ (b : Bool) (xs : List Event) (d : Nat),
    allDates b (.offer d :: xs) = allDates b xs ∧
    allDates b (.note d :: xs) = allDates b xs := offer_or_note
