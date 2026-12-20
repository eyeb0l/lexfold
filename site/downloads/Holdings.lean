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


/-!
Count holdings before applying the numerical tests in Membership.

A row represents a flat. An empty row means no qualifying tenant. Otherwise
each qualifying holder occurs once, with an identifier and a Boolean for
established membership in that capacity at the claim date. One person can
occur on several rows. Joint holders count together and only a complete row
counts towards support. The caller must establish the rights and admissions.
No invitation, remedy or conclusion about entitlement is encoded here.
-/

namespace Lexfold.Holdings
open Lexfold.Membership

abbrev Flat := List (Nat × Bool)
abbrev Block := List Flat

def names (r : Flat) : List Nat := (r.filter Prod.snd).map Prod.fst
def present (r : Flat) : Nat := if r.isEmpty then 0 else 1
def represented (r : Flat) : Nat :=
  if r.isEmpty then 0 else if (names r).length = r.length then 1 else 0
def partialOnly (r : Flat) : Nat :=
  if 0 < (names r).length ∧ (names r).length < r.length then 1 else 0
def additional (r : Flat) : Nat := (names r).length - 1

def tally (f : Flat → Nat) (b : Block) : Nat := (b.map f).sum
def entries (b : Block) : List Nat := b.flatMap names

def people : List Nat → Nat
  | [] => 0
  | p :: ps => people ps + if p ∈ ps then 0 else 1

def repeats : List Nat → Nat
  | [] => 0
  | p :: ps => repeats ps + if p ∈ ps then 1 else 0

abbrev supported (b : Block) : Prop :=
  membership b.length (tally present b) (tally represented b)
abbrev threshold (b : Block) : Nat := minimum b.length

/-- Each recorded entry either supplies the one complete membership for the
flat, starts an incomplete group, or adds a name to an existing group. -/
theorem one_flat (r : Flat) :
    represented r + partialOnly r + additional r = (names r).length := by
  have h : (names r).length ≤ r.length := by
    unfold names
    rw [List.length_map]
    exact List.length_filter_le _ _
  unfold represented partialOnly additional
  cases r with
  | nil => decide
  | cons p rest =>
    simp only [List.isEmpty_cons, Bool.false_eq_true, ite_false, List.length_cons] at *
    split <;> split <;> omega

theorem bounded (b : Block) :
    tally represented b ≤ tally present b ∧ tally present b ≤ b.length := by
  induction b with
  | nil => decide
  | cons r b ih =>
    have h : represented r ≤ present r ∧ present r ≤ 1 := by
      unfold represented present
      split <;> first | omega | (split <;> omega)
    simp only [tally, List.map_cons, List.sum_cons, List.length_cons] at *
    omega

theorem accounted (b : Block) :
    tally represented b + tally partialOnly b + tally additional b = (entries b).length := by
  induction b with
  | nil => decide
  | cons r b ih =>
    have h := one_flat r
    simp only [tally, entries, List.map_cons, List.sum_cons, List.flatMap_cons,
      List.length_append] at *
    omega

theorem repeated (xs : List Nat) : people xs + repeats xs = xs.length := by
  induction xs with
  | nil => decide
  | cons p ps ih =>
    rw [people, repeats, List.length_cons]
    split <;> omega

/-- Discrepancies can cancel. The count of names alone loses both causes. -/
theorem balance (b : Block) :
    tally represented b + tally additional b + tally partialOnly b =
      people (entries b) + repeats (entries b) := by
  have := accounted b
  have := repeated (entries b)
  omega

theorem headcount_high (b : Block) :
    tally represented b < people (entries b) ↔
      repeats (entries b) < tally additional b + tally partialOnly b := by
  have := balance b
  omega

theorem headcount_low (b : Block) :
    people (entries b) < tally represented b ↔
      tally additional b + tally partialOnly b < repeats (entries b) := by
  have := balance b
  omega

/-- The old reduction to a single minimum still holds once the inputs count
qualifying flats and complete holdings, including the two-tenant branch. -/
theorem required (b : Block) (building : premises b.length (tally present b)) :
    supported b ↔ threshold b ≤ tally represented b := by
  obtain ⟨members, flats⟩ := bounded b
  exact (lower_bound _ _ flats building).2 _ members

theorem enough_agrees (b : Block) (building : premises b.length (tally present b)) :
    supported b ↔ enough b.length (tally represented b) := by
  rw [required b building]
  unfold threshold minimum enough
  omega

theorem wrong_headcount (b : Block) (building : premises b.length (tally present b)) :
    (supported b ↔ threshold b ≤ people (entries b)) ↔
    (threshold b ≤ min (tally represented b) (people (entries b)) ∨
     max (tally represented b) (people (entries b)) < threshold b) := by
  rw [required b building]
  omega

theorem partial_credit (b : Block) (building : premises b.length (tally present b)) :
    (threshold b ≤ tally represented b + tally partialOnly b ∧ ¬ supported b) ↔
    (tally represented b < threshold b ∧
     threshold b - tally represented b ≤ tally partialOnly b) := by
  rw [required b building]
  omega

end Lexfold.Holdings
