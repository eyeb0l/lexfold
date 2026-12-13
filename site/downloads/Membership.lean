import Init

/-!
Commonhold and Leasehold Reform Act 2002. Only the numerical conditions for
one English building are represented. All qualifying tenants are distinct,
each holding one flat. At the date of the claim notice, f counts all flats,
q counts those with qualifying tenants, and m counts qualifying members.
In particular, agreeing to join is not counted as membership. The model
does not infer the consequences of omitting a notice or a power to object.
-/
namespace Lexfold.Membership

/-- Section 72(1)(b) and (c), separately from other requirements. -/
abbrev premises (f q : Nat) : Prop := 2 ≤ q ∧ 2 * f ≤ 3 * q

/-- Section 79(3)–(5). The exception counts qualifying tenants. -/
abbrev membership (f q m : Nat) : Prop :=
  (q = 2 ∧ m = 2) ∨ (q ≠ 2 ∧ f ≤ 2 * m)

/-- Only the definition of a sufficient number in section 81(2). -/
abbrev enough (f m : Nat) : Prop := 1 < m ∧ f ≤ 2 * m

/-- Keep the exception and substitute qualifying tenants for flats. -/
abbrev shorthand (q m : Nat) : Prop :=
  (q = 2 ∧ m = 2) ∨ (q ≠ 2 ∧ q ≤ 2 * m)

/-- Change the exception to two flats, leaving the usual denominator intact. -/
abbrev byFlats (f m : Nat) : Prop :=
  (f = 2 ∧ m = 2) ∨ (f ≠ 2 ∧ f ≤ 2 * m)

def minimum (f : Nat) := max 2 ((f + 1) / 2)

theorem sufficient_number (f q m : Nat) (flats : q ≤ f) (members : m ≤ q)
    (eligible : premises f q) : membership f q m ↔ enough f m := by
  unfold premises at eligible
  unfold membership enough
  omega

theorem lower_bound (f q : Nat) (flats : q ≤ f) (eligible : premises f q) :
    minimum f ≤ q ∧ ∀ m ≤ q, membership f q m ↔ minimum f ≤ m := by
  unfold minimum membership premises at *
  constructor
  · omega
  · intro m hm
    omega

/-- The original predicates need not agree on a building that fails section 72. -/
theorem outside (f q m : Nat) (flats : q ≤ f) (members : m ≤ q) :
    (membership f q m ∧ ¬ enough f m) ↔
    (f = 0 ∧ q = 0 ∧ m = 0) ∨ (1 ≤ f ∧ f ≤ 2 ∧ q = 1 ∧ m = 1) ∨
    (5 ≤ f ∧ q = 2 ∧ m = 2) := by
  unfold membership enough
  omega

theorem converse (f q m : Nat) (members : m ≤ q) :
    enough f m → membership f q m := by
  unfold enough membership
  omega

theorem two_flats (f q m : Nat) (flats : q ≤ f) (members : m ≤ q)
    (eligible : premises f q) : byFlats f m ↔ membership f q m := by
  unfold premises at eligible
  unfold membership byFlats
  omega

theorem half_alone (f q m : Nat) (flats : q ≤ f) (members : m ≤ q)
    (eligible : premises f q) :
    (f ≤ 2 * m ∧ ¬ membership f q m) ↔ f = 2 ∧ q = 2 ∧ m = 1 := by
  unfold premises at eligible
  unfold membership
  omega

theorem one_way (f q m : Nat) (flats : q ≤ f) :
    membership f q m → shorthand q m := by
  unfold membership shorthand
  omega

theorem changed (f q m : Nat) :
    (shorthand q m ∧ ¬ membership f q m) ↔ q ≠ 2 ∧ q ≤ 2 * m ∧ 2 * m < f := by
  unfold membership shorthand
  omega

theorem first_case (f q m : Nat) (flats : q ≤ f) (members : m ≤ q)
    (eligible : premises f q) (small : f ≤ 5) :
    (shorthand q m ∧ ¬ membership f q m) ↔ f = 5 ∧ q = 4 ∧ m = 2 := by
  rw [changed]
  unfold premises at eligible
  omega

theorem always_agree (f q : Nat) (flats : q ≤ f) (eligible : premises f q) :
    (∀ m ≤ q, membership f q m ↔ shorthand q m) ↔
      q = 2 ∨ f = q ∨ (f = q + 1 ∧ f % 2 = 0) := by
  unfold premises at eligible
  unfold membership shorthand
  constructor
  · intro all
    specialize all ((q + 1) / 2) (by omega)
    omega
  · intro h m hm
    omega

/-- Sharp maximum of the shortfall in members. Take the smallest permitted q. -/
theorem greatest_gap (f : Nat) (large : 4 ≤ f) :
    (∀ q m, q ≤ f → m ≤ q → premises f q → shorthand q m →
      minimum f - m ≤ (f + 1) / 2 - (f + 2) / 3) ∧
    (∃ q m, q ≤ f ∧ m ≤ q ∧ premises f q ∧ shorthand q m ∧
      minimum f - m = (f + 1) / 2 - (f + 2) / 3) := by
  unfold minimum premises shorthand
  constructor
  · intro q m h1 h2 h3 h4
    omega
  · exact ⟨(2 * f + 2) / 3, (f + 2) / 3, by omega⟩

theorem any_gap (k : Nat) (positive : 0 < k) :
    premises (6 * k) (4 * k) ∧ shorthand (4 * k) (2 * k) ∧
    ¬ membership (6 * k) (4 * k) (2 * k) ∧ minimum (6 * k) - 2 * k = k := by
  unfold premises shorthand membership minimum
  omega

/-- With known members and uncertainty only about non-members, increasing
the number of qualifying tenants cannot spoil a passing result. -/
theorem later_evidence (f q r m : Nat) (members : m ≤ q) (more : q ≤ r)
    (accepted : premises f q ∧ membership f q m) :
    premises f r ∧ membership f r m := by
  unfold premises membership at *
  omega

/-- The substitute denominator can produce the opposite movement. -/
theorem reverse_direction (q r m : Nat) (many : 2 < q) (more : q ≤ r) :
    (shorthand q m ∧ ¬ shorthand r m) ↔ q ≤ 2 * m ∧ 2 * m < r := by
  unfold shorthand
  omega

end Lexfold.Membership
