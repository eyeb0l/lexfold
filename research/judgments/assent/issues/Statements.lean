import Assent

open Lexfold.Assent

-- Type checks for the intended questions. A further premise changes the type
-- even where the original proof could establish that weaker statement.
example : ∀ (known : List Answer) (n : Nat),
    (∀ rest : List Answer, rest.length = n → strict (known ++ rest)) ↔
      known.length + n < 2 * known.count .yes := guaranteed

example : ∀ (known : List Answer) (n : Nat),
    (∃ rest : List Answer, rest.length = n ∧ strict (known ++ rest)) ↔
      known.length + n < 2 * (known.count .yes + n) := possible

example : worlds.Nodup ∧ ∀ w : Joins, w ∈ worlds := exhaustive

example : worlds.length = 27 ∧ wins .enforcement = 1 ∧ wins .remedy = 7 ∧ wins .neither = 19 := distribution

example : ∀ w : Joins, majority (complete w) = .enforcement ↔ w = actual := identification

example : ¬ ∃ f : List Answer → List Answer → Result,
    ∀ w : Joins, f (panel dismissal) (writers duty) = majority (complete w) := insufficient

example : ∀ k : Nat, k ≤ 3 →
    ((∀ rest : List Answer, rest.length = 3 - k →
      strict (writers duty ++ List.replicate k .yes ++ rest)) ↔ k = 3) := each_join_matters

example : complete actual = panel duty ∧ (panel dismissal).count .yes = 7 ∧
    (panel duty).count .yes = 4 ∧ (panel duty).count .no = 2 ∧
    (panel duty).count .reserved = 1 ∧ (panel remedialEffect).count .yes = 6 ∧
    (panel butFor).count .yes = 1 ∧ (panel consent).count .yes = 7 ∧
    (panel murad).count .yes = 1 ∧ (panel rate).count .yes = 0 := reported

example : majority (panel duty) = .enforcement ∧ majority (panel lostCondition) = .remedy ∧
    (panel lostCondition).count .no = 6 := reversal

example : (panel profitShare).count .yes = 2 ∧
    ((panel profitShare).map includeInference).count .yes = 7 := profit_share

example : ∀ b r : Bool,
    (applications b r).count .yes = 2 + 4 * b.toNat + r.toNat ∧
    (strict (applications b r) ↔ b = true) := decisive_application
