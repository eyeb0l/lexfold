/-
One certificate, one return, one accounting period. A day is a positive
Gregorian ordinal on replay. The theorems also cover arbitrary naturals.
See README.md for the reading of each input and the limits of the model.
-/
import Init

namespace Lexfold.Timing

inductive Regime where
  | former | transition | ordinary
  deriving DecidableEq, Repr

-- Finance Act 2025 s 27(14) and (15). The first argument is the claim date.
def regime (claim start : Nat) : Regime :=
  if claim < 739330 then .former
  else if start ≤ 739189 then .transition
  else .ordinary

-- Distinguish the old instant at the end from the last day in the transition.
-- The daily calendar below makes them coincide. This table need not do so.
def timeTest (r : Regime) (atClose lastDay filed : Bool) : Bool :=
  match r with
  | .former => atClose
  | .transition => filed || lastDay
  | .ordinary => filed

inductive Phase where
  | pre | completed | abandoned
  deriving DecidableEq

inductive Form where
  | interim | final
  deriving DecidableEq

def proper : Phase → Form → Bool
  | .pre, .interim | .completed, .final | .abandoned, _ => true
  | _, _ => false

-- The day of an event is the first day out of effect. A direction here
-- preserves prior effect for this period. It supplies no further days.
inductive Event where
  | none
  | expiry (day : Nat)
  | supersession (day : Nat)
  | revocation (day : Nat) (preserved : Bool)
  deriving DecidableEq

def Event.byDay : Event → Nat → Bool
  | .none, _ => false
  | .expiry d, t | .supersession d, t | .revocation d _, t => decide (d ≤ t)

def Event.erases : Event → Bool
  | .revocation _ false => true
  | _ => false

-- Former (6) to (8). Interim supersession by a final certificate is excepted.
def Event.oldGround : Event → Bool
  | .expiry _ | .revocation _ false => true
  | _ => false

inductive Status where
  | failed | «open» | met
  deriving DecidableEq

structure Record where
  start : Nat
  last : Nat
  filed : Nat
  claim : Nat
  since : Nat
  event : Event
  phase : Phase
  form : Form
  accompanies : Bool
  completion : Status

-- Historical facts before applying retrospective consequences.
def hadEffect (x : Record) (day : Nat) : Bool :=
  decide (x.since ≤ day) && !x.event.byDay day

def suitable (x : Record) : Bool :=
  x.accompanies && proper x.phase x.form

-- Check the issuer's default rule on earlier revocation separately.
def revokedByFiling (x : Record) : Bool :=
  x.event.erases && x.event.byDay x.filed

def dateTest (r : Regime) (x : Record) : Bool :=
  timeTest r (hadEffect x x.last) (hadEffect x x.last) (hadEffect x x.filed) &&
    !revokedByFiling x

-- This is the trigger, even where there was no successful reliance to lose.
def loss6 (r : Regime) (x : Record) : Bool :=
  match r with
  | .former => x.event.oldGround && !x.event.byDay x.last
  | .transition | .ordinary => x.event.erases && !x.event.byDay x.filed

-- Account for any old-law cessation already known at submission.
def provisional (r : Regime) (x : Record) : Bool :=
  suitable x && dateTest r x && !(loss6 r x && x.event.byDay x.filed)

def survives (r : Regime) (x : Record) : Bool :=
  provisional r x && !loss6 r x

-- Only the positive limb of amended (3). Use the completion return for the
-- observations. Supply the relevant start as a parameter to test readings
-- of s 27(15) on a later claim. No subsequent-period loss is decided here.
def completionLimb (x : Record) (laterClaim relevantStart : Nat) : Bool :=
  x.phase != .pre && suitable x && dateTest (regime laterClaim relevantStart) x

-- Subsection (5) is a separate production-wide consequence.
def link (route : Bool) (completion : Status) : Status :=
  if route then completion else .failed

def result (r : Regime) (x : Record) : Status :=
  link (survives r x) (if x.phase = .pre then x.completion else .met)

