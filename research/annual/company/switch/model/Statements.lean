/- Restate the claims separately, expanding the main comparisons. -/
import Switch

namespace Lexfold.Switch

example : ∀ x : Costs,
    after x - current x =
      if 0 < oldGap x ∧ newGap x < 0 then min (oldGap x) (-newGap x)
      else if oldGap x < 0 ∧ 0 < newGap x then min (-oldGap x) (newGap x)
      else 0 := crossing

example : ∀ x : Costs, current x ≤ after x ∧
    (current x < after x ↔
      (0 < oldGap x ∧ newGap x < 0) ∨ (oldGap x < 0 ∧ 0 < newGap x)) := strict_gain

example : ∀ x : Costs, x.newUK ≤ x.newWorld →
    current x ≤ both x x.oldEurope ∧
    both x x.oldEurope ≤ max (5 * (x.newUK : Int)) (4 * (x.newWorld : Int)) ∧
    max (5 * (x.newUK : Int)) (4 * (x.newWorld : Int)) ≤ 5 * (x.newWorld : Int) := current_bounds

example : ∀ (x : Costs) q,
    step1Only x q - oldE x - current x =
      min (5 * (q : Int) - oldE x + (5 * (x.newUK : Int) - current x))
          (4 * (x.oldWorld : Int) - oldE x + (4 * (x.newWorld : Int) - current x)) := two_limits

example : ∀ (x : Costs) q,
    (step1Only x q - oldE x < current x ↔
      5 * (q : Int) + (5 * (x.newUK : Int) - current x) < oldE x) ∧
    (step1Only x q - oldE x < 0 ↔ 5 * ((q : Int) + x.newUK) < oldE x) := reversal

example : ∀ (x : Costs) (q r : Nat), q ≤ r →
    both x r - both x q =
      min (5 * ((r : Int) - q))
          (max 0 (ceiling (x.oldWorld + x.newWorld) - 5 * ((q : Int) + x.newUK))) := substitution

example : ∀ (x : Costs) s t, s < 739581 → 739581 ≤ t →
    selected x s = both x x.oldUK ∧ selected x t = both x x.oldEurope ∧
    (selected x s = selected x t ↔
      x.oldUK = x.oldEurope ∨
      ceiling (x.oldWorld + x.newWorld) ≤ 5 * ((min x.oldUK x.oldEurope : Nat) + (x.newUK : Int))) := boundary

example : ∀ (x : Costs) q,
    (current x ≠ step1Only x q ∧ current x ≠ step4Only x ∧ current x ≠ both x q ∧
     step1Only x q ≠ step4Only x ∧ step1Only x q ≠ both x q ∧ step4Only x ≠ both x q) ↔
    0 < oldE x ∧ current x < step1Only x q ∧ current x ≠ both x q := identification

example : ∀ a b : Int, 0 ≤ a → 0 ≤ b →
    projected a = some (17 * a) ∧ projected b = some (17 * b) ∧
    (projected a = projected b ↔ a = b) ∧ (17 * a < 17 * b ↔ a < b) := rate

example : ∀ n : Nat, 0 < n →
    let x : Costs := ⟨100*n, 95*n, 70*n, 60*n, 36*n⟩
    0 < before x ∧ before x < current x ∧ current x < after x ∧
    before x = 130 * (n : Int) ∧ current x = 180 * (n : Int) ∧ after x = 240 * (n : Int) := reversal_family

example : ∀ u : Nat, u ≤ 100000000 →
    let x : Costs := ⟨100000000, 90000000, u, 100000000, 60000000⟩
    current x = 300000000 ∧ oldE x = 400000000 ∧
    step1Only x x.oldEurope = 750000000 ∧ step4Only x = -100000000 ∧
    after x = 350000000 ∧ projected (after x) = some 5950000000 ∧
    before x = 5 * (u : Int) - 100000000 := company_b

end Lexfold.Switch
