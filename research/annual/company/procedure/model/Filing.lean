/-
Compare five Boolean date checks on the same interim certificate.
All claims about the earlier model use its actual definitions.
-/
import Timing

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