-- Apply only to a complete set of assessed completion routes.
def assessed (routes : List Bool) : Status :=
  if routes.any id then .met else .failed

theorem regimes (claim start : Nat) :
    (regime claim start = .former ↔ claim < 739330) ∧
    (regime claim start = .transition ↔ 739330 ≤ claim ∧ start ≤ 739189) ∧
    (regime claim start = .ordinary ↔ 739330 ≤ claim ∧ 739189 < start) := by
  unfold regime
  split <;> grind

theorem time_difference (atClose lastDay filed : Bool) :
    (timeTest .transition atClose lastDay filed = true ∧
      timeTest .ordinary atClose lastDay filed = false) ↔
      lastDay = true ∧ filed = false := by
  cases lastDay <;> cases filed <;> simp [timeTest]

-- Once earlier and later revocation have both been considered, one can
-- factor them out of both amended rules, whatever the day of withdrawal.
theorem withdrawal_partition (x : Record) :
    (revokedByFiling x || loss6 .ordinary x) = x.event.erases := by
  unfold revokedByFiling loss6
  cases x.event.erases <;> cases x.event.byDay x.filed <;> rfl

theorem amended (r : Regime) (x : Record) (current : r ≠ .former) :
    survives r x = true ↔
    suitable x = true ∧ x.event.erases = false ∧
    (hadEffect x x.filed = true ∨ (r = .transition ∧ hadEffect x x.last = true)) := by
  cases r <;> simp [survives, provisional, dateTest, timeTest, revokedByFiling, loss6] at * <;> grind

theorem former (x : Record) :
    survives .former x = true ↔
    suitable x = true ∧ hadEffect x x.last = true ∧ x.event.oldGround = false := by
  have sub : x.event.erases = true → x.event.oldGround = true := by
    cases x.event <;> simp [Event.erases, Event.oldGround] <;> grind
  simp [survives, provisional, dateTest, timeTest, revokedByFiling, loss6, hadEffect]
  grind

theorem transitional_gain (x : Record) :
    (survives .transition x = true ∧ survives .ordinary x = false) ↔
    suitable x = true ∧ x.event.erases = false ∧
      hadEffect x x.last = true ∧ hadEffect x x.filed = false := by
  have a := amended .transition x (by decide)
  have b := amended .ordinary x (by decide)
  grind

theorem former_survives (x : Record) (old : survives .former x = true) :
    survives .transition x = true := by
  obtain ⟨s, t, e⟩ := (former x).mp old
  have no : x.event.erases = false := by
    cases h : x.event <;> simp [Event.erases, h, Event.oldGround] at * <;> grind
  exact (amended _ _ (by decide)).mpr ⟨s, no, .inr ⟨rfl, t⟩⟩

-- In the one-interval model, what can remove an old success under the
-- ordinary new rule if no preservation direction was given?
theorem old_only (x : Record) (order : x.last ≤ x.filed)
    (unprotected : ∀ day, x.event ≠ .revocation day true)
    (old : survives .former x = true) (now : survives .ordinary x = false) :
    ∃ day, x.event = .supersession day ∧ x.last < day ∧ day ≤ x.filed := by
  obtain ⟨_, _, past, missed⟩ := (transitional_gain x).mp ⟨former_survives x old, now⟩
  have safe := ((former x).mp old).2.2
  cases h : x.event <;>
    simp [hadEffect, h, Event.byDay, Event.oldGround] at past missed safe unprotected ⊢ <;> grind

-- The transition is strictly more than the union of the other two rules.
-- Characterise the entire difference, within the stated calendar model.
theorem transition_only (x : Record) (order : x.last ≤ x.filed) :
    (survives .transition x = true ∧ survives .former x = false ∧
      survives .ordinary x = false) ↔
    suitable x = true ∧ x.since ≤ x.last ∧
      ∃ day, x.event = .expiry day ∧ x.last < day ∧ day ≤ x.filed := by
  have both := transitional_gain x
  have old := former x
  cases h : x.event <;>
    simp [hadEffect, h, Event.byDay, Event.erases, Event.oldGround] at both old ⊢ <;> grind

