import Liberty

namespace Lexfold.Liberty

-- A change to the domain or either side of an equivalence must trigger review.
example : ∀ f p, Fits f (witness f p) := witnessFits

example : ∀ f b, ∃ a, Fits f a ∧ a.p = b := pUnanswered

example : ∀ f a b, Fits f { a with p := b } ↔ Fits f a := bothCompletions

example : ∀ (f : File) a, Fits { f with reserved := false } a ↔
    Fits { f with reserved := true } a := reservationInvisible

example : ∀ (f : File), marks { f with reserved := false } ≠
    marks { f with reserved := true } := reservationVisible

example : ∀ f, (∀ a, Fits f a → ¬a.unchanged) ↔
    (f.overrule ∨ f.summary ∨ (f.bridge ∧ f.minister)) := impliedChange

example : ∀ f, (∀ a, Fits f a → a.competent) ↔ (f.summary ∨ f.minister) :=
  impliedCompetence

example : ∀ b, ∃ a, Fits ⟨true, false, false, false, false, true, false, false⟩ a ∧
    ¬a.unchanged ∧ a.competent = b := noConverse

example : ∀ a, Fits full a ↔
    ¬a.unchanged ∧ ¬a.mig ∧ ¬a.meg ∧ a.competent ∧ ¬a.ready := fullAnswers

example : ∀ f, SameAnswers f ↔ f.first ∧ f.second ∧ f.revision ∧
    (f.summary ∨ (f.minister ∧ (f.bridge ∨ f.overrule))) := allAnswers

example : ∀ f, SameRecord f ↔ f.first ∧ f.second ∧ f.reserved ∧ f.revision ∧
    (f.summary ∨ (f.minister ∧ f.overrule)) := allRecords

example : ∀ (f : File),
    (∀ a, Fits { f with summary := true } a ↔
      Fits { f with summary := false, overrule := true, minister := true } a) ∧
    marks { f with summary := true } =
      marks { f with summary := false, overrule := true, minister := true } := splitSummary

end Lexfold.Liberty
