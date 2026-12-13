/- Check the public propositions independently of the generator and proofs. -/
import Certificate

open Lexfold.Certificate Lexfold.Annual

example : ∀ {a b : Nat} {x y : Span} (t : Forest a b), t.Has x → t.Has y →
    (encloses x.enter x.leave y.enter y.leave = true ↔ t.Above x y) := @Lexfold.Certificate.Forest.nested_iff

example : ∀ {a b : Nat} {x y : Span} (t : Forest a b), t.Has x → t.Has y →
    (x.leave + 1 = y.enter ↔ t.Follows x y) := @Lexfold.Certificate.Forest.adjacent_iff

example : (scan captures start).doc = 67 ∧
    (scan captures start).counts = {
      nonempty := 44, links := 19542, schedules := 6364, quoted := 8660,
      pairs := 4550, split := 11, selves := 659, outside := 40,
      quotedPairs := 2247, quotedSplit := 4, quotedSelves := 1, quotedOutside := 1,
      valid := true } := Lexfold.Annual.annual
