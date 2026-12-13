import Init

/-!
A judgment date is a calendar day. A court marker, an argument and delivery of
reasons are different events. There is no rule here about binding force or
about when a text became accessible to the participants in litigation.
-/

namespace Lexfold.Timeline

structure Decision where
  key : Nat
  first : Nat
  last : Nat
  handed : Nat
  deriving DecidableEq, Repr

structure Pair where
  citing : Decision
  cited : Decision
  mentions : Nat
  updateOnly : Bool
  deriving DecidableEq, Repr

/-- The records give days only. Slots permit any ordering within a day. -/
structure Clock where
  delivery : Decision → Nat
  close : Decision → Nat

def present (c : Clock) (p : Pair) : Bool :=
  decide (p.cited.handed < p.citing.last ∨
          (p.cited.handed = p.citing.last ∧ c.delivery p.cited ≤ c.close p.citing))

def strict (p : Pair) := decide (p.cited.handed < p.citing.last)
def inclusive (p : Pair) := decide (p.cited.handed ≤ p.citing.last)

def early : Clock := ⟨fun _ => 0, fun _ => 1⟩
def late : Clock := ⟨fun _ => 1, fun _ => 0⟩

theorem certain (p : Pair) :
    (∀ c, present c p = true) ↔ p.cited.handed < p.citing.last := by
  constructor
  · intro h
    simpa [present, late] using h late
  · intro h c
    simp [present, h]

theorem possible (p : Pair) :
    (∃ c, present c p = true) ↔ p.cited.handed ≤ p.citing.last := by
  constructor
  · rintro ⟨c, h⟩
    simp only [present, decide_eq_true_eq] at h
    omega
  · intro h
    exact ⟨early, by simp [present, early]; omega⟩

private theorem monotone (xs : List Pair) (f g : Pair → Bool)
    (h : ∀ p, f p = true → g p = true) : xs.countP f ≤ xs.countP g := by
  induction xs with
  | nil => simp
  | cons p xs ih =>
    have := h p
    cases a : f p <;> cases b : g p <;> simp_all <;> omega

/-- A single ordering for all cases attains each end of the interval. -/
theorem sharp (xs : List Pair) :
    (∀ c, xs.countP strict ≤ xs.countP (present c) ∧
      xs.countP (present c) ≤ xs.countP inclusive) ∧
    xs.countP (present late) = xs.countP strict ∧
    xs.countP (present early) = xs.countP inclusive := by
  refine ⟨fun c => ⟨monotone xs _ _ ?_, monotone xs _ _ ?_⟩, ?_, ?_⟩
  · exact fun p h => (certain p).mpr (of_decide_eq_true h) c
  · exact fun p h => decide_eq_true ((possible p).mp ⟨c, h⟩)
  · apply List.countP_congr
    intro p _
    simp [present, late, strict]
  · apply List.countP_congr
    intro p _
    simp [present, early, inclusive]
    omega

/-- Each step follows a printed reference from a citing to a cited judgment. -/
inductive Follows (xs : List Pair) : Decision → Decision → Prop where
  | one (p) (h : p ∈ xs) : Follows xs p.citing p.cited
  | more {a b c} (left : Follows xs a b) (right : Follows xs b c) : Follows xs a c

def ordered (p : Pair) := decide (p.cited.handed < p.citing.handed)

theorem decreases (xs : List Pair) (ok : xs.all ordered = true)
    (a b : Decision) (path : Follows xs a b) : b.handed < a.handed := by
  induction path with
  | one p h => exact of_decide_eq_true (List.all_eq_true.mp ok p h)
  | more _ _ l r => exact Nat.lt_trans r l

theorem closed (xs : List Pair) (ok : xs.all ordered = true)
    (a b : Decision) (path : Follows xs a b) (d : Nat) (inc : a.handed ≤ d) :
    b.handed ≤ d ∧ a ≠ b := by
  have h := decreases xs ok a b path
  exact ⟨Nat.le_trans (Nat.le_of_lt h) inc, fun e => (Nat.lt_irrefl _) (e ▸ h)⟩

/-- Require n whole calendar days between deliveries. Addition keeps a date
after hand-down out even for n = 0. Subtraction on naturals could hide it. -/
def enough (n : Nat) (p : Pair) := decide (p.cited.handed + n ≤ p.citing.handed)

def boundary (xs : List Pair) (n : Nat) : Bool :=
  xs.all (enough n) && !(xs.all (enough (n+1)))

theorem advance (xs : List Pair) (n : Nat) (atLimit : boundary xs n = true) (k : Nat) :
    xs.all (enough k) = true ↔ k ≤ n := by
  simp only [boundary, Bool.and_eq_true, Bool.not_eq_true', Bool.eq_false_iff] at atLimit
  obtain ⟨within, fails⟩ := atLimit
  constructor
  · intro h
    apply Classical.byContradiction
    intro above
    apply fails
    apply List.all_eq_true.mpr
    intro p hp
    have hk := List.all_eq_true.mp h p hp
    simp only [enough, decide_eq_true_eq] at hk ⊢
    omega
  · intro h
    apply List.all_eq_true.mpr
    intro p hp
    have hn := List.all_eq_true.mp within p hp
    simp only [enough, decide_eq_true_eq] at hn ⊢
    omega

def after (p : Pair) := decide (p.citing.last < p.cited.handed ∧ p.cited.handed < p.citing.handed)
def unheard (p : Pair) := decide (p.citing.last < p.cited.first)
def calls (xs : List Pair) := (xs.map Pair.mentions).sum
def sources (xs : List Pair) := (xs.map (fun p => p.citing.key)).eraseDups.length

end Lexfold.Timeline
