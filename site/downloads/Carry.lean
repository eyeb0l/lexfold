/-
One old period and the first period after the switch. All five inputs are
natural numbers of pence. Both old geographical tests apply to the same
worldwide amount. Neither is assumed to give the smaller result.
-/
import Init

namespace Lexfold.Switch

structure Costs where
  oldWorld : Nat
  oldEurope : Nat
  oldUK : Nat
  newWorld : Nat
  newUK : Nat

-- Keep fifths of a penny through Step 4. Only signed subtraction is used.
def ceiling (world : Nat) : Int := 4 * (world : Int)
def cap (world eligible : Nat) : Int := min (5 * (eligible : Int)) (ceiling world)

def oldE (x : Costs) := cap x.oldWorld x.oldEurope
def current (x : Costs) := cap x.newWorld x.newUK
def step4Only (x : Costs) := current x - oldE x

-- q is the part of the old total surviving Step 2. With Step 1 alone,
-- the whole Step 3 result survives Step 4.
def step1Only (x : Costs) (q : Nat) :=
  cap (x.oldWorld + x.newWorld) (q + x.newUK)

def both (x : Costs) (q : Nat) := step1Only x q - oldE x
def difference (x : Costs) (q : Nat) := both x q - current x
def before (x : Costs) := both x x.oldUK
def after (x : Costs) := both x x.oldEurope

-- Start of the opt-in period, in Gregorian ordinals. Assume the other
-- conditions of paragraph 24A. No filing date enters this comparison.
def selected (x : Costs) (start : Nat) :=
  if start < 739581 then before x else after x

-- Hypothetical 34% multiplication, expressed in 250ths of a penny.
def projected (base : Int) : Option Int :=
  if base < 0 then none else some (17 * base)

-- Distances from each period's own 80% ceiling, before capping.
def oldGap (x : Costs) := 5 * (x.oldEurope : Int) - ceiling x.oldWorld
def newGap (x : Costs) := 5 * (x.newUK : Int) - ceiling x.newWorld

-- Gains are possible in either order, limited by the smaller distance.
theorem crossing (x : Costs) :
    difference x x.oldEurope =
      if 0 < oldGap x ∧ newGap x < 0 then min (oldGap x) (-newGap x)
      else if oldGap x < 0 ∧ 0 < newGap x then min (-oldGap x) (newGap x)
      else 0 := by
  unfold difference both step1Only current oldE cap oldGap newGap ceiling
  split
  · omega
  · split <;> omega

theorem strict_gain (x : Costs) :
    current x ≤ after x ∧
      (current x < after x ↔
        (0 < oldGap x ∧ newGap x < 0) ∨ (oldGap x < 0 ∧ 0 < newGap x)) := by
  have h := crossing x
  unfold difference at h
  unfold after
  split at h
  · omega
  · split at h <;> omega

-- The revised base can exceed either current limit separately, but
-- cannot exceed the larger. The last bound uses the current cost subset.
theorem current_bounds (x : Costs) (within : x.newUK ≤ x.newWorld) :
    current x ≤ after x ∧
    after x ≤ max (5 * (x.newUK : Int)) (ceiling x.newWorld) ∧
    max (5 * (x.newUK : Int)) (ceiling x.newWorld) ≤ 5 * (x.newWorld : Int) := by
  unfold current after both step1Only oldE cap ceiling
  omega

-- Relative to capping the old European and current UK amounts separately,
-- the two constraints are the sum surviving Step 2 and the combined ceiling.
theorem two_limits (x : Costs) (q : Nat) :
    difference x q =
      min (5 * (q : Int) - oldE x + (5 * (x.newUK : Int) - current x))
          (ceiling x.oldWorld - oldE x + (ceiling x.newWorld - current x)) := by
  unfold difference both step1Only cap ceiling
  omega

-- This is a test for a negative difference, distinct from a negative base.
theorem reversal (x : Costs) (q : Nat) :
    (both x q < current x ↔ 5 * (q : Int) + (5 * (x.newUK : Int) - current x) < oldE x) ∧
    (both x q < 0 ↔ 5 * ((q : Int) + x.newUK) < oldE x) := by
  unfold both step1Only current oldE cap ceiling
  omega

