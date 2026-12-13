/-
Two small statutory comparisons. Only the arithmetic after classification is
modelled. The source map, assumptions and rejected interpretations travel
with this file. Both dates and money are exact natural numbers.
-/
import Init

namespace Lexfold

namespace Tax

/-- TMA 1970 s 59A(1)(b)–(d), after selection of the statutory inputs.
    Require an excess before cross multiplying by the positive assessment.
    The amendments are replayed against their source text in verify.py. -/
def source (assessed deducted : Nat) : Bool :=
  decide (deducted < assessed ∧ 100000 ≤ assessed - deducted ∧
          assessed ≤ 5 * (assessed - deducted))

/-- TX-D1 reg 2, expressed as the smallest qualifying whole-penny excess.
    The ceiling division is exact. No percentage is rounded for display. -/
def draft (assessed deducted : Nat) : Bool :=
  decide (deducted + max 100000 ((assessed + 4) / 5) ≤ assessed)

/-- Counterfactual: read the SAM121490 exclusion literally, leaving the
    cash test intact and holding the definitions of both quantities fixed. -/
def excludeEquality (assessed deducted : Nat) : Bool :=
  decide (deducted + 100000 ≤ assessed ∧ 5 * deducted < 4 * assessed)

/-- Counterfactual: test the assessment itself against £1,000, following
    the parenthetical label in SI 2008/838 rather than the substitution. -/
def grossTest (assessed deducted : Nat) : Bool :=
  decide (deducted < assessed ∧ 100000 ≤ assessed ∧
          assessed ≤ 5 * (assessed - deducted))

/-- Published Stage 13 branch (I71), given inputs I42 and I48.
    This compares the branches of the expression under exact arithmetic.
    It does not implement a spreadsheet engine, rounding or reduction claims. -/
def stage13 (balance total : Nat) : Bool :=
  if balance < 100000 then false
  else if total > 5 * balance then false
  else true

/-- Literal reading of the explanatory cells E63–E64, keeping the cash
    test above them. This is a counterfactual, not the workbook formula. -/
def worksheetLabel (balance total : Nat) : Bool :=
  if balance < 100000 then false
  else if total = 5 * balance then false
  else true

end Tax

namespace Repair

/-- Add one stopped day for each elapsed day, including a same-day return.
    The second argument is the number of whole days *between the dates*
    measured by subtraction, so at zero we still count the first date. -/
def pause : Nat → Nat → Nat
  | limit, 0 => limit + 1
  | limit, elapsed + 1 => pause (limit + 1) elapsed

/-- CRA 2015 s 22(6)–(8), one completed, nonconforming response. -/
def source (limit request receipt : Nat) : Nat :=
  let extended := pause limit (receipt - request)
  if receipt + 7 < extended then extended else receipt + 7

/-- DR-CON-01, proposed s 22(7)–(8). Count the inclusive interval
    directly and compare both end dates. -/
def draft (limit request receipt : Nat) : Nat :=
  max (receipt + 7) (limit + (receipt + 1 - request))

inductive Answer where
  | outside
  | pending
  | deadline (day : Nat)
  deriving Repr, DecidableEq

/-- Day 1 is the first day the period runs. The comparison assumes a
    qualifying request/agreement and, if received, nonconforming goods.
    An open wait is distinct from an impossible or out-of-scope history. -/
def check (limit request : Nat) (receipt : Option Nat) : Answer :=
  if 1 ≤ request ∧ request ≤ limit ∧ limit ≤ 30 then
    match receipt with
    | none => .pending
    | some t => if request ≤ t then .deadline (draft limit request t) else .outside
  else .outside

end Repair
end Lexfold


namespace Lexfold

namespace Tax

theorem restatement (a d : Nat) : source a d = draft a d := by
  simp only [source, draft, decide_eq_decide]
  omega

theorem deductionTest (a d : Nat) :
    source a d = true ↔ d + 100000 ≤ a ∧ 5 * d ≤ 4 * a := by
  simp [source]
  omega

theorem equalityGap (a d : Nat) :
    source a d ≠ excludeEquality a d ↔ 500000 ≤ a ∧ 5 * d = 4 * a := by
  simp only [Ne, source, excludeEquality, decide_eq_decide]
  omega

theorem equalityGrid (a : Nat) :
    (∃ d, source a d ≠ excludeEquality a d) ↔ 500000 ≤ a ∧ a % 5 = 0 := by
  constructor
  · rintro ⟨d, h⟩
    rw [equalityGap] at h
    omega
  · intro h
    exact ⟨(a / 5) * 4, (equalityGap _ _).mpr (by omega)⟩

