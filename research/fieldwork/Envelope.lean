import Init

/-!
A reader contributes at most one material error to the primary measure.
An unfinished file can conceal an error. A referral is an observed decision.
The two groups may differ in size. All comparisons use signed numerators
over the same positive denominator. No probabilities are assumed.
-/
namespace Lexfold.Pilot

inductive Mark where
  | M | U | O | C
  deriving DecidableEq

abbrev Reader := List Mark
abbrev Group := List Reader

def observed (r : Reader) : Nat := if .M ∈ r then 1 else 0
def uncertain (r : Reader) : Nat := if .O ∈ r ∧ .M ∉ r then 1 else 0

/-- A possible outcome for one reader after resolving any missing work. -/
def possible (r : Reader) (v : Nat) : Prop :=
  (v = 0 ∧ .M ∉ r) ∨ (v = 1 ∧ (.M ∈ r ∨ .O ∈ r))

theorem one (r : Reader) (v : Nat) :
    possible r v ↔ observed r ≤ v ∧ v ≤ observed r + uncertain r := by
  by_cases m : .M ∈ r <;> by_cases o : .O ∈ r <;>
    simp [possible, observed, uncertain, m, o] <;> omega

def certain : Group → Nat
  | [] => 0
  | r :: rs => observed r + certain rs

def missing : Group → Nat
  | [] => 0
  | r :: rs => uncertain r + missing rs

def attainable : Group → Nat → Prop
  | [], k => k = 0
  | r :: rs, k => ∃ v t, possible r v ∧ attainable rs t ∧ k = v + t

/-- Every integer between the two counts is achievable, including the endpoints. -/
theorem counts (rs : Group) (k : Nat) :
    attainable rs k ↔ certain rs ≤ k ∧ k ≤ certain rs + missing rs := by
  induction rs generalizing k with
  | nil => simp [attainable, certain, missing]
  | cons r rs ih =>
    simp only [attainable, certain, missing, one, ih]
    constructor
    · rintro ⟨v, t, hv, ht, hk⟩
      omega
    · intro h
      let v := max (observed r) (k - (certain rs + missing rs))
      refine ⟨v, k - v, ?_, ?_, ?_⟩ <;> dsimp [v] <;> omega

/-- Signed numerator of the card rate less the sheet rate. -/
def gap (c s : Group) (a b : Nat) : Int :=
  (↑(a * s.length) : Int) - ↑(b * c.length)

def possibleGap (c s : Group) (z : Int) : Prop :=
  ∃ a b, attainable c a ∧ attainable s b ∧ z = gap c s a b

def lower (c s : Group) := gap c s (certain c) (certain s + missing s)
def upper (c s : Group) := gap c s (certain c + missing c) (certain s)

/-- Cross the endpoints. The other group's worst case gives the lower difference. -/
theorem sharp (c s : Group) :
    (∀ z, possibleGap c s z → lower c s ≤ z ∧ z ≤ upper c s) ∧
    possibleGap c s (lower c s) ∧ possibleGap c s (upper c s) := by
  refine ⟨?_, ?_, ?_⟩
  · rintro z ⟨a, b, ha, hb, rfl⟩
    have h₁ := Nat.mul_le_mul_right s.length ((counts c a).mp ha).1
    have h₂ := Nat.mul_le_mul_right s.length ((counts c a).mp ha).2
    have h₃ := Nat.mul_le_mul_right c.length ((counts s b).mp hb).1
    have h₄ := Nat.mul_le_mul_right c.length ((counts s b).mp hb).2
    unfold lower upper gap
    omega
  · refine ⟨certain c, certain s + missing s, ?_, ?_, rfl⟩ <;> rw [counts] <;> omega
  · refine ⟨certain c + missing c, certain s, ?_, ?_, rfl⟩ <;> rw [counts] <;> omega

def interval (c s : Group) : Option (Int × Int × Nat) :=
  if c.length * s.length = 0 then none
  else some (lower c s, upper c s, c.length * s.length)

theorem unavailable (c s : Group) :
    interval c s = none ↔ c = [] ∨ s = [] := by
  cases c <;> cases s <;> simp [interval, Nat.mul_eq_zero]

/-- Each allocation without retained data can be represented by a single unknown. -/
theorem unretained (rs : Group) (n : Nat) :
    certain (List.replicate n [.O] ++ rs) = certain rs ∧
    missing (List.replicate n [.O] ++ rs) = n + missing rs := by
  induction n with
  | zero => simp
  | succ n ih =>
    rw [List.replicate_succ, List.cons_append, certain, missing, ih.1, ih.2]
    simp [observed, uncertain]
    omega

end Lexfold.Pilot
