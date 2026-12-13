/-
  One location in a dated UK legislative document can have several labelled
  versions. We are matching the publisher's labels. Application and force are
  deliberately outside the return type. No imports beyond Lean's core.
-/
set_option autoImplicit false
namespace Lexfold

inductive Country where
  | england | wales | scotland | northernIreland
  deriving DecidableEq, Repr

structure Surface where
  key : String
  countries : List Country
  deriving DecidableEq, Repr

inductive Match where
  | none
  | one (key : String)
  | several
  deriving DecidableEq, Repr

def add (key : String) : Match → Match
  | .none => .one key
  | _ => .several

/-- Single pass. In particular we never prefer the first or most specific label. -/
def route (q : Country) : List Surface → Match
  | [] => .none
  | v :: vs =>
    let remaining := route q vs
    if q ∈ v.countries then add v.key remaining else remaining

/-- Specification for a reader who first writes out the full candidate list. -/
def candidates (q : Country) (vs : List Surface) : List String :=
  (vs.filter fun v => decide (q ∈ v.countries)).map Surface.key

def classify : List String → Match
  | [] => .none
  | [key] => .one key
  | _ :: _ :: _ => .several

private theorem cons (k : String) (xs : List String) :
    add k (classify xs) = classify (k :: xs) := by
  match xs with
  | [] | [_] | _ :: _ :: _ => rfl

theorem correspondence (q : Country) (vs : List Surface) :
    route q vs = classify (candidates q vs) := by
  induction vs with
  | nil => rfl
  | cons v vs ih =>
    by_cases h : q ∈ v.countries
    · rw [route, ite_eq_left h, ih, cons]
      simp [candidates, h]
    · rw [route, ite_eq_right h, ih]
      simp [candidates, h]

theorem only (q : Country) (vs : List Surface) (k : String) :
    route q vs = .one k ↔ candidates q vs = [k] := by
  rw [correspondence]
  match candidates q vs with
  | [] | [_] | _ :: _ :: _ => simp [classify]

theorem missing (q : Country) (vs : List Surface) :
    route q vs = .none ↔ candidates q vs = [] := by
  rw [correspondence]
  match candidates q vs with
  | [] | [_] | _ :: _ :: _ => simp [classify]

theorem conflict (q : Country) (vs : List Surface) :
    route q vs = .several ↔ 2 ≤ (candidates q vs).length := by
  rw [correspondence]
  match candidates q vs with
  | [] | [_] | _ :: _ :: _ => simp [classify]

/-- Finding another version cannot resolve a known overlap. -/
theorem stillConflict (q : Country) (vs more : List Surface)
    (h : route q vs = .several) : route q (vs ++ more) = .several := by
  rw [conflict] at *
  simp only [candidates, List.filter_append, List.map_append, List.length_append] at *
  omega

/-- Two records, even with the same key, must not be silently identified. -/
theorem duplicate (q : Country) (a b : Surface) (vs : List Surface)
    (ha : q ∈ a.countries) (hb : q ∈ b.countries) :
    route q (a :: b :: vs) = .several := by
  cases h : route q vs <;> simp [route, ha, hb, add, h]

end Lexfold
