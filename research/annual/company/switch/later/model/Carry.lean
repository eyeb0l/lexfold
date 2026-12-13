/-
One old claim, then one or more periods of uninterrupted new entitlement.
Costs are in whole pence. Step 3 and every signed difference use fifths
of a penny, as in the two-period model. The last period has a claim.
-/
import Switch

namespace Lexfold.Carry
open Lexfold.Switch

structure Spend where
  world : Nat
  counted : Nat

-- 'counted' is European expenditure before the election, UK thereafter.
def add (x y : Spend) : Spend := ⟨x.world + y.world, x.counted + y.counted⟩
def total (x : Spend) := cap x.world x.counted

structure Entry where
  costs : Spend
  claimed : Bool

def lastTotal (x : Spend) (endCost : Spend) : List Spend → Int
  | [] => total (add x endCost)
  | p :: ps => lastTotal (add x p) endCost ps

-- x includes all costs so far. previous is the opening deduction until
-- a claim supplies a new cumulative Step 3 amount.
def claims (x endCost : Spend) (previous : Int) : List Entry → Int
  | [] => total (add x endCost) - previous
  | p :: ps =>
      let y := add x p.costs
      if p.claimed then total y - previous + claims y endCost (total y) ps
      else claims y endCost previous ps

theorem reconcile (x z : Spend) (previous : Int) (ps : List Entry) :
    claims x z previous ps = lastTotal x z (ps.map Entry.costs) - previous := by
  induction ps generalizing x previous with
  | nil => rfl
  | cons p ps ih =>
    simp only [claims, List.map, lastTotal]
    simp only [ih]
    split <;> omega

-- Let E lapse at the first unclaimed entitlement only if that is AP2.
def lapse (old z : Spend) : List Entry → Int
  | [] => total (add old z) - total old
  | p :: ps =>
      let y := add old p.costs
      if p.claimed then total y - total old + claims y z (total y) ps
      else claims y z 0 ps

def missedFirst : List Entry → Bool
  | [] => false
  | p :: _ => !p.claimed

theorem lost_opening (old z : Spend) (ps : List Entry) :
    lapse old z ps - claims old z (total old) ps =
      if missedFirst ps then total old else 0 := by
  cases ps with
  | nil => simp [lapse, missedFirst, claims]
  | cons p ps =>
    cases h : p.claimed <;> simp only [lapse, missedFirst, h, Bool.not_true, Bool.not_false,
      Bool.false_eq_true, ↓reduceIte, claims, reconcile]
    all_goals omega

theorem no_excess (old z : Spend) (ps : List Entry) :
    lapse old z ps = claims old z (total old) ps ↔
      missedFirst ps = false ∨ old.world = 0 ∨ old.counted = 0 := by
  have h := lost_opening old z ps
  cases h1 : missedFirst ps <;> simp [h1] at h ⊢
  · omega
  · unfold total cap ceiling at h ⊢
    omega

-- Mistake in the opposite direction. Deduct the previous period's
-- entitlement even when no claim was made then.
def adjacent (x z : Spend) : List Entry → Int
  | [] => total (add x z) - total x
  | p :: ps =>
      let y := add x p.costs
      (if p.claimed then total y - total x else 0) + adjacent y z ps

def skipped (x : Spend) : List Entry → Int
  | [] => 0
  | p :: ps =>
      let y := add x p.costs
      (if p.claimed then 0 else total y - total x) + skipped y ps

theorem previous_period (x z : Spend) (ps : List Entry) :
    claims x z (total x) ps - adjacent x z ps = skipped x ps := by
  rw [reconcile]
  induction ps generalizing x with
  | nil => simp [lastTotal, adjacent, skipped]
  | cons p ps ih =>
    have h := ih (add x p.costs)
    simp only [List.map, lastTotal, adjacent, skipped]
    split <;> omega

theorem increasing (x y : Spend) : total x ≤ total (add x y) := by
  simp only [total, add, cap, ceiling]
  omega

-- Zero loss requires every missed entitlement to leave Step 3 unchanged.
def flat (x : Spend) : List Entry → Prop
  | [] => True
  | p :: ps => (p.claimed = false → total (add x p.costs) = total x) ∧
      flat (add x p.costs) ps

