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


/-!
A question about documents. Which of these judicial accounts support an
entry by an event cut-off, if we only cite judgments dated by a second day?
A later account of an earlier decision keeps both decisions and both dates.
A missing entry says nothing about the law. The dates refer to decisions,
independently of when the documents were published or discovered.
-/
namespace History

inductive Action where
  | states | approves | rejects | applies | reports | questions | explains
  | follows | reverses
  deriving DecidableEq, Repr

structure Entry where
  point : String
  actor : String
  occurred : Nat
  witness : String
  dated : Nat
  action : Action
  target : Option String
  deriving DecidableEq, Repr

def view (rows : List Entry) (eventsBy evidenceBy : Nat) : List Entry :=
  rows.filter fun r => decide (r.occurred ≤ eventsBy ∧ r.dated ≤ evidenceBy)

theorem in_view (rows : List Entry) (r : Entry) (eventsBy evidenceBy : Nat) :
    r ∈ view rows eventsBy evidenceBy ↔
      r ∈ rows ∧ r.occurred ≤ eventsBy ∧ r.dated ≤ evidenceBy := by
  simp [view]

/-- The exact gap between a retrospective account and a contemporary one,
    for any collection of documents and any pair of dates. -/
theorem later_evidence (rows : List Entry) (r : Entry) (day review : Nat) :
    (r ∈ view rows day review ∧ r ∉ view rows day day) ↔
      r ∈ rows ∧ r.occurred ≤ day ∧ day < r.dated ∧ r.dated ≤ review := by
  simp only [in_view]
  constructor
  · rintro ⟨⟨mem, event, seen⟩, missed⟩
    exact ⟨mem, event, Nat.lt_of_not_le (fun h => missed ⟨mem, event, h⟩), seen⟩
  · rintro ⟨mem, event, late, seen⟩
    exact ⟨⟨mem, event, seen⟩, fun h => Nat.not_le.mpr late h.2.2⟩

/-- Which actions does the record attribute to this decision on this point? -/
def actions (rows : List Entry) (actor point : String) : List Action :=
  (rows.filter fun r => decide (r.actor = actor ∧ r.target = some point)).map Entry.action

theorem relevant_action (rows : List Entry) (actor point : String) (a : Action) :
    a ∈ actions rows actor point ↔
      ∃ r ∈ rows, (r.actor = actor ∧ r.target = some point) ∧ r.action = a := by
  simp [actions, and_assoc]

/-- Which actions on this point does the record use this judgment to support? -/
def supported_actions (rows : List Entry) (source point : String) : List Action :=
  (rows.filter fun r => decide (r.witness = source ∧ r.target = some point)).map Entry.action

theorem relevant_support (rows : List Entry) (source point : String) (a : Action) :
    a ∈ supported_actions rows source point ↔
      ∃ r ∈ rows, (r.witness = source ∧ r.target = some point) ∧ r.action = a := by
  simp [supported_actions, and_assoc]

-- verify.py compares the following 16 judicial entries against records.json.
-- Columns are point, acting decision, event day, supporting judgment,
-- supporting judgment day, editorial action and target.
def entries : List Entry := [
  ⟨"bear-link", "bear", 735541, "bear", 735541, .states, none⟩,
  ⟨"bear-gap", "bear", 735541, "bear", 735541, .states, none⟩,
  ⟨"agnew-route", "agnew", 738797, "agnew", 738797, .states, none⟩,
  ⟨"agnew-link", "agnew", 738797, "agnew", 738797, .approves, some "bear-link"⟩,
  ⟨"agnew-gap", "agnew", 738797, "agnew", 738797, .rejects, some "bear-gap"⟩,
  ⟨"demello-transfer", "demello", 738995, "demello", 738995, .applies, some "agnew-gap"⟩,
  ⟨"deksne-report", "deksne", 739174, "deksne", 739174, .reports, some "agnew-gap"⟩,
  ⟨"afshar-appeal", "afshar", 739721, "afshar", 739721, .questions, some "wages-limit"⟩,
  ⟨"rothwell-damage", "rothwell", 732966, "axa", 734422, .states, none⟩,
  ⟨"axa-scope", "axa", 734422, "axa", 734422, .explains, some "rothwell-damage"⟩,
  ⟨"odonnell-reading", "odonnell", 737647, "odonnell", 737647, .states, none⟩,
  ⟨"jwanczuk-follow", "jwanczuk-ewca", 738804, "jwanczuk", 739575, .follows, some "odonnell-reading"⟩,
  ⟨"jwanczuk-practice", "jwanczuk", 739575, "jwanczuk", 739575, .rejects, some "jwanczuk-follow"⟩,
  ⟨"jwanczuk-merits", "jwanczuk", 739575, "jwanczuk", 739575, .reverses, some "jwanczuk-follow"⟩,
  ⟨"augustine-facts", "augustine", 739840, "augustine", 739840, .explains, none⟩,
  ⟨"augustine-test", "augustine", 739840, "augustine", 739840, .states, none⟩
]

-- 1 January 2025 as the historical cut-off, 13 December 2026 as the review.
def baseline : Nat := 739252
def review : Nat := 739963

theorem later_account_at_baseline :
    (view entries baseline baseline).length = 10 ∧
    (view entries baseline review).length = 11 ∧
    ((view entries baseline review).filter fun r =>
       decide (baseline < r.dated)).map Entry.point = ["jwanczuk-follow"] := by
  decide

/-- The same Supreme Court judgment supports an earlier court's action
    and two further actions of its own. Use the full list for both queries. -/
theorem jwanczuk_attribution :
    supported_actions entries "jwanczuk" "odonnell-reading" = [.follows] ∧
    actions entries "jwanczuk" "odonnell-reading" = [] ∧
    actions entries "jwanczuk-ewca" "odonnell-reading" = [.follows] ∧
    ((entries.filter fun r => decide (r.target = some "odonnell-reading")).map
      Entry.actor) = ["jwanczuk-ewca"] ∧
    actions entries "jwanczuk" "jwanczuk-follow" = [.rejects, .reverses] := by
  decide

theorem agnew_on_bear :
    actions (view entries baseline baseline) "agnew" "bear-link" = [.approves] ∧
    actions (view entries baseline baseline) "agnew" "bear-gap" = [.rejects] := by
  decide

/-- No one action for this pair of cases can reproduce both answers. -/
theorem no_single_action :
    ¬ ∃ a : Action,
      actions (view entries baseline baseline) "agnew" "bear-link" = [a] ∧
      actions (view entries baseline baseline) "agnew" "bear-gap" = [a] := by
  rw [agnew_on_bear.1, agnew_on_bear.2]
  simp

#print axioms in_view
#print axioms later_evidence
#print axioms relevant_action
#print axioms relevant_support
#print axioms later_account_at_baseline
#print axioms jwanczuk_attribution
#print axioms agnew_on_bear
#print axioms no_single_action

end History