-- Replacing the old measure by a larger one may do nothing. At most
-- the unused part of the combined ceiling can pass through.
theorem substitution (x : Costs) (q r : Nat) (ordered : q ≤ r) :
    both x r - both x q =
      min (5 * ((r : Int) - q))
          (max 0 (ceiling (x.oldWorld + x.newWorld) - 5 * ((q : Int) + x.newUK))) := by
  unfold both step1Only cap
  omega

theorem boundary (x : Costs) (early late : Nat) (h : early < 739581) (k : 739581 ≤ late) :
    selected x early = before x ∧ selected x late = after x ∧
    (selected x early = selected x late ↔
      x.oldUK = x.oldEurope ∨
      ceiling (x.oldWorld + x.newWorld) ≤ 5 * ((min x.oldUK x.oldEurope : Nat) + (x.newUK : Int))) := by
  simp [selected, h, Nat.not_lt.mpr k, before, after, both, step1Only, cap]
  omega

-- A single exact Step 4 value distinguishes every pair of the four
-- calculations precisely when these three possible collisions are absent.
def separates (x : Costs) (q : Nat) : Prop :=
  current x ≠ step1Only x q ∧ current x ≠ step4Only x ∧ current x ≠ both x q ∧
  step1Only x q ≠ step4Only x ∧ step1Only x q ≠ both x q ∧ step4Only x ≠ both x q

theorem identification (x : Costs) (q : Nat) :
    separates x q ↔ 0 < oldE x ∧ current x < step1Only x q ∧ current x ≠ both x q := by
  have bigger : current x ≤ step1Only x q := by unfold current step1Only cap ceiling; omega
  have positive : 0 ≤ oldE x := by unfold oldE cap ceiling; omega
  unfold separates step4Only both
  omega

theorem rate (a b : Int) (ha : 0 ≤ a) (hb : 0 ≤ b) :
    projected a = some (17 * a) ∧ projected b = some (17 * b) ∧
    (projected a = projected b ↔ a = b) ∧ (17 * a < 17 * b ↔ a < b) := by
  simp [projected, Int.not_lt.mpr ha, Int.not_lt.mpr hb]
  omega

-- The original comparison can reverse even with a positive remaining base.
-- n = 500000 pence is the first hypothetical history in cases.json.
theorem reversal_family (n : Nat) (h : 0 < n) :
    let x : Costs := ⟨100*n, 95*n, 70*n, 60*n, 36*n⟩
    0 < before x ∧ before x < current x ∧ current x < after x ∧
      before x = 130 * (n : Int) ∧ current x = 180 * (n : Int) ∧ after x = 240 * (n : Int) := by
  simp only [before, after, both, step1Only, current, oldE, cap, ceiling]
  omega

-- The old UK amount is absent from HMRC's CREC061100 example.
def companyB (uk : Nat) : Costs := ⟨100000000, 90000000, uk, 100000000, 60000000⟩

theorem company_b (uk : Nat) (available : uk ≤ 100000000) :
    let x := companyB uk
    current x = 300000000 ∧ oldE x = 400000000 ∧
    step1Only x x.oldEurope = 750000000 ∧ step4Only x = -100000000 ∧
    after x = 350000000 ∧ projected (after x) = some 5950000000 ∧
    before x = 5 * (uk : Int) - 100000000 := by
  have result : after (companyB uk) = 350000000 := by
    simp only [companyB, after, both, step1Only, oldE, cap, ceiling]
    omega
  refine ⟨?_, ?_, ?_, ?_, result, ?_, ?_⟩
  · simp only [companyB, current, cap, ceiling]
    omega
  · simp only [companyB, oldE, cap, ceiling]
    omega
  · simp only [companyB, step1Only, cap, ceiling]
    omega
  · simp only [companyB, step4Only, current, oldE, cap, ceiling]
    omega
  · rw [result]
    decide
  · simp only [companyB, before, both, step1Only, oldE, cap, ceiling]
    omega

end Lexfold.Switch

/-
One old claim, then one or more periods of uninterrupted new entitlement.
Costs are in whole pence. Step 3 and every signed difference use fifths
of a penny, as in the two-period model. The last period has a claim.
-/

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
