/-
An independent list of propositions. Changing a proof to establish a special
case must leave a type error here, even if the shortened proof still checks.
-/
import Claims
open Lexfold.Clocks

example : ∀ bits : List Bool, Valid (weekday bits) (first bits) := replayValid
#print axioms Lexfold.Clocks.replayValid

section
open Service

example : ∀ {days : Days} {roll : Roll}, Valid days roll →
    ∀ (m : Method) (d sec sent : Nat),
      table days roll m d sec sent = draft days roll m d sec sent := restatement
#print axioms Lexfold.Clocks.Service.restatement

example : ∀ {days : Days} {roll : Roll}, Valid days roll → ∀ d : Nat,
    (claim roll d = draft days roll .post d 0 d ↔ days (d + 1) = true) ∧
    (days (d + 1) = false →
      draft days roll .post d 0 d < claim roll d ∧
      claim roll d = roll (draft days roll .post d 0 d + 1)) := claimGap
#print axioms Lexfold.Clocks.Service.claimGap

example : ∀ {days : Days} {roll : Roll}, Valid days roll → ∀ d sec : Nat,
    draft days roll .electronic d sec d = d ↔ days d = true ∧ sec < 59400 := emailToday
#print axioms Lexfold.Clocks.Service.emailToday
end

section
open Review

example : ∀ {days : Days} {roll : Roll}, Valid days roll → ∀ t a n : Nat,
    a ≤ ordinal roll t (n + 1) ↔ intervening days t a ≤ n := ordinalCut
#print axioms Lexfold.Clocks.Review.ordinalCut

example : ∀ {days : Days} {roll : Roll}, Valid days roll → ∀ t a : Nat,
    source roll t a = draft days t a := restatement
#print axioms Lexfold.Clocks.Review.restatement

example : ∀ {days : Days} {roll : Roll}, Valid days roll → ∀ t a : Nat,
    elapsedTest days t a ≠ source roll t a ↔
      intervening days t a = 40 ∧ days a = false := elapsedGap
#print axioms Lexfold.Clocks.Review.elapsedGap

example : ∀ {a b : Days} {ra rb : Roll}, Valid a ra → Valid b rb →
    (∀ d, a d = true → b d = true) → ∀ t n : Nat,
    ordinal rb t n ≤ ordinal ra t n := restrictDays
#print axioms Lexfold.Clocks.Review.restrictDays

example : ∀ {days : Days} {roll altered : Roll}, Valid days roll →
    ∀ h : Nat, Valid (close days h) altered → ∀ t n : Nat,
      ordinal altered t (n + 1) =
        if t < h ∧ h ≤ ordinal roll t (n + 1) ∧ days h = true
        then ordinal roll t (n + 2) else ordinal roll t (n + 1) := singleClosure
#print axioms Lexfold.Clocks.Review.singleClosure
end
