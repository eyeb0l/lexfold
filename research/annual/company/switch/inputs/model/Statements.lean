/- Independent restatements. The base and E come from the imported calculation. -/
import Inputs

namespace Lexfold.Inputs

open Lexfold.Switch

example : ∀ x y : Costs, common x y →
    before y = cap (x.oldWorld + x.newWorld) (x.oldUK + x.newUK) - oldE x ∧
    after y = cap (x.oldWorld + x.newWorld) (y.oldEurope + y.newUK) - oldE x := calculation

example : ∀ x y : Costs, common x y → before y = before x ∧
    (after y = after x ↔ mixed y = mixed x ∨
      4 * ((x.oldWorld + x.newWorld : Nat) : Int) ≤ 5 * (min (mixed y) (mixed x) : Int)) := sufficient

example : ∀ (p : View) (x : Costs), x.oldEurope ≤ x.oldWorld → ∀ r,
    (r ≤ x.oldWorld ∧ cap x.oldWorld r = oldE x ∧ (p.europe = true → r = x.oldEurope)) ↔
    rMin p x ≤ r ∧ r ≤ rMax p x := european

example : ∀ p x, valid p x → ∀ u v, u + v = totalUK x →
    ((u ≤ x.oldWorld ∧ v ≤ x.newWorld ∧ (p.currentUK = true → v = x.newUK)) ↔
      vMin p x ≤ v ∧ v ≤ vMax p x) := allocation

example : ∀ p x y, valid p x →
    (fits p x y ↔ y.oldWorld = x.oldWorld ∧ y.newWorld = x.newWorld ∧ totalUK y = totalUK x ∧
    rMin p x ≤ y.oldEurope ∧ y.oldEurope ≤ rMax p x ∧
    vMin p x ≤ y.newUK ∧ y.newUK ≤ vMax p x ∧ floorSum p x ≤ mixed y) := choices

example : ∀ p x, valid p x → ∀ s,
    (∃ y, fits p x y ∧ y.oldEurope + y.newUK = s) ↔
      max (rMin p x + vMin p x) (floorSum p x) ≤ s ∧ s ≤ rMax p x + vMax p x := sums

example : ∀ p x, valid p x →
    (∀ y, fits p x y → result x (low p x) ≤ after y ∧ after y ≤ result x (high p x)) ∧
    (∃ y, fits p x y ∧ after y = result x (low p x)) ∧
    (∃ y, fits p x y ∧ after y = result x (high p x)) := sharp

example : ∀ p x, valid p x → upper p x - lower p x =
    min (5 * ((high p x : Int) - low p x))
        (max 0 (ceiling (x.oldWorld + x.newWorld) - 5 * (low p x : Int))) := width

example : ∀ p x, valid p x →
    ((∀ y, fits p x y → after y = after x) ↔
      low p x = high p x ∨ ceiling (x.oldWorld + x.newWorld) ≤ 5 * (low p x : Int)) := identified

example : ∀ p x, valid p x → ∀ z : Int,
    (∃ y, fits p x y ∧ after y = z) ↔ lower p x ≤ z ∧ z ≤ upper p x ∧
    (z + oldE x = ceiling (x.oldWorld + x.newWorld) ∨ (z + oldE x) % 5 = 0) := possible

example : ∀ p x, valid p x →
    ((∃ y, fits p x y ∧ after y = before x) ↔
      lower p x ≤ before x ∧ before x ≤ upper p x) := old_answer

example : ∀ (x : Costs) nested, valid ⟨false,true,nested⟩ x → oldE x < ceiling x.oldWorld →
    ∀ y, fits ⟨false,true,nested⟩ x y → y.oldEurope = x.oldEurope ∧ after y = after x := uncapped

example : ∀ x : Costs, valid ⟨false,true,false⟩ x → oldE x = ceiling x.oldWorld → x.oldWorld % 5 = 0 →
    lower ⟨false,true,false⟩ x = current x ∧
    upper ⟨false,true,false⟩ x - lower ⟨false,true,false⟩ x =
      min (x.oldWorld : Int) (max 0 (4 * (x.newWorld : Int) - 5 * (x.newUK : Int))) := at_cap

example : ∀ (x : Costs) nested, valid ⟨true,false,nested⟩ x →
    low ⟨true,false,nested⟩ x = x.oldEurope +
      (totalUK x - (if nested then x.oldEurope else x.oldWorld)) ∧
    high ⟨true,false,nested⟩ x = x.oldEurope + min (totalUK x) x.newWorld := split_uk

example :
    let a : Costs := ⟨100000000,80000000,60000000,100000000,60000000⟩
    let b : Costs := ⟨100000000,90000000,60000000,100000000,60000000⟩
    let c : Costs := ⟨100000000,90000000,70000000,100000000,50000000⟩
    valid ⟨false,true,true⟩ b ∧ fits ⟨false,true,true⟩ b a ∧ fits ⟨true,false,true⟩ b c ∧
    after a = 300000000 ∧ after b = 350000000 ∧ after c = 300000000 ∧
    before b = 200000000 := paired

end Lexfold.Inputs
