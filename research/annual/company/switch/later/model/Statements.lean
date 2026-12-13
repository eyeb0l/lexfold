/- Independently state the scope, opening deduction and bounds. -/
import Carry

namespace Lexfold.Carry
open Lexfold.Switch

example : ∀ (o z : Spend) (e : Int) (xs : List Entry),
    claims o z e xs = lastTotal o z (xs.map Entry.costs) - e := reconcile

example : ∀ (o z : Spend) xs,
    lapse o z xs - claims o z (cap o.world o.counted) xs =
      if missedFirst xs then cap o.world o.counted else 0 := lost_opening

example : ∀ (o z : Spend) xs,
    lapse o z xs = claims o z (cap o.world o.counted) xs ↔
      missedFirst xs = false ∨ o.world = 0 ∨ o.counted = 0 := no_excess

example : ∀ (o z : Spend) xs,
    claims o z (cap o.world o.counted) xs - adjacent o z xs = skipped o xs := previous_period

example : ∀ x y : Spend, cap x.world x.counted ≤
    cap (x.world + y.world) (x.counted + y.counted) := increasing

example : ∀ (o : Spend) xs,
    0 ≤ skipped o xs ∧ (skipped o xs = 0 ↔ flat o xs) := skipped_steps

example : ∀ (x : Costs) (b : Spend),
    let o : Spend := ⟨x.oldWorld, x.oldEurope⟩
    let a : Spend := ⟨x.newWorld, x.newUK⟩
    both x x.oldEurope + carry o a b = claims o b (total o) [⟨a,true⟩] ∧
    both x x.oldEurope + carry o a b = claims o b (total o) [⟨a,false⟩] := link

example : ∀ o a b : Spend,
    let q := gap o
    let r := gap (add a b)
    carry o a b - restart o a b = cap o.world o.counted +
      (if 0 < q ∧ r < 0 then min q (-r)
       else if q < 0 ∧ 0 < r then min (-q) r
       else 0) := loss

example : ∀ o a b : Spend,
    let d := carry o a b - restart o a b
    cap o.world o.counted ≤ d ∧ d ≤ max (5 * (o.counted : Int)) (4 * (o.world : Int)) ∧
    (cap o.world o.counted < d ↔
      (0 < gap o ∧ gap (add a b) < 0) ∨ (gap o < 0 ∧ 0 < gap (add a b))) := restart_bounds

example : ∀ o a b : Spend,
    carry o a b - restart o a b = max (5 * (o.counted : Int)) (4 * (o.world : Int)) ↔
    (0 ≤ gap o ∧ gap (add a b) ≤ -gap o) ∨
    (gap o ≤ 0 ∧ -gap o ≤ gap (add a b)) := upper_edge

example : ∀ o a b : Spend, 0 < carry o a b ∧ 0 < restart o a b ↔
    cap (o.world + a.world) (o.counted + a.counted) <
    cap (a.world + b.world) (a.counted + b.counted) := positive_pair

example : ∀ o a b : Spend,
    let full := claims o b (cap o.world o.counted) [⟨a,false⟩]
    total (add a b) ≤ full ∧ (total (add a b) < full ↔
      (0 < gap o ∧ gap (add a b) < 0) ∨ (gap o < 0 ∧ 0 < gap (add a b))) := omit_both

end Lexfold.Carry
