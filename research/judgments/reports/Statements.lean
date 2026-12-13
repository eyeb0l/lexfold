import Pairs

open Lexfold.Reports

-- These signatures are separate from the proofs. Even a true but weaker
-- claim, for example one with a new premise, must fail these checks.
example : ∀ (back : Bool) (xs : List Fact), flag back xs = true ↔
    ∃ x ∈ xs, ∃ y ∈ xs, key back x = key back y ∧ answer back x ≠ answer back y := flag_iff

example : ∀ (back : Bool) (xs : List Fact),
    (∃ rule : Rule, ∀ x ∈ xs, rule (key back x) = answer back x) ↔
      flag back xs = false := possible

example : ∀ (back : Bool) (group : List Fact) (k : Key) (old fresh : String),
    (∀ x ∈ group, key back x = k ∧ answer back x = old) → old ≠ fresh →
    ∀ pick : Fact → Bool, flag back (group.map (edit back pick fresh)) = true ↔
      (∃ x ∈ group, pick x = true) ∧ (∃ y ∈ group, pick y = false) := detection

example : ∀ (back : Bool) (group : List Fact) (k : Key) (old fresh : String),
    (∀ x ∈ group, key back x = k ∧ answer back x = old) → old ≠ fresh →
    ∀ (label : Fact → String) (a : Fact), a ∈ group →
      (flag back (group.map (edit back (fun x => label x == label a) fresh)) = true ↔
      ∃ y ∈ group, label y ≠ label a) := one_place

example : ∀ (back : Bool) (xs : List Fact) (fresh : String),
    flag back (xs.map (edit back (fun _ => true) fresh)) = false := uniform

example : ∀ (book : Book) (x y : Fact), incompatible x y = true →
    missed book x = true ∨ missed book y = true := one_loss

example : ∀ (xs : List Fact) (pairs : Packing) (rest : List Fact),
    xs.Perm (ends pairs ++ rest) →
    (∀ p ∈ pairs, incompatible p.1 p.2 = true) → ∀ book : Book,
    pairs.length ≤ xs.countP (missed book) := lower

example : ∀ (xs : List Fact) (pairs : Packing) (rest : List Fact),
    xs.Perm (ends pairs ++ rest) →
    (∀ p ∈ pairs, incompatible p.1 p.2 = true) →
    ∀ book : Book, xs.countP (missed book) = pairs.length →
    ∀ x y : Fact, y ∈ rest → incompatible x y = true → missed book x = true := forced

example : witness.length = 8 ∧ (∀ p ∈ witness, incompatible p.1 p.2 = true) ∧
    pressure.length = 4 ∧ (∀ p ∈ pressure, incompatible p.1 p.2 = true) := certificate

example : ∀ xs rest : List Fact, xs.Perm (ends witness ++ rest) →
    ∀ book : Book, 8 ≤ xs.countP (missed book) := eight

example : ∀ xs rest : List Fact, xs.Perm (ends witness ++ rest) →
    (∀ p ∈ pressure, p.2 ∈ rest) →
    ∀ book : Book, xs.countP (missed book) = 8 →
    ∀ p ∈ pressure, missed book p.1 = true := necessary