theorem skipped_steps (x : Spend) (ps : List Entry) :
    0 ≤ skipped x ps ∧ (skipped x ps = 0 ↔ flat x ps) := by
  induction ps generalizing x with
  | nil => simp [skipped, flat]
  | cons p ps ih =>
    have h := increasing x p.costs
    obtain ⟨h₁, h₂⟩ := ih (add x p.costs)
    cases hc : p.claimed <;> simp [skipped, flat, hc, ← h₂] <;> omega

-- AP2 was claimed. Keep its entire Step 3 amount as the deduction in AP3.
def carry (o a b : Spend) := total (add o (add a b)) - total (add o a)
def restart (o a b : Spend) := total (add a b) - total (add o a)
def gap (s : Spend) := 5 * (s.counted : Int) - ceiling s.world
def crossingCaps (o n : Spend) :=
  (0 < gap o ∧ gap n < 0) ∨ (gap o < 0 ∧ 0 < gap n)

-- Relate the three-period definitions to both periods of the earlier model.
theorem link (c : Costs) (b : Spend) :
    let o : Spend := ⟨c.oldWorld, c.oldEurope⟩
    let a : Spend := ⟨c.newWorld, c.newUK⟩
    after c + carry o a b = claims o b (oldE c) [⟨a,true⟩] ∧
    after c + carry o a b = claims o b (oldE c) [⟨a,false⟩] := by
  simp only [claims, add, total, after, both, oldE, step1Only, carry, Nat.add_assoc,
    Bool.false_eq_true, ↓reduceIte, true_and]
  omega

theorem loss (o a b : Spend) :
    let old := gap o
    let later := gap (add a b)
    carry o a b - restart o a b = total o +
      (if 0 < old ∧ later < 0 then min old (-later)
       else if old < 0 ∧ 0 < later then min (-old) later
       else 0) := by
  let n := add a b
  let c : Costs := ⟨o.world, o.counted, 0, n.world, n.counted⟩
  calc
    _ = total o + difference c c.oldEurope := by
      simp only [c, n, difference, both, step1Only, oldE, current, carry, restart, total, add]
      omega
    _ = _ := congrArg (fun d => total o + d) (crossing c)

theorem restart_bounds (o a b : Spend) :
    let loss := carry o a b - restart o a b
    total o ≤ loss ∧ loss ≤ max (5 * (o.counted : Int)) (ceiling o.world) ∧
    (total o < loss ↔ crossingCaps o (add a b)) := by
  let n := add a b
  let c : Costs := ⟨o.world, o.counted, 0, n.world, n.counted⟩
  have h := strict_gain c
  simp only [c, n, after, both, step1Only, oldE, current, oldGap, newGap] at h
  simp only [carry, restart, total, gap, crossingCaps, add] at h ⊢
  refine ⟨by omega, ?_, by omega⟩
  unfold cap ceiling
  omega

-- The upper bound is attained when the combined shortfall or excess
-- on the later costs is large enough to absorb all the old gap.
theorem upper_edge (o a b : Spend) :
    carry o a b - restart o a b = max (5 * (o.counted : Int)) (ceiling o.world) ↔
    (0 ≤ gap o ∧ gap (add a b) ≤ -gap o) ∨
    (gap o ≤ 0 ∧ -gap o ≤ gap (add a b)) := by
  simp only [carry, restart, total, gap, add, cap, ceiling]
  omega

-- A non-negative check will miss both strictly positive alternatives.
theorem positive_pair (o a b : Spend) :
    0 < carry o a b ∧ 0 < restart o a b ↔ total (add o a) < total (add a b) := by
  have low := (restart_bounds o a b).1
  have pos : 0 ≤ total o := by unfold total cap ceiling; omega
  unfold restart at *
  omega

-- AP2 unclaimed. Omitting both old costs and their offset can still lose
-- the pooling gain, even though neither branch counts the old E twice.
theorem omit_both (o a b : Spend) :
    let full := claims o b (total o) [⟨a,false⟩]
    total (add a b) ≤ full ∧
    (total (add a b) < full ↔ crossingCaps o (add a b)) := by
  have h := restart_bounds o a b
  simp only [claims, Bool.false_eq_true, ↓reduceIte, carry, restart, total, add, Nat.add_assoc] at h ⊢
  rw [← h.2.2]
  omega

end Lexfold.Carry
