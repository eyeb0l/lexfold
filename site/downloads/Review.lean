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

/-
A controlled test of three independent reading choices. The arguments are the
already classified assessment and deductions in whole pence. An answer concerns
thresholds only. No statement is made about the inputs to a Treasury forecast.
-/

namespace Lexfold.Review

/-- First switch: require strictly more than £1,000.
    Second: require strictly less than 80% deducted.
    Third: apply the cash test to the assessment instead of the excess.
    Every variant requires a positive excess. -/
def reading (strictCash strictPercent gross : Bool) (a d : Nat) : Bool :=
  let cash := if gross then a else a - d
  decide (d < a) &&
  (if strictCash then decide (100000 < cash) else decide (100000 ≤ cash)) &&
  (if strictPercent then decide (5 * d < 4 * a) else decide (5 * d ≤ 4 * a))

private theorem boolExt (a b : Bool) : a = b ↔ (a = true ↔ b = true) := by
  cases a <;> cases b <;> decide

/-- Link the baseline directly to the model being reviewed. -/
theorem matchesOriginal (a d : Nat) :
    reading false false false a d = Tax.source a d := by
  rw [boolExt]
  simp [reading, Tax.source]
  omega

/-- With the model’s inputs fixed, changing both inequalities can only
    exclude a previously qualifying case at one of the two equalities. -/
theorem difference (a d : Nat) :
    (Tax.source a d ≠ reading true true false a d) ↔
      (a = d + 100000 ∧ 5 * d ≤ 4 * a) ∨
      (a ≥ d + 100000 ∧ 5 * d = 4 * a) := by
  rw [Ne, boolExt]
  simp [reading, Tax.source]
  omega

/-- Only the £5,000/£4,000 pair can fail both single-switch checks together. -/
theorem bothEqualities (a d : Nat) :
    (Tax.source a d = true ∧ reading true false false a d = false ∧
      reading false true false a d = false) ↔
    a = 500000 ∧ d = 400000 := by
  simp [reading, Tax.source]
  omega

/-- A deliberately small diagnostic panel. -/
def panel (c p g : Bool) : Bool × Bool × Bool :=
  (reading c p g 100000 0, reading c p g 1000000 800000, reading c p g 200000 150000)

theorem answers (c p g : Bool) : panel c p g = (!c, !p, g) := by
  cases c <;> cases p <;> cases g <;> decide

theorem distinct (c p g c' p' g' : Bool) :
    panel c p g = panel c' p' g' ↔ c = c' ∧ p = p' ∧ g = g' := by
  simp [answers]

/-- Any two yes/no questions assign at most four answer pairs.
    Even the first five readings must include a collision. -/
private theorem collision :
    ∀ a b c d e f g h i j : Bool,
      (a, b) = (c, d) ∨ (a, b) = (e, f) ∨ (a, b) = (g, h) ∨ (a, b) = (i, j) ∨
      (c, d) = (e, f) ∨ (c, d) = (g, h) ∨ (c, d) = (i, j) ∨
      (e, f) = (g, h) ∨ (e, f) = (i, j) ∨ (g, h) = (i, j) := by
  decide

/-- No two-bit output, even with an adaptive second question, can identify
    all eight choices. This bound is specific to yes/no observations. -/
theorem cannotUseTwo (answersFor : Bool → Bool → Bool → Bool × Bool) :
    ¬ (∀ c p g c' p' g', answersFor c p g = answersFor c' p' g' →
        c = c' ∧ p = p' ∧ g = g') := by
  intro unique
  let x := answersFor false false false
  let y := answersFor true false false
  let z := answersFor false true false
  let w := answersFor false false true
  let v := answersFor true true false
  rcases collision x.1 x.2 y.1 y.2 z.1 z.2 w.1 w.2 v.1 v.2 with
    h | h | h | h | h | h | h | h | h | h <;>
    have contra := unique _ _ _ _ _ _ h <;> simp at contra

end Lexfold.Review
