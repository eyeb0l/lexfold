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


namespace Lexfold.Clocks

/-- The calendar interpreter used by the replay does realise the abstract
    minimum operator demanded by the proofs, for every finite input. -/
theorem replayValid (bits : List Bool) : Valid (weekday bits) (first bits) := by
  intro d
  induction bits generalizing d with
  | nil => simp [first, weekday]
  | cons flag bits ih =>
    cases d with
    | zero =>
      cases flag with
      | true => simp [first, weekday]
      | false =>
        have h := ih 0
        simp only [first, Nat.zero_le, true_and]
        refine ⟨by simpa [weekday] using h.2.1, ?_⟩
        intro i _ hi
        cases i with
        | zero => simp [weekday] at hi
        | succ i =>
          have ok : weekday bits i = true := by simpa [weekday] using hi
          exact Nat.succ_le_succ (h.2.2 i (Nat.zero_le _) ok)
    | succ d =>
      have h := ih d
      rw [first]
      refine ⟨Nat.succ_le_succ h.1, by simpa [weekday] using h.2.1, ?_⟩
      intro i lo ok
      cases i with
      | zero => omega
      | succ i =>
        have valid : weekday bits i = true := by simpa [weekday] using ok
        exact Nat.succ_le_succ (h.2.2 i (Nat.le_of_succ_le_succ lo) valid)

private theorem rollOpen {days : Days} {roll : Roll} (v : Valid days roll)
    {d : Nat} (h : days d = true) : roll d = d :=
  Nat.le_antisymm ((v d).2.2 d (Nat.le_refl d) h) (v d).1

private theorem rollClosed {days : Days} {roll : Roll} (v : Valid days roll)
    {d : Nat} (h : days d = false) : roll d = roll (d + 1) := by
  have a := v d
  have b := v (d + 1)
  have ne : d ≠ roll d := by
    intro eq
    have ok := a.2.1
    rw [← eq, h] at ok
    contradiction
  exact Nat.le_antisymm (a.2.2 _ (by omega) b.2.1) (b.2.2 _ (by omega) a.2.1)

namespace Service

theorem restatement {days : Days} {roll : Roll} (v : Valid days roll)
    (m : Method) (d sec sent : Nat) :
    table days roll m d sec sent = draft days roll m d sec sent := by
  have second : (if days (d + 2) then d + 2 else roll (d + 3)) = roll (d + 2) := by
    cases h : days (d + 2) with
    | true => simp [rollOpen v h]
    | false => exact (rollClosed v h).symm
  cases m with
  | post | exchange => simpa [table, draft] using second
  | delivery | fax | electronic | personal =>
    cases h : days d <;> by_cases early : sec < 59400 <;>
      simp [table, draft, h, early, Nat.not_le.mpr, Nat.le_of_not_gt] <;> omega

/-- First day open gives equality. Otherwise the claim form lands one
    qualifying day after the non-claim document, however long the closure. -/
theorem claimGap {days : Days} {roll : Roll} (v : Valid days roll)
    (d : Nat) :
    let post := draft days roll .post d 0 d
    (claim roll d = post ↔ days (d + 1) = true) ∧
    (days (d + 1) = false → post < claim roll d ∧ claim roll d = roll (post + 1)) := by
  simp only [draft, true_or, ↓reduceIte, claim]
  cases h : days (d + 1) with
  | true => simp [rollOpen v h]
  | false =>
    rw [rollClosed v h]
    have bound := (v (roll (d + 2) + 1)).1
    simp only [Bool.false_eq_true, iff_false, true_implies, and_true]
    change roll (roll (d + 2) + 1) ≠ roll (d + 2) ∧ roll (d + 2) < roll (roll (d + 2) + 1)
    omega

/-- Same-day electronic service has a strict boundary. The hypothesis that
    service was authorised is external to this comparison. -/
theorem emailToday {days : Days} {roll : Roll} (v : Valid days roll)
    (d sec : Nat) :
    draft days roll .electronic d sec d = d ↔ days d = true ∧ sec < 59400 := by
  have lower := (v (d + 1)).1
  cases ok : days d <;> simp [draft, ok] <;> omega

end Service

namespace Review

private theorem monotone (days : Days) {a b : Nat} (h : a ≤ b) :
    tally days a ≤ tally days b := by
  induction h with
  | refl => exact Nat.le_refl _
  | step _ ih => rw [tally]; omega

private theorem noWorkSkipped {days : Days} {roll : Roll} (v : Valid days roll)
    (d : Nat) : tally days (roll d) = tally days d := by
  suffices ∀ i, d ≤ i → i ≤ roll d → tally days i = tally days d from
    this (roll d) (v d).1 (Nat.le_refl _)
  intro i low
  induction low with
  | refl => exact fun _ => rfl
  | @step i lo ih =>
    intro hi
    have closed : days i = false := by
      cases ok : days i with
      | false => rfl
      | true =>
        have earliest := (v d).2.2 i lo ok
        omega
    rw [tally, ih (by omega), closed]
    rfl

private theorem counted {days : Days} {roll : Roll} (v : Valid days roll)
    (t n : Nat) : tally days (ordinal roll t n + 1) = tally days (t + 1) + n := by
  induction n with
  | zero => rfl
  | succ n ih =>
    rw [ordinal, tally, (v _).2.1, noWorkSkipped v, ih]
    rfl

