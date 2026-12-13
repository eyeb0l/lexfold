import Init

/-!
Which records can a reader leave out?

An editorial reconstruction of eight passages in [2026] UKSC 16.
The domain is candidate answers to six questions about the reasons.
No input describes the care or capacity of any living person.
-/
namespace Lexfold.Liberty

/-- One switch per passage. A switch records whether the reader has kept it. -/
structure File where
  bridge    : Bool  -- [40–41] keeping the old interpretation defeats competence
  summary   : Bool  -- [53(vii)–(viii)] overruling and competence
  first     : Bool  -- [203] guidance on MIG
  second    : Bool  -- [204] guidance on MEG
  reserved  : Bool  -- [205] opinion about P expressly reserved
  overrule  : Bool  -- [207] overruling
  minister  : Bool  -- [208] competence in respect of article 5
  revision  : Bool  -- [209] further revision required
  deriving Repr

/-- Six candidate answers. For P this records how someone might complete
an unanswered question. Neither value counts as a finding by the court. -/
structure Answers where
  unchanged : Bool  -- the earlier interpretation remains intact
  mig       : Bool  -- deprivation on the approach explained in 2026
  meg       : Bool
  p         : Bool
  competent : Bool  -- issuing the proposed code, on the referred question
  ready     : Bool  -- no further revision needed in light of the judgment
  deriving Repr

def full : File := ⟨true, true, true, true, true, true, true, true⟩

/-- Keep the direction of the conditional in [40–41]. The reservation in
[205] constrains neither value of p, so it has a separate record below. -/
def Fits (f : File) (a : Answers) : Prop :=
  (f.bridge → a.unchanged → ¬a.competent) ∧
  (f.summary → ¬a.unchanged ∧ a.competent) ∧
  (f.first → ¬a.mig) ∧
  (f.second → ¬a.meg) ∧
  (f.overrule → ¬a.unchanged) ∧
  (f.minister → a.competent) ∧
  (f.revision → ¬a.ready)

instance (f : File) (a : Answers) : Decidable (Fits f a) := by
  unfold Fits
  infer_instance

/-- A report that a question was expressly reserved is evidence in its own
right. Likewise a direct statement of overruling differs from an inference. -/
def marks (f : File) : Bool × Bool := (f.reserved, f.summary || f.overrule)

def SameAnswers (f : File) : Prop := ∀ a, Fits f a ↔ Fits full a

def SameRecord (f : File) : Prop := SameAnswers f ∧ marks f = marks full

/-- A simultaneous witness to missing information. Each switch left off
allows the corresponding answer to differ unless another passage fixes it. -/
def witness (f : File) (p : Bool) : Answers :=
  ⟨!(f.summary || f.overrule || (f.bridge && f.minister)), !f.first, !f.second,
   p, f.summary || f.minister, !f.revision⟩

theorem witnessFits (f : File) (p : Bool) : Fits f (witness f p) := by
  simp [Fits, witness]
  grind

theorem pUnanswered (f : File) (b : Bool) : ∃ a, Fits f a ∧ a.p = b := by
  exact ⟨witness f b, witnessFits f b, rfl⟩

theorem bothCompletions (f : File) (a : Answers) (b : Bool) :
    Fits f { a with p := b } ↔ Fits f a := by
  exact Iff.rfl

theorem reservationInvisible (f : File) (a : Answers) :
    Fits { f with reserved := false } a ↔ Fits { f with reserved := true } a := by
  exact Iff.rfl

theorem reservationVisible (f : File) :
    marks { f with reserved := false } ≠ marks { f with reserved := true } := by
  simp [marks]

theorem impliedChange (f : File) :
    (∀ a, Fits f a → ¬a.unchanged) ↔
    (f.overrule ∨ f.summary ∨ (f.bridge ∧ f.minister)) := by
  constructor
  · intro h
    have changed := h _ (witnessFits f false)
    simp [witness] at changed
    grind
  · intro evidence a fit
    unfold Fits at fit
    grind

theorem impliedCompetence (f : File) :
    (∀ a, Fits f a → a.competent) ↔ (f.summary ∨ f.minister) := by
  constructor
  · intro h
    simpa [witness] using h _ (witnessFits f false)
  · intro evidence a fit
    unfold Fits at fit
    grind

/-- Even with the earlier conditional, the bare overruling does not tell
the reader whether this particular draft is within the Minister's power. -/
theorem noConverse (b : Bool) :
    ∃ a, Fits ⟨true, false, false, false, false, true, false, false⟩ a ∧
      ¬a.unchanged ∧ a.competent = b := by
  exact ⟨⟨false, false, false, false, b, false⟩, by simp [Fits]⟩

theorem fullAnswers (a : Answers) :
    Fits full a ↔ ¬a.unchanged ∧ ¬a.mig ∧ ¬a.meg ∧ a.competent ∧ ¬a.ready := by
  simp [Fits, full]
  grind

theorem allAnswers (f : File) :
    SameAnswers f ↔ f.first ∧ f.second ∧ f.revision ∧
      (f.summary ∨ (f.minister ∧ (f.bridge ∨ f.overrule))) := by
  constructor
  · intro h
    have fits := (fullAnswers _).mp ((h _).mp (witnessFits f true))
    simp [witness] at fits
    grind
  · intro evidence a
    rw [fullAnswers]
    unfold Fits
    grind

theorem allRecords (f : File) :
    SameRecord f ↔ f.first ∧ f.second ∧ f.reserved ∧ f.revision ∧
      (f.summary ∨ (f.minister ∧ f.overrule)) := by
  unfold SameRecord
  rw [allAnswers]
  simp [marks, full]
  grind

/-- Paragraph 53 contains two points. Counting the points separately gives the
same answers and marks as retaining the corresponding final conclusions. -/
theorem splitSummary (f : File) :
    let together := { f with summary := true }
    let apart := { f with summary := false, overrule := true, minister := true }
    (∀ a, Fits together a ↔ Fits apart a) ∧ marks together = marks apart := by
  simp [Fits, marks]
  grind

end Lexfold.Liberty
