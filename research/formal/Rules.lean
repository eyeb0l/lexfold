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
