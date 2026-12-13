/- The claim is written separately from the generator and appended after the
   captured rows. All 67 document markers participate, including 23 empty files. -/
namespace Lexfold.Annual
open Lexfold.Certificate

theorem annual :
    (scan captures start).doc = 67 ∧
    (scan captures start).counts = {
      nonempty := 44
      links := 19542
      schedules := 6364
      quoted := 8660
      pairs := 4550
      split := 11
      selves := 659
      outside := 40
      quotedPairs := 2247
      quotedSplit := 4
      quotedSelves := 1
      quotedOutside := 1
      valid := true } :=
  ⟨congrArg State.doc checked, congrArg State.counts checked⟩

#print axioms Lexfold.Annual.annual
end Lexfold.Annual
