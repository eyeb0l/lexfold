import Detours

namespace Lexfold.Detours

universe u
variable {V : Type u}

example : ∀ (G H : Graph V) (t : V),
    (∀ x y, H x y → G x y) → (∀ x y, G x y → ¬H x y → y = t) →
    ∀ x y n, (∃ m, Walk G x y m ∧ m ≤ n) ↔
      (∃ m, Walk H x y m ∧ m ≤ n) ∨
      (∃ a p q, Walk H x a p ∧ G a t ∧ ¬H a t ∧ Walk H t y q ∧ p + 1 + q ≤ n) := distance_formula

example : ∀ (G H : Graph V) (t : V) (b : Nat),
    (∀ x y, H x y → G x y) → (∀ x y, G x y → ¬H x y → y = t) →
    ((∀ x y, G x y → ¬H x y → ∃ m, Walk H x y m ∧ m ≤ b + 1) ↔
    ∀ x y, ((∃ n, Walk G x y n) ↔ (∃ n, Walk H x y n)) ∧
      ∀ d, Shortest G x y d → ∃ e, Shortest H x y e ∧ d ≤ e ∧ e ≤ d + b) := one_target

example : ∀ (G H : Graph V) (targets : List V) (cost : V → Nat),
    (∀ x y, H x y → G x y) →
    (∀ x y, G x y → ¬H x y → y ∈ targets ∧ ∃ m, Walk H x y m ∧ m ≤ cost y + 1) →
    ∀ x y, (Reach G x y ↔ Reach H x y) ∧
      ∀ d, Shortest G x y d → ∃ e, Shortest H x y e ∧ d ≤ e ∧ e ≤ d + (targets.map cost).sum := many_targets

example : ∀ k b, (stops k b).Nodup ∧ (stops k b).length = k ∧
    (∀ x y, line x y → express k b x y) ∧
    (∀ x y, express k b x y → ¬line x y → y ∈ stops k b ∧ Within line x y (b + 1)) ∧
    (0 < b → ∀ y ∈ stops k b, ∃ x, express k b x y ∧ ¬line x y) ∧
    Shortest (express k b) 0 (k * (b + 1)) k ∧
    Shortest line 0 (k * (b + 1)) (k + k * b) := chain

example : ∀ k b r, (∀ x y, (Reach (express k b) x y ↔ Reach line x y) ∧
    ∀ d, Shortest (express k b) x y d → ∃ e, Shortest line x y e ∧ d ≤ e ∧ e ≤ d + r) ↔
    k * b ≤ r := sharp

example : (∀ x y : Fin 61, original x y ∧ ¬retained x y ↔ (x = 22 ∨ x = 24) ∧ y = 27) ∧
    (∀ z : Fin 61, retained 22 z ∧ retained z 27 ↔ z = 26) ∧
    (∀ z : Fin 61, retained 24 z ∧ retained z 27 ↔ z = 16) := certificate

example : ∀ r, (∀ x y : Fin 61, ((∃ n, Walk original x y n) ↔ (∃ n, Walk retained x y n)) ∧
    ∀ d, Shortest original x y d →
      ∃ e, Shortest retained x y e ∧ d ≤ e ∧ e ≤ d + r) ↔ 1 ≤ r := dated

end Lexfold.Detours
