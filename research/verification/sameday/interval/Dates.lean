/-
Two comparisons can use different events. The test of a comparison is not a
decision that it governs. Dates are positive ordinals. A separation of zero
allows two events in a specified order within the same day.
-/
import Init

namespace Lexfold.Departure

structure Events where
  prison : Nat
  country : Nat

def ordered (t : Events) : Prop := 0 < t.prison ∧ t.prison ≤ t.country

inductive Field where
  | prison | country
  deriving DecidableEq

def event (t : Events) : Field → Nat
  | .prison => t.prison
  | .country => t.country

abbrev Selection := Field × Field

def earlier (cut : Nat) (t : Events) (i : Field) : Bool := decide (event t i < cut)
def later (cut : Nat) (t : Events) (i : Field) : Bool := decide (cut ≤ event t i)

def readDates (cut : Nat) (t : Events) (s : Selection) : Bool × Bool :=
  (earlier cut t s.1, later cut t s.2)

def spans (cut : Nat) (t : Events) : Prop := t.prison < cut ∧ cut ≤ t.country

def separates (cut : Nat) (rows : List Events) : Prop :=
  ∀ x y : Selection, x ≠ y → ∃ t ∈ rows, readDates cut t x ≠ readDates cut t y

-- The earlier test uses exit from the country. The later one uses prison departure.
theorem neither (cut : Nat) (t : Events) :
    readDates cut t (.country,.prison) = (false,false) ↔ spans cut t := by
  simp [readDates, earlier, later, spans]
  simp [event]
  omega

theorem never_both (cut : Nat) (t : Events) (valid : ordered t) :
    readDates cut t (.country,.prison) ≠ (true,true) := by
  simp [readDates, earlier, later]
  simp [event]
  unfold ordered at valid
  omega

theorem comparisons (cut : Nat) (t : Events) (valid : ordered t) (x y : Selection) :
    readDates cut t x = readDates cut t y ↔ x = y ∨ ¬spans cut t := by
  obtain ⟨a,b⟩ := x
  obtain ⟨d,e⟩ := y
  unfold ordered at valid
  cases a <;> cases b <;> cases d <;> cases e <;>
    simp [spans, readDates, earlier, later] <;> simp [event] <;> omega

theorem distinguishing (cut : Nat) (rows : List Events) (valid : ∀ t ∈ rows, ordered t) :
    separates cut rows ↔ ∃ t ∈ rows, spans cut t := by
  constructor
  · intro sep
    obtain ⟨t,mem,ne⟩ := sep (.country,.prison) (.prison,.prison) (by decide)
    exact ⟨t,mem,Classical.byContradiction (fun no =>
      ne ((comparisons cut t (valid t mem) _ _).mpr (.inr no)))⟩
  · rintro ⟨t,mem,yes⟩ x y different
    exact ⟨t,mem,fun same => ((comparisons cut t (valid t mem) x y).mp same).elim
      different (fun absent => absent yes)⟩

theorem later_alone (cut : Nat) :
    ∃ x y : Selection, x ≠ y ∧ ∀ t, (readDates cut t x).2 = (readDates cut t y).2 := by
  exact ⟨(.prison,.country),(.country,.country),by decide,fun _ => rfl⟩

-- A chosen limit on the distance between the events is not a legal deadline.
def fits (p u n : Nat) : Prop := 0 < p ∧ p ≤ u ∧ u ≤ p + n

def missingExit (p c n : Nat) : Bool := decide (p < c ∧ c ≤ p + n)
def missingPrison (u c n : Nat) : Bool := decide (1 < c ∧ c ≤ u ∧ u < c + n)

theorem exit_unknown (p c n : Nat) (positive : 0 < p) :
    missingExit p c n = true ↔
      ∃ u v, fits p u n ∧ fits p v n ∧ u < c ∧ c ≤ v := by
  simp only [missingExit, decide_eq_true_eq, fits]
  constructor
  · intro h
    exact ⟨p,c,by omega⟩
  · rintro ⟨u,v,h⟩
    omega

theorem prison_unknown (u c n : Nat) :
    missingPrison u c n = true ↔
      ∃ p q, fits p u n ∧ fits q u n ∧ p < c ∧ c ≤ q := by
  simp only [missingPrison, decide_eq_true_eq, fits]
  constructor
  · intro h
    exact ⟨c-1,u,by omega⟩
  · rintro ⟨p,q,h⟩
    omega

-- The following calendars are isolated arithmetic. In particular a return to
-- custody is supplied separately. No date selection above chooses a calendar.
structure Calendar where
  out : Nat
  back : Nat
  release : Nat
  expiry : Nat

def possible (x : Calendar) : Prop :=
  0 < x.out ∧ x.out < x.back ∧ x.out < x.release ∧
  x.back < x.expiry ∧ x.release ≤ x.expiry

def balance (x : Calendar) := x.release - x.out
def delay (x : Calendar) := x.back - x.out - 1
def candidate (x : Calendar) := x.back + balance x - 1

def capped (x : Calendar) := (min (candidate x) x.expiry, x.expiry)
def deferred (x : Calendar) := (x.release + delay x, x.expiry + delay x)

theorem inclusive (x : Calendar) (h : possible x) :
    x.back ≤ candidate x ∧ candidate x - x.back + 1 = balance x := by
  unfold possible at h
  unfold candidate balance
  omega

theorem coincide (x : Calendar) (h : possible x) :
    candidate x = (deferred x).1 := by
  unfold possible at h
  simp only [candidate, balance, deferred, delay]
  omega

theorem difference (x : Calendar) (h : possible x) :
    (capped x).1 ≤ (deferred x).1 ∧
    (deferred x).1 - (capped x).1 = delay x - (x.expiry - x.release) := by
  unfold possible at h
  simp only [capped, candidate, balance, deferred, delay]
  omega

theorem same_release (x : Calendar) (h : possible x) :
    (capped x).1 = (deferred x).1 ↔ delay x ≤ x.expiry - x.release := by
  unfold possible at h
  simp only [capped, candidate, balance, deferred, delay]
  omega

theorem same_pair (x : Calendar) (h : possible x) :
    capped x = deferred x ↔ x.back = x.out + 1 := by
  unfold possible at h
  simp only [capped, candidate, balance, deferred, delay, Prod.mk.injEq]
  omega

theorem hidden (out : Nat) (positive : 0 < out) :
    ∃ x, possible x ∧ x.out = out ∧ (capped x).1 = (deferred x).1 ∧
      (capped x).2 ≠ (deferred x).2 := by
  refine ⟨⟨out,out+2,out+3,out+5⟩,?_⟩
  simp only [true_and, possible, capped, candidate, balance, deferred, delay]
  omega

theorem visible (out excess : Nat) (positive : 0 < out) (extra : 0 < excess) :
    ∃ x, possible x ∧ x.out = out ∧ (deferred x).1 = (capped x).1 + excess := by
  refine ⟨⟨out,out+excess+1,out+excess+2,out+excess+2⟩,?_⟩
  simp only [true_and, possible, capped, candidate, balance, deferred, delay]
  omega

end Lexfold.Departure
