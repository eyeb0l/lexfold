import Init

/-!
A single body and one quarter. Cases have one timing label (deadline met,
extension, late) and one disposition (selected outcome, other processed,
still pending). No correspondence between the two is supplied.

`closed` asks whether to impose one more restriction, that a case in the
deadline-met column must have finished processing. The main calculation does
not need it. All quantities are counts, including zero. No case is sampled.
-/
namespace Lexfold.Overlap

structure Table where
  metSelected : Nat
  metPending : Nat
  metOther : Nat
  extSelected : Nat
  extPending : Nat
  extOther : Nat
  lateSelected : Nat
  latePending : Nat
  lateOther : Nat
  deriving Repr, DecidableEq

/-- m = met, e = extension, l = late, s = selected, p = pending.
    x is the unknown number both selected and labelled in time. -/
def Fits (t : Table) (closed : Bool) (m e l s p x : Nat) : Prop :=
  t.metSelected + t.metPending + t.metOther = m ∧
  t.extSelected + t.extPending + t.extOther = e ∧
  t.lateSelected + t.latePending + t.lateOther = l ∧
  t.metSelected + t.extSelected + t.lateSelected = s ∧
  t.metPending + t.extPending + t.latePending = p ∧
  t.metSelected + t.extSelected = x ∧
  (closed = true → t.metPending = 0)

def lower (closed : Bool) (e l s p : Nat) : Nat :=
  max (s - l) (if closed then s + p - (e + l) else 0)

def upper (m e s : Nat) : Nat := min s (m + e)

/-- Fill the met column first for selected cases. Put pending cases in
late slots where possible, then extension slots. Fill all gaps with other
processed cases. This construction works for every integer in the range. -/
def construct (m e l s p x : Nat) : Table :=
  let ms := min m x
  let es := x - ms
  let ls := s - x
  let lp := min p (l - ls)
  let ep := min (p - lp) (e - es)
  let mp := p - lp - ep
  ⟨ms, mp, m-ms-mp, es, ep, e-es-ep, ls, lp, l-ls-lp⟩

theorem necessary (t : Table) (closed : Bool) (m e l s p x : Nat)
    (h : Fits t closed m e l s p x) :
    lower closed e l s p ≤ x ∧ x ≤ upper m e s := by
  unfold Fits at h
  unfold lower upper
  cases closed <;> simp_all <;> omega

theorem attainable (closed : Bool) (m e l s p x : Nat)
    (room : s + p ≤ m + e + l)
    (a : lower closed e l s p ≤ x) (b : x ≤ upper m e s) :
    Fits (construct m e l s p x) closed m e l s p x := by
  unfold lower at a
  unfold upper at b
  cases closed <;> simp [Fits, construct] at * <;> omega

theorem exact_range (closed : Bool) (m e l s p x : Nat)
    (room : s + p ≤ m + e + l) :
    (∃ t, Fits t closed m e l s p x) ↔
    lower closed e l s p ≤ x ∧ x ≤ upper m e s := by
  constructor
  · rintro ⟨t,h⟩
    exact necessary t closed m e l s p x h
  · rintro ⟨a,b⟩
    exact ⟨_, attainable closed m e l s p x room a b⟩

theorem nonempty (closed : Bool) (m e l s p : Nat)
    (room : s + p ≤ m + e + l) (available : closed = true → p ≤ e + l) :
    lower closed e l s p ≤ upper m e s := by
  unfold lower upper
  cases closed <;> simp_all <;> omega

theorem pending_in_time (t : Table) (closed : Bool) (m e l s p x : Nat)
    (h : Fits t closed m e l s p x) :
    p - l ≤ t.metPending + t.extPending := by
  unfold Fits at h
  omega

/-- Retaining a split by body cannot widen the outer interval. -/
theorem split (closed : Bool) (m e l s p m' e' l' s' p' : Nat) :
    lower closed (e+e') (l+l') (s+s') (p+p') ≤
      lower closed e l s p + lower closed e' l' s' p' ∧
    upper m e s + upper m' e' s' ≤ upper (m+m') (e+e') (s+s') := by
  unfold lower upper
  cases closed <;> simp <;> omega

/-- Turning on the additional restriction can only raise the lower bound. -/
theorem stricter (e l s p : Nat) :
    lower false e l s p ≤ lower true e l s p := by
  simp [lower]
  omega

/-- The two extremes can both occur even when the met column is closed.
    Counts alone need not determine the outcome. -/
theorem not_identified :
   (∃ t, Fits t true 2 1 1 2 1 1) ∧ (∃ t, Fits t true 2 1 1 2 1 2) := by
  constructor <;> apply (exact_range _ _ _ _ _ _ _ (by decide)).mpr <;> decide

end Lexfold.Overlap
