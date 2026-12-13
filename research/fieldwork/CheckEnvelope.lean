import Envelope

open Lexfold.Pilot

example : ∀ r v, possible r v ↔ observed r ≤ v ∧ v ≤ observed r + uncertain r := one
example : ∀ rs k, attainable rs k ↔ certain rs ≤ k ∧ k ≤ certain rs + missing rs := counts
example : ∀ c s,
    (∀ z, possibleGap c s z →
      gap c s (certain c) (certain s + missing s) ≤ z ∧
      z ≤ gap c s (certain c + missing c) (certain s)) ∧
    possibleGap c s (gap c s (certain c) (certain s + missing s)) ∧
    possibleGap c s (gap c s (certain c + missing c) (certain s)) := sharp
example : ∀ c s, interval c s = none ↔ c = [] ∨ s = [] := unavailable
example : ∀ rs n,
    certain (List.replicate n [.O] ++ rs) = certain rs ∧
    missing (List.replicate n [.O] ++ rs) = n + missing rs := unretained
