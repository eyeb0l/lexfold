import Membership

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