theorem grossGap (a d : Nat) :
    source a d ≠ grossTest a d ↔
      100000 ≤ a ∧ a < d + 100000 ∧ 5 * d ≤ 4 * a := by
  simp only [Ne, source, grossTest, decide_eq_decide]
  omega

theorem grossBand (a : Nat) :
    (∃ d, source a d ≠ grossTest a d) ↔ 100000 ≤ a ∧ a ≤ 499995 := by
  constructor
  · rintro ⟨d, h⟩
    rw [grossGap] at h
    omega
  · intro h
    exact ⟨a - 99999, (grossGap _ _).mpr (by omega)⟩

theorem separateTests (a : Nat) :
    (∃ d, source a d ≠ excludeEquality a d) → ∀ d, source a d = grossTest a d := by
  rw [equalityGrid]
  intro h d
  apply Decidable.byContradiction
  intro mismatch
  have := (grossBand a).mp ⟨d, mismatch⟩
  omega

theorem stageComparison (a d : Nat) :
    stage13 (a - d) a = source a d := by
  simp only [stage13, source]
  split
  · simp
    omega
  · split <;> simp <;> omega

theorem labelGap (b a : Nat) :
    stage13 b a ≠ worksheetLabel b a ↔ 100000 ≤ b ∧ 5 * b ≤ a := by
  simp only [stage13, worksheetLabel]
  split
  · simp
    omega
  · split <;> split <;> simp <;> omega

theorem removeCharge (a d x : Nat) :
    stage13 (a + x - d - x) (a + x - x) = source a d := by
  have balance : a + x - d - x = a - d := by omega
  rw [balance, Nat.add_sub_cancel, stageComparison]

end Tax

namespace Repair

theorem inclusive (limit elapsed : Nat) :
    pause limit elapsed = limit + elapsed + 1 := by
  induction elapsed generalizing limit with
  | zero => rfl
  | succ n ih =>
    rw [pause, ih]
    omega

theorem restatement (l q t : Nat) (h : q ≤ t) : source l q t = draft l q t := by
  simp only [source, draft, inclusive]
  split <;> omega

theorem remainingTime (l q t : Nat) (hq : q ≤ l) (ht : q ≤ t) :
    source l q t = t + max 7 (l + 1 - q) := by
  simp only [source, inclusive]
  split <;> omega

theorem sevenDayLoss (l q t : Nat) (hq : q ≤ l) (ht : q ≤ t) :
    source l q t - (t + 7) = l - q - 6 := by
  rw [remainingTime l q t hq ht]
  omega

theorem largestLoss (l q t : Nat) (hl : l ≤ 30) (lo : 1 ≤ q) (hq : q ≤ l) (ht : q ≤ t) :
    source l q t - (t + 7) ≤ 23 ∧
    (source l q t - (t + 7) = 23 ↔ l = 30 ∧ q = 1) := by
  rw [sevenDayLoss l q t hq ht]
  omega

theorem candidatesTie (l q t : Nat) (ht : q ≤ t) :
    pause l (t - q) = t + 7 ↔ q + 6 = l := by
  rw [inclusive]
  omega

theorem oneDayLoss (l q t : Nat) (hq : q ≤ l) (ht : q ≤ t) :
    source l q t - max (t + 7) (l + (t - q)) = if q + 6 < l then 1 else 0 := by
  rw [remainingTime l q t hq ht]
  split <;> omega

theorem pendingOnly (l q : Nat) (t : Option Nat) :
    check l q t = .pending ↔ 1 ≤ q ∧ q ≤ l ∧ l ≤ 30 ∧ t = none := by
  cases t with
  | none => simp [check]
  | some r =>
    simp only [check]
    split
    · split <;> simp
    · simp

theorem completeOnly (l q : Nat) (t : Option Nat) (day : Nat) :
    check l q t = .deadline day ↔
      1 ≤ q ∧ q ≤ l ∧ l ≤ 30 ∧
      ∃ r, t = some r ∧ q ≤ r ∧ source l q r = day := by
  cases t with
  | none =>
    simp only [check]
    split <;> simp
  | some r =>
    by_cases h : q ≤ r
    · simp [check, h, restatement l q r h]
      split <;> simp_all
      omega
    · simp [check, h]

end Repair
end Lexfold
