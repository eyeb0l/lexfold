import Init

/-!
The first question attaches to one offence. The second attaches to the group
dealt with by the court. Dates are ordered natural numbers with no arithmetic
on the gaps between them. The date constants below use YYYYMMDD.

Section 2 of the Sentencing Act 2020 and DR-SENT-01. An occasion is either a
dealing for that offence or a later dealing in relation to its sentence. The
historical conviction is stipulated and associated with the correct offence.
-/
namespace Lexfold.Entry

inductive Occasion where
  | offence
  | sentence
  deriving DecidableEq, Repr

inductive Result where
  | beforeModel
  | missing
  | impossible
  | preserved (under : Occasion)
  | notExcluded
  deriving DecidableEq, Repr

def codeStart : Nat := 20201201

/-- Apply the initial exclusion, each saving and the protection against a
deeming provision taking a case back out. A deemed date is never evidence of
the original date when that date is unknown. -/
def source (atDay : Nat) (date : Option Nat) (act : Occasion) (asNew : Bool) : Result :=
  if atDay < codeStart then .beforeModel
  else match date with
  | none => .missing
  | some d =>
    if d > atDay then .impossible
    else
      let considered := if asNew then atDay else d
      let continued := considered < codeStart ∨ (asNew = true ∧ d < codeStart)
      match act with
      | .offence => if continued then .preserved .offence else .notExcluded
      | .sentence => if continued then .preserved .sentence else .notExcluded

/-- The redraft uses the original conviction to decide the positive saving. -/
def draft (atDay : Nat) (date : Option Nat) (act : Occasion) : Result :=
  if codeStart ≤ atDay then
    match date with
    | some d =>
      if d ≤ atDay then
        if d < codeStart then .preserved act else .notExcluded
      else .impossible
    | none => .missing
  else .beforeModel

theorem restatement (day : Nat) (date : Option Nat) (act : Occasion) (asNew : Bool) :
    source day date act asNew = draft day date act := by
  by_cases active : codeStart ≤ day
  · have over : ¬day < codeStart := Nat.not_lt.mpr active
    cases date with
    | none => simp [draft,source,active,over]
    | some d =>
      by_cases ok : d ≤ day
      · have within : ¬d > day := Nat.not_lt.mpr ok
        cases act <;> cases asNew <;> simp [source,draft,active,over,ok,within]
      · have bad : d > day := Nat.lt_of_not_ge ok
        simp [source,draft,active,over,bad,ok]
  · have early : day < codeStart := Nat.lt_of_not_ge active
    simp [source,draft,early,active]

theorem original_controls (day d : Nat) (act : Occasion) (asNew : Bool)
    (h : codeStart ≤ day) (valid : d ≤ day) :
    source day (some d) act asNew = .preserved act ↔ d < codeStart := by
  rw [restatement]
  by_cases old : d < codeStart <;> simp [draft,h,valid,old]

theorem unknown_date (day : Nat) (act : Occasion) (asNew : Bool) (h : codeStart ≤ day) :
    source day none act asNew = .missing := by
  rw [restatement]
  simp [draft,h]

/-- Even at one hearing, with the same kind of dealing, one answer cannot
be given to two counts on different sides of the gate. -/
theorem no_single_answer (day a b : Nat) (act : Occasion) (asNew : Bool)
    (old : a < codeStart) (recent : codeStart ≤ b) (valid : b ≤ day) :
    ¬ ∃ v, source day (some a) act asNew = v ∧ source day (some b) act asNew = v := by
  have active := Nat.le_trans recent valid
  have earlier : a ≤ day := Nat.le_trans (Nat.le_of_lt old) active
  have fresh : ¬b < codeStart := Nat.not_lt.mpr recent
  simp [restatement,draft,active,valid,earlier,old,fresh]

end Lexfold.Entry

/-!
For comparison only. Select the vintage of the schedule for the study's
restricted group of offences. An adult at each offence, one ordinary
conditional discharge category, dates from 28 June 2019 through the baseline.
Neither the fact of liability nor the amount to be paid is decided here.
-/
namespace Lexfold.Charge

def april : Nat := 20200414
def june : Nat := 20220616

/-- Single-offence and multiple-offence exceptions as separate branches. -/
def saved (boundary first : Nat) (rest : List Nat) : Bool :=
  match rest with
  | [] => decide (first < boundary)
  | d :: ds => (first::d::ds).any (fun n => decide (n < boundary))

/-- Version indices 0, 1, 2 mean the 2019, 2020 and 2022 schedules. -/
def reading (first : Nat) (rest : List Nat) : Nat :=
  if saved june first rest then
    if saved april first rest then 0 else 1
  else 2

def earliest : Nat → List Nat → Nat
  | first, [] => first
  | first, d::ds => min first (earliest d ds)

def vintage (day : Nat) : Nat :=
  if day < april then 0 else if day < june then 1 else 2

theorem any_early (boundary first : Nat) (rest : List Nat) :
    saved boundary first rest = true ↔ earliest first rest < boundary := by
  induction rest generalizing first with
  | nil => simp [saved,earliest]
  | cons d ds ih =>
    have step : saved boundary first (d :: ds) =
        (decide (first < boundary) || saved boundary d ds) := by
      cases ds <;> simp [saved]
    rw [step, Bool.or_eq_true, decide_eq_true_eq, ih, earliest]
    omega

theorem earliest_controls (first : Nat) (rest : List Nat) :
    reading first rest = vintage (earliest first rest) := by
  have order : april < june := by decide
  simp only [reading,any_early,vintage]
  split <;> split <;> simp_all <;> omega

theorem monotone (a b : Nat) (ordered : a ≤ b) : vintage a ≤ vintage b := by
  unfold vintage
  repeat
    first | split | omega

theorem add_count (extra first : Nat) (rest : List Nat) :
    reading extra (first::rest) = min (vintage extra) (reading first rest) := by
  rw [earliest_controls,earliest_controls,earliest]
  rcases Nat.le_total extra (earliest first rest) with h|h
  · rw [Nat.min_eq_left h,Nat.min_eq_left (monotone _ _ h)]
  · rw [Nat.min_eq_right h,Nat.min_eq_right (monotone _ _ h)]

/-- A closed interval for the earliest date is enough *exactly* when its
endpoints give the same version. Neither end may be dropped. -/
theorem interval_exact (lo hi : Nat) (ordered : lo ≤ hi) :
    (∀ d, lo ≤ d → d ≤ hi → vintage d = vintage lo) ↔ vintage lo = vintage hi := by
  constructor
  · intro stable
    exact (stable hi ordered (Nat.le_refl _)).symm
  · intro same d lower upper
    have a := monotone lo d lower
    have b := monotone d hi upper
    omega

/-- A minimum *conviction* date cannot replace the minimum offence date.
The witness fixes the conviction and the hearing for both files. -/
theorem same_conviction :
    Entry.source 20201202 (some 20201201) .offence false = .notExcluded ∧
    reading 20200413 [] = 0 ∧ reading 20200414 [] = 1 ∧
    reading 20200414 [20200413] = 0 ∧ reading 20200413 [20200414] = 0 := by
  decide

end Lexfold.Charge
