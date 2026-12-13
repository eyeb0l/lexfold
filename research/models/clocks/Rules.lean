/-
Dates are consecutive natural numbers in a single, already chosen local calendar.
An admissible calendar has an open date on or after every date. No assumption
about a seven-day week, the frequency of holidays or the legal trigger is needed.
-/
import Init

namespace Lexfold.Clocks

abbrev Days := Nat → Bool
abbrev Roll := Nat → Nat

/-- No arbitrary waiting. The roll must pick the *first* qualifying date. -/
def Valid (days : Days) (roll : Roll) : Prop :=
  ∀ d, d ≤ roll d ∧ days (roll d) = true ∧
    ∀ i, d ≤ i → days i = true → roll d ≤ i

/-- Finite prefix used for replay. Rows must have enough real dates for the
    result. The explicit tail makes the functions total on all naturals. -/
def weekday (bits : List Bool) (d : Nat) : Bool := bits[d]?.getD true

def first : List Bool → Roll
  | [], d => d
  | true :: _, 0 => 0
  | false :: rest, 0 => first rest 0 + 1
  | _ :: rest, d + 1 => first rest d + 1

namespace Service

inductive Method where
  | post | exchange | delivery | fax | electronic | personal
  deriving DecidableEq

/-- CPR 6.26, keyed to the event in the row. Seconds are local time since
    midnight. For fax, d is completion and sent is supplied separately. -/
def table (days : Days) (roll : Roll) (m : Method) (d sec sent : Nat) : Nat :=
  match m with
  | .post | .exchange =>
    if days (d + 2) then d + 2 else roll (d + 3)
  | .delivery | .electronic | .personal =>
    if days d && decide (sec < 16 * 3600 + 30 * 60) then d else roll (d + 1)
  | .fax =>
    if days d && decide (sec < 16 * 3600 + 30 * 60) then d else roll (sent + 1)

/-- CJ-D1 clause 2. Choose the two-day clock or test for deferral before
    taking the next date. The fax branch preserves the disputed input. -/
def draft (days : Days) (roll : Roll) (m : Method) (d sec sent : Nat) : Nat :=
  if m = .post ∨ m = .exchange then roll (d + 2)
  else if sec ≥ 59400 ∨ days d = false then
    let base := if m = .fax then sent else d
    roll (base + 1)
  else d

/-- CPR 6.14, only after the relevant step in rule 7.5(1). -/
def claim (roll : Roll) (d : Nat) : Nat := roll (roll (d + 1) + 1)

end Service

namespace Review

/-- Two independent representations of a period *after* t. One steps from
    one working date to the next. The other counts on the intervening dates. -/
def ordinal (roll : Roll) (t : Nat) : Nat → Nat
  | 0 => t
  | n + 1 => roll (ordinal roll t n + 1)

/-- Count of qualifying dates with indices strictly below the argument. -/
def tally (days : Days) : Nat → Nat
  | 0 => 0
  | n + 1 => tally days n + (if days n then 1 else 0)

def intervening (days : Days) (t a : Nat) : Nat :=
  tally days a - tally days (t + 1)

/-- Regulation 11(2) or (4) given the correct trigger. Only the outer limit. -/
def source (roll : Roll) (t a : Nat) : Bool :=
  decide (a ≤ ordinal roll t 40)

/-- DR-INF-01, proposed 11(2)(a) or (b). For an action on or after t,
    no complete 40th working date may already lie strictly between them. -/
def draft (days : Days) (t a : Nat) : Bool :=
  decide (intervening days t a < 40)

/-- The old Python predicate supplied with the count through the action date. -/
def elapsedTest (days : Days) (t a : Nat) : Bool :=
  decide (tally days (a + 1) - tally days (t + 1) ≤ 40)

/-- Counterfactual calendar with exactly one specified date removed, if open. -/
def close (days : Days) (h d : Nat) : Bool :=
  if d = h then false else days d

end Review
end Lexfold.Clocks