-- With no lapse or supersession and no preserving direction, the alternative
-- cannot add a case. This includes the model's ordinary final certificates.
theorem stable_dates (x : Record) (order : x.last ≤ x.filed)
    (events : x.event = .none ∨ ∃ d, x.event = .revocation d false) :
    survives .transition x = survives .ordinary x := by
  have a := amended .transition x (by decide)
  have b := amended .ordinary x (by decide)
  rcases events with e | ⟨d, e⟩ <;>
    simp [hadEffect, e, Event.erases, Event.byDay] at a b <;> grind

-- On a later amended claim, what would turn on using the completion period
-- rather than the later period to select the alternative? This comparison
-- does not assert which selection is legally right.
theorem later_period (x : Record) (claim laterStart : Nat) (applies : 739330 ≤ claim) :
    (completionLimb x claim x.start = true ∧ completionLimb x claim laterStart = false) ↔
    x.start ≤ 739189 ∧ 739189 < laterStart ∧ x.phase ≠ .pre ∧ suitable x = true ∧
      revokedByFiling x = false ∧ hadEffect x x.last = true ∧ hadEffect x x.filed = false := by
  by_cases first : x.start ≤ 739189 <;> by_cases next : laterStart ≤ 739189 <;>
    simp [completionLimb, regime, dateTest, timeTest, Nat.not_lt.mpr applies, first, next] <;> grind

-- Both amended branches allow a final certificate at completion. An interim
-- route then needs abandonment in addition to the common conditions.
theorem interim_at_completion (r : Regime) (x : Record) (current : r ≠ .former)
    (phase : x.phase ≠ .pre) (form : x.form = .interim) :
    survives r x = true ↔ x.phase = .abandoned ∧ x.accompanies = true ∧
      x.event.erases = false ∧
      (hadEffect x x.filed = true ∨ (r = .transition ∧ hadEffect x x.last = true)) := by
  rw [amended r x current]
  cases e : x.phase <;> simp [suitable, form, e, proper] at *

theorem later_revocation (r : Regime) (x : Record) (day : Nat) (current : r ≠ .former)
    (revoked : x.event = .revocation day false) (after : x.filed < day)
    (right : suitable x = true) (live : x.since ≤ x.filed) :
    provisional r x = true ∧ survives r x = false := by
  cases r <;>
    simp [survives, provisional, dateTest, timeTest, loss6, revokedByFiling, right, hadEffect,
      revoked, Event.erases, Event.byDay, Nat.not_le.mpr after, live] at *

-- Having a bad route at completion alone cannot settle (5). Test all routes.
theorem earlier_loss (earlier later : List Bool) (someEarlier : true ∈ earlier) :
    (∀ b ∈ earlier, link b (assessed later) = .failed) ↔
    ∀ b ∈ later, b = false := by
  constructor
  · intro h
    have z := h true someEarlier
    simpa [link, assessed] using z
  · intro h b _
    have no : later.any id = false := by simpa using h
    simp [link, assessed, no]

-- Ordinals for 30 October, 31 December, 20 March (twice) and 1 December.
def exampleReturn (e : Event) : Record :=
  ⟨739189, 739251, 739330, 739330, 739221, e, .pre, .interim, true, .«open»⟩

theorem expiry_gap :
    let x := exampleReturn (.expiry 739283)
    survives .former x = false ∧ survives .transition x = true ∧
      survives .ordinary x = false := by decide

theorem supersession_gap :
    let x := exampleReturn (.supersession 739283)
    survives .former x = true ∧ survives .transition x = true ∧
      survives .ordinary x = false := by decide

theorem later_grant :
    let x := { exampleReturn .none with since := 739252 }
    survives .former x = false ∧ survives .transition x = true ∧
      survives .ordinary x = true := by decide

end Lexfold.Timing
