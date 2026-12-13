/- Signatures checked in addition to the named declarations in the export. -/
import Dates

open Lexfold.Departure

example : ∀ c t, readDates c t (.country,.prison) = (false,false) ↔
    spans c t := neither

example : ∀ c t, ordered t → readDates c t (.country,.prison) ≠ (true,true) := never_both

example : ∀ c t, ordered t → ∀ x y, readDates c t x = readDates c t y ↔
    x = y ∨ ¬spans c t := comparisons

example : ∀ c rows, (∀ t ∈ rows, ordered t) →
    (separates c rows ↔ ∃ t ∈ rows, spans c t) := distinguishing

example : ∀ c, ∃ x y : Selection, x ≠ y ∧ ∀ t,
    (readDates c t x).2 = (readDates c t y).2 := later_alone

example : ∀ p c n, 0 < p → (missingExit p c n = true ↔
    ∃ u v, fits p u n ∧ fits p v n ∧ u < c ∧ c ≤ v) := exit_unknown

example : ∀ u c n, missingPrison u c n = true ↔
    ∃ p q, fits p u n ∧ fits q u n ∧ p < c ∧ c ≤ q := prison_unknown

example : ∀ x, possible x →
    x.back ≤ candidate x ∧ candidate x - x.back + 1 = balance x := inclusive

example : ∀ x, possible x → candidate x = (deferred x).1 := coincide

example : ∀ x, possible x → (capped x).1 ≤ (deferred x).1 ∧
    (deferred x).1 - (capped x).1 = delay x - (x.expiry - x.release) := difference

example : ∀ x, possible x → ((capped x).1 = (deferred x).1 ↔
    delay x ≤ x.expiry - x.release) := same_release

example : ∀ x, possible x → (capped x = deferred x ↔ x.back = x.out + 1) := same_pair

example : ∀ p, 0 < p → ∃ x, possible x ∧ x.out = p ∧
    (capped x).1 = (deferred x).1 ∧ (capped x).2 ≠ (deferred x).2 := hidden

example : ∀ p n, 0 < p → 0 < n → ∃ x, possible x ∧ x.out = p ∧
    (deferred x).1 = (capped x).1 + n := visible
