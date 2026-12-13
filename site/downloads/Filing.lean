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

/-
Compare five Boolean date checks on the same interim certificate.
All claims about the earlier model use its actual definitions.
-/

namespace Lexfold.Filing

open Lexfold.Timing

structure Days where
  last : Bool
  uploaded : Bool
  filed : Bool
  deriving DecidableEq

inductive Rule where
  | transition | filing | additional | substitute | upload
  deriving DecidableEq

def test (r : Rule) (b : Days) : Bool :=
  match r with
  | .transition => b.last || b.filed
  | .filing => b.filed
  | .additional => (b.last || b.filed) && b.uploaded
  | .substitute => b.last || b.uploaded
  | .upload => b.uploaded

def observe (x : Record) (u : Nat) : Days :=
  ⟨hadEffect x x.last, hadEffect x u, hadEffect x x.filed⟩

-- Only this implication is needed for the minimality argument.
def consistent (b : Days) : Prop := b.filed = true → b.uploaded = true

def endOnly : Days := ⟨true, false, false⟩
def untilUpload : Days := ⟨true, true, false⟩
def uploadOnly : Days := ⟨false, true, false⟩

def separates (rows : List Days) : Prop :=
  ∀ r s : Rule, r ≠ s → ∃ b ∈ rows, test r b ≠ test s b

-- Effect has begun by upload. No ending event can restore it.
theorem interval (x : Record) (u : Nat) (begun : x.since ≤ u) (order : u ≤ x.filed) :
    consistent (observe x u) := by
  cases h : x.event <;>
    simp [consistent, observe, hadEffect, h, Event.byDay, begun] <;> grind

-- Even without the grant assumption, 101 would require a gap in effect.
theorem no_gap (x : Record) (u : Nat) (after : x.last < u) (order : u ≤ x.filed)
    (last : hadEffect x x.last = true) : consistent (observe x u) := by
  have started : x.since ≤ x.last := by
    simp [hadEffect] at last
    exact last.1
  exact interval x u (Nat.le_trans started (Nat.le_of_lt after)) order

-- d is the first inactive day. The observations do not identify why effect ended.
theorem placement (x : Record) (u d : Nat) (after : x.last < u) (order : u ≤ x.filed)
    (ending : x.event = .expiry d ∨ x.event = .supersession d) :
    (observe x u = endOnly ↔ x.since ≤ x.last ∧ x.last < d ∧ d ≤ u) ∧
    (observe x u = untilUpload ↔ x.since ≤ x.last ∧ u < d ∧ d ≤ x.filed) ∧
    (observe x u = uploadOnly ↔ x.last < x.since ∧ x.since ≤ u ∧ u < d ∧ d ≤ x.filed) := by
  rcases ending with h | h <;>
    simp [observe, hadEffect, h, Event.byDay, endOnly, untilUpload, uploadOnly] <;> grind

-- The first rule is exactly the date limb when prior effect has not been erased.
theorem timing_date (x : Record) (u : Nat) (early : x.start ≤ 739189)
    (new : 739330 ≤ x.filed) (same : x.claim = x.filed) (kept : x.event.erases = false) :
    test .transition (observe x u) = dateTest (regime x.claim x.start) x := by
  have branch := (regimes x.claim x.start).2.1.mpr ⟨same.symm ▸ new, early⟩
  simp [branch, dateTest, timeTest, revokedByFiling, kept, test, observe, Bool.or_comm]

-- For the whole route, suitability and erasure must still be checked.
-- A production-wide result at completion is a further, separate question.
theorem timing_route (x : Record) (u : Nat) (early : x.start ≤ 739189)
    (new : 739330 ≤ x.filed) (same : x.claim = x.filed) :
    survives (regime x.claim x.start) x = true ↔
      suitable x = true ∧ x.event.erases = false ∧ test .transition (observe x u) = true := by
  have branch := (regimes x.claim x.start).2.1.mpr ⟨same.symm ▸ new, early⟩
  rw [branch, amended _ _ (by decide)]
  simp [test, observe, or_comm]

-- The three answers about effect do not settle accompaniment or completion.
theorem unchanged_dates :
    let x := exampleReturn (.expiry 739283)
    let missing := { x with accompanies := false }
    let lost := { x with completion := .failed }
    observe x 739266 = observe missing 739266 ∧ observe x 739266 = observe lost 739266 ∧
      test .transition (observe x 739266) = true ∧
      result .transition x = .«open» ∧ result .transition missing = .failed ∧
      result .transition lost = .failed := by decide

-- Each of these pairs has exactly one disagreement on the restricted domain.
theorem forced_pairs (b : Days) (ok : consistent b) :
    (test .substitute b ≠ test .upload b ↔ b = endOnly) ∧
    (test .filing b ≠ test .additional b ↔ b = untilUpload) ∧
    (test .additional b ≠ test .upload b ↔ b = uploadOnly) := by
  obtain ⟨e, u, f⟩ := b
  revert ok
  unfold consistent
  cases e <;> cases u <;> cases f <;> decide

