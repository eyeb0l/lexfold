import Init

/-!
Section 4(2)–(3) in 2009 asp 4 and 2011 c 28 (NI), as enacted.
Each section 4(3) preserves claims already settled or proceedings already
determined. Both exceptions use the day on which section 4(2) commenced.

Assume the applicable law and the status of each relevant event are given.
We answer only whether the exception applies, never the merits of a claim.
-/
namespace Savings

/-- A known date is the first qualifying date for this claim or proceeding.
    Absence establishes no such event before the cut-off. Missing evidence
    establishes neither absence nor a date. -/
inductive Evidence where
  | absent
  | dated (day : Nat)
  | missing
  deriving DecidableEq, Repr

inductive Answer where
  | notInForce
  | excepted
  | notExcepted
  | unresolved
  deriving DecidableEq, Repr

def before (start : Nat) : Evidence → Bool
  | .dated day => decide (day < start)
  | _ => false

/-- Even if one file is missing, the other can establish an exception. -/
def answer (start asOf : Nat) (settled determined : Evidence) : Answer :=
  if asOf < start then .notInForce
  else if before start settled || before start determined then .excepted
  else if settled = .missing ∨ determined = .missing then .unresolved
  else .notExcepted

theorem commencement (start asOf : Nat) (settled determined : Evidence) :
    answer start asOf settled determined = .notInForce ↔ asOf < start := by
  unfold answer
  split
  · simp_all
  split
  · simp_all
  split <;> simp_all

theorem prior_event (start asOf : Nat) (settled determined : Evidence) :
    answer start asOf settled determined = .excepted ↔
      start ≤ asOf ∧ (before start settled = true ∨ before start determined = true) := by
  by_cases active : start ≤ asOf
  · cases hs : before start settled <;> cases hd : before start determined <;>
      simp [answer, Nat.not_lt.mpr active, active, hs, hd]
    split <;> simp
  · simp [answer, Nat.lt_of_not_le active, active]

theorem missing_file (start asOf : Nat) (settled determined : Evidence)
    (active : start ≤ asOf) (noSettlement : before start settled = false)
    (noDetermination : before start determined = false) :
    answer start asOf settled determined = .unresolved ↔
      settled = .missing ∨ determined = .missing := by
  by_cases h : settled = .missing ∨ determined = .missing <;>
    simp only [answer, Nat.not_lt.mpr active, noSettlement, noDetermination, h] <;> decide

theorem same_day (start asOf : Nat) (active : start ≤ asOf) :
    answer start asOf (.dated start) (.dated start) = .notExcepted := by
  simp [answer, before, Nat.not_lt.mpr active]

/-- For a known settlement and no determination, the two results differ
    exactly on a half-open interval, once both provisions have commenced. -/
theorem interval (earlier later asOf day : Nat)
    (ordered : earlier ≤ later) (active : later ≤ asOf) :
    (answer earlier asOf (.dated day) .absent ≠
     answer later asOf (.dated day) .absent) ↔ earlier ≤ day ∧ day < later := by
  have first := Nat.le_trans ordered active
  simp [answer, before, Nat.not_lt.mpr active, Nat.not_lt.mpr first]
  split <;> split <;> simp_all <;> omega

/-- The same comparison holds for proceedings determined without a settlement. -/
theorem interval_determination (earlier later asOf day : Nat)
    (ordered : earlier ≤ later) (active : later ≤ asOf) :
    (answer earlier asOf .absent (.dated day) ≠
     answer later asOf .absent (.dated day)) ↔ earlier ≤ day ∧ day < later := by
  simpa [answer, before] using interval earlier later asOf day ordered active

-- Proleptic Gregorian ordinals. The Python audit binds the two constants
-- to article 2 of SSI 2009/172 and article 2 of SR 2011/409 respectively.
def scotland : Nat := 733575
def northernIreland : Nat := 734485
def july2010 : Nat := 733954
def baseline : Nat := 739252

theorem two_dates (day : Nat) :
    (answer scotland baseline (.dated day) .absent ≠
     answer northernIreland baseline (.dated day) .absent) ↔
    733575 ≤ day ∧ day < 734485 := by
  exact interval scotland northernIreland baseline day (by decide) (by decide)

theorem example_2010 :
    answer scotland baseline (.dated july2010) .absent = .notExcepted ∧
    answer northernIreland baseline (.dated july2010) .absent = .excepted := by
  decide

#print axioms commencement
#print axioms prior_event
#print axioms missing_file
#print axioms same_day
#print axioms interval
#print axioms interval_determination
#print axioms two_dates
#print axioms example_2010

end Savings
