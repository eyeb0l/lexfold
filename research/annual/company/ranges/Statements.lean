import Scope

open Lexfold.Scope

example : ∀ (d : Direction) (n : Nat), valid d → (n ∈ positions d ↔ covers d n) := membership

example : ∀ (d : Direction), (∀ n, (d.lo ≤ n ∧ n ≤ d.hi) ↔ covers d n) ↔
    (d.how ≠ .pair ∨ d.hi ≤ d.lo + 1) := interval_exact

example : ∀ {xs : List Direction} {a b : Direction} {n : Nat},
    xs.Pairwise apart → a ∈ xs → b ∈ xs → a.host = b.host →
    covers a n → covers b n → a = b := unique_of_apart

example : observations.length = 172 ∧ (∀ d ∈ observations, valid d) ∧
    (observations.flatMap positions).length = 622 ∧
    named.length = 30 ∧ (named.flatMap positions).length = 127 ∧
    (observations.filter (fun d => d.how == .pair && d.lo + 1 < d.hi)).length = 1 := frame

example : named.Pairwise apart := disjoint

example : ∀ {a b : Direction} {n : Nat},
    a ∈ named → b ∈ named → a.host = b.host → covers a n → covers b n → a = b := one_section

example : probes.length = 87 ∧ (∀ p ∈ probes, destinations p = [p.assigned]) ∧
    (probes.filter (fun p => p.assigned == p.linked)).length = 79 ∧
    (∀ p ∈ probes, p.assigned ≠ p.linked ↔ p.host = s27host ∧ 3 ≤ p.position ∧ p.position ≤ 6) := addresses

example : ∀ (read : Nat → Nat → Nat → Nat → Bool),
    ¬ ((read s62.start s62.lo s62.hi 3 = true ↔ covers s62 3) ∧
       (read s105.start s105.lo s105.hi 3 = true ↔ covers s105 3)) := endpoints_insufficient