-- For sufficiency even the other rows need no restriction.
theorem sufficient (rows : List Days) (a : endOnly ∈ rows)
    (b : untilUpload ∈ rows) (c : uploadOnly ∈ rows) : separates rows := by
  intro r s different
  have split : test r endOnly ≠ test s endOnly ∨
      test r untilUpload ≠ test s untilUpload ∨ test r uploadOnly ≠ test s uploadOnly := by
    revert different
    cases r <;> cases s <;> decide
  rcases split with h | h | h
  · exact ⟨_, a, h⟩
  · exact ⟨_, b, h⟩
  · exact ⟨_, c, h⟩

-- Quantification over lists allows any order, repetitions and extra controls.
theorem necessary_and_sufficient (rows : List Days) (ok : ∀ b ∈ rows, consistent b) :
    separates rows ↔ endOnly ∈ rows ∧ untilUpload ∈ rows ∧ uploadOnly ∈ rows := by
  constructor
  · intro h
    obtain ⟨a, ha, da⟩ := h .substitute .upload (by decide)
    obtain ⟨b, hb, db⟩ := h .filing .additional (by decide)
    obtain ⟨c, hc, dc⟩ := h .additional .upload (by decide)
    exact ⟨(forced_pairs a (ok a ha)).1.mp da ▸ ha,
      (forced_pairs b (ok b hb)).2.1.mp db ▸ hb,
      (forced_pairs c (ok c hc)).2.2.mp dc ▸ hc⟩
  · rintro ⟨a, b, c⟩
    exact sufficient rows a b c

-- The restricted domain has precisely three rows on which all five agree.
theorem unanimous (b : Days) :
    (∀ r s, test r b = test s b) ↔
      b = ⟨false, false, false⟩ ∨ b = ⟨true, true, true⟩ ∨ b = ⟨false, true, true⟩ := by
  constructor
  · intro all
    have h := all .transition .filing
    have j := all .filing .upload
    obtain ⟨e, u, f⟩ := b
    revert h j
    cases e <;> cases u <;> cases f <;> decide
  · rintro (rfl | rfl | rfl) r s <;> cases r <;> cases s <;> rfl

-- No single positive answer can identify one of these five checks.
theorem ambiguous_pass (b : Days) (r : Rule) (yes : test r b = true) :
    ∃ s : Rule, s ≠ r ∧ test s b = true := by
  cases r with
  | transition =>
    by_cases f : b.filed = true
    · exact ⟨.filing, by decide, f⟩
    · exact ⟨.substitute, by decide, by simp [test] at *; grind⟩
  | filing => exact ⟨.transition, by decide, by simp [test] at *; grind⟩
  | additional => exact ⟨.upload, by decide, by simp [test] at *; grind⟩
  | substitute =>
    by_cases u : b.uploaded = true
    · exact ⟨.upload, by decide, u⟩
    · exact ⟨.transition, by decide, by simp [test] at *; grind⟩
  | upload => exact ⟨.substitute, by decide, by simp [test] at *; grind⟩

-- A sixth rule testing E alone survives the three contrasts and both controls.
theorem sixth_rule (b : Days) (ok : consistent b) :
    (test .transition b ≠ b.last ↔ b = ⟨false, true, true⟩) := by
  obtain ⟨e, u, f⟩ := b
  revert ok
  unfold consistent
  cases e <;> cases u <;> cases f <;> decide

-- Dropping the start assumption allows 001 instead of 110.
theorem late_start :
    let x := { exampleReturn .none with since := 739283 }
    let late := observe x 739266
    late = ⟨false, false, true⟩ ∧
      separates [endOnly, late, uploadOnly] ∧ untilUpload ∉ [endOnly, late, uploadOnly] := by
  refine ⟨by decide, ?_, by decide⟩
  intro r s different
  revert different
  cases r <;> cases s <;> decide

-- If effect could lapse and resume, 101 could instead replace 100.
theorem interrupted :
    let gap : Days := ⟨true, false, true⟩
    separates [gap, untilUpload, uploadOnly] ∧ endOnly ∉ [gap, untilUpload, uploadOnly] := by
  refine ⟨?_, by decide⟩
  intro r s different
  revert different
  cases r <;> cases s <;> decide

-- Same period and filing dates as the earlier study. The interim may have
-- been granted earlier, or after the period but before the form was sent.
theorem dated_rows :
    let game := { exampleReturn (.expiry 739283) with since := 738187 }
    let film := { exampleReturn (.supersession 739313) with since := 739253 }
    observe game 739285 = endOnly ∧ observe game 739266 = untilUpload ∧
    observe film 739266 = uploadOnly ∧
    observe { game with since := 738246, event := .expiry 739342 } 739266 = ⟨true, true, true⟩ ∧
    observe { game with since := 738125, event := .expiry 739221 } 739266 = ⟨false, false, false⟩ ∧
    observe { film with event := .supersession 739344 } 739266 = ⟨false, true, true⟩ := by decide

end Lexfold.Filing