/-- This is valid for every positive period. Zero steps would just be t. -/
theorem ordinalCut {days : Days} {roll : Roll} (v : Valid days roll) (t a n : Nat) :
    a ≤ ordinal roll t (n + 1) ↔ intervening days t a ≤ n := by
  have before : tally days (ordinal roll t (n + 1)) = tally days (t + 1) + n := by
    rw [ordinal, noWorkSkipped v, counted v]
  have after := counted v t (n + 1)
  unfold intervening
  constructor
  · intro h
    have := monotone days h
    omega
  · intro h
    by_cases timely : a ≤ ordinal roll t (n + 1)
    · exact timely
    · have := monotone days (show ordinal roll t (n + 1) + 1 ≤ a by omega)
      omega

theorem restatement {days : Days} {roll : Roll} (v : Valid days roll) (t a : Nat) :
    source roll t a = draft days t a := by
  simp only [source, draft, decide_eq_decide, ordinalCut v t a 39]
  omega

theorem elapsedGap {days : Days} {roll : Roll} (v : Valid days roll) (t a : Nat) :
    elapsedTest days t a ≠ source roll t a ↔
      intervening days t a = 40 ∧ days a = false := by
  rw [restatement v]
  unfold elapsedTest draft intervening
  rw [tally, ne_eq, decide_eq_decide]
  cases days a <;> simp <;> omega

/-- Restricting the available dates can only lengthen a fixed period. -/
theorem restrictDays {a b : Days} {ra rb : Roll} (va : Valid a ra) (vb : Valid b rb)
    (subset : ∀ d, a d = true → b d = true) (t n : Nat) :
    ordinal rb t n ≤ ordinal ra t n := by
  induction n with
  | zero => exact Nat.le_refl _
  | succ n ih =>
    rw [ordinal, ordinal]
    have h := va (ordinal ra t n + 1)
    exact (vb _).2.2 _ (by omega) (subset _ h.2.1)

private theorem positive {days : Days} {roll : Roll} (v : Valid days roll)
    (t n : Nat) : t < ordinal roll t (n + 1) := by
  induction n with
  | zero => exact (v (t + 1)).1
  | succ n ih =>
    have bound := (v (ordinal roll t (n + 1) + 1)).1
    rw [ordinal]
    omega

private theorem determines {days : Days} {roll : Roll} (v : Valid days roll)
    (t n z : Nat) (ok : days z = true) (count : tally days z = tally days (t + 1) + n) :
    ordinal roll t (n + 1) = z := by
  have lo := (ordinalCut v t z n).mpr (by unfold intervening; omega)
  have hi : ¬ z + 1 ≤ ordinal roll t (n + 1) := by
    rw [ordinalCut v]
    unfold intervening
    rw [tally, ok]
    simp
    omega
  omega

private theorem closeCount (days : Days) (h i : Nat) :
    tally (close days h) i + (if h < i ∧ days h = true then 1 else 0) = tally days i := by
  induction i with
  | zero => simp [tally]
  | succ i ih =>
    by_cases same : i = h
    · subst i
      simp [tally, close] at ih ⊢
      exact ih
    · rw [tally, tally]
      have keep : close days h i = days i := by simp [close, same]
      simp only [keep, show (h < i + 1) ↔ (h < i) by omega]
      omega

/-- Excluding one date postpones the deadline exactly to the *next working
    date*, possibly after a long closure. A holiday on t itself has no effect. -/
theorem singleClosure {days : Days} {roll altered : Roll}
    (v : Valid days roll) (h : Nat) (u : Valid (close days h) altered) (t n : Nat) :
    ordinal altered t (n + 1) =
      if t < h ∧ h ≤ ordinal roll t (n + 1) ∧ days h = true
      then ordinal roll t (n + 2) else ordinal roll t (n + 1) := by
  let d := ordinal roll t (n + 1)
  let e := ordinal roll t (n + 2)
  have dOpen : days d = true := (v (ordinal roll t n + 1)).2.1
  have eOpen : days e = true := (v (d + 1)).2.1
  have firstBound : t < d := positive v t n
  have nextBound : d < e := (v (d + 1)).1
  have dCount : tally days d = tally days (t + 1) + n := by
    unfold d
    rw [ordinal, noWorkSkipped v, counted v]
  have eCount : tally days e = tally days (t + 1) + (n + 1) := by
    unfold e
    rw [ordinal, noWorkSkipped v, counted v]
  have base := closeCount days h (t + 1)
  change ordinal altered t (n + 1) = if t < h ∧ h ≤ d ∧ days h then e else d
  split
  · rename_i hit
    have ne : e ≠ h := by omega
    have delta := closeCount days h e
    apply determines u t n e (by simp [close, ne, eOpen])
    rw [ite_eq_left (show h < e ∧ days h = true from ⟨by omega, hit.2.2⟩)] at delta
    rw [ite_eq_right (show ¬ (h < t + 1 ∧ days h = true) by omega)] at base
    omega
  · rename_i miss
    have ne : d ≠ h := by
      intro eq
      exact miss ⟨by omega, by omega, eq ▸ dOpen⟩
    have delta := closeCount days h d
    apply determines u t n d (by simp [close, ne, dOpen])
    cases isOpen : days h with
    | false =>
      simp [isOpen] at base delta
      omega
    | true =>
      simp [isOpen] at miss base delta
      have side : (h < d) ↔ (h < t + 1) := by omega
      simp only [side] at delta
      omega

end Review
end Lexfold.Clocks
