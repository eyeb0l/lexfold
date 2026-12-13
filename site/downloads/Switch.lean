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
