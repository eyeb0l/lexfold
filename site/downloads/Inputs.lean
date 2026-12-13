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
A projection of the continuing-game example. Fix a hypothetical Costs
history and all alternatives giving the same selected totals. The earlier
deduction flag is fixed to yes. The model makes no claim about a service.
-/

namespace Lexfold.Inputs

open Lexfold.Switch

structure View where
  europe : Bool
  currentUK : Bool
  nested : Bool

def valid (p : View) (x : Costs) : Prop :=
  x.oldEurope ≤ x.oldWorld ∧ x.oldUK ≤ x.oldWorld ∧ x.newUK ≤ x.newWorld ∧
    (p.nested = true → x.oldUK ≤ x.oldEurope)

def totalUK (x : Costs) := x.oldUK + x.newUK
def mixed (x : Costs) := x.oldEurope + x.newUK

-- In order, CP3, QE5, QE4, QE8. All costs are pence and E is in fifths.
def common (x y : Costs) : Prop :=
  y.newWorld = x.newWorld ∧ y.oldWorld + y.newWorld = x.oldWorld + x.newWorld ∧
    totalUK y = totalUK x ∧ oldE y = oldE x

def fits (p : View) (x y : Costs) : Prop :=
  valid p y ∧ common x y ∧
    (p.europe = true → y.oldEurope = x.oldEurope) ∧
    (p.currentUK = true → y.newUK = x.newUK)

-- Pooled Step 3 on a proposed Step 2 total, followed by the known E.
def result (x : Costs) (s : Nat) : Int :=
  cap (x.oldWorld + x.newWorld) s - oldE x

theorem calculation (x y : Costs) (h : common x y) :
    before y = result x (totalUK x) ∧ after y = result x (mixed y) := by
  unfold common totalUK at h
  unfold before after both step1Only result totalUK mixed
  rw [h.2.1, h.2.2.1, h.2.2.2]
  exact ⟨rfl, rfl⟩

theorem sufficient (x y : Costs) (h : common x y) :
    before y = before x ∧
    (after y = after x ↔ mixed y = mixed x ∨
      ceiling (x.oldWorld + x.newWorld) ≤ 5 * (min (mixed y) (mixed x) : Int)) := by
  have a := calculation x y h
  have b := calculation x x ⟨rfl, rfl, rfl, rfl⟩
  unfold result cap at a b
  omega

-- Bounds on the unknown European amount. Rounding up converts a lower
-- bound on a whole-penny input, without changing the monetary cap.
def recovered (x : Costs) := ((oldE x).toNat + 4) / 5
def rMin (p : View) (x : Costs) := if p.europe then x.oldEurope else recovered x
def rMax (p : View) (x : Costs) :=
  if p.europe then x.oldEurope
  else if oldE x = ceiling x.oldWorld then x.oldWorld else recovered x

def vMin (p : View) (x : Costs) := if p.currentUK then x.newUK else totalUK x - x.oldWorld
def vMax (p : View) (x : Costs) := if p.currentUK then x.newUK else min (totalUK x) x.newWorld

theorem european (p : View) (x : Costs) (h : x.oldEurope ≤ x.oldWorld) (r : Nat) :
    (r ≤ x.oldWorld ∧ cap x.oldWorld r = oldE x ∧ (p.europe = true → r = x.oldEurope)) ↔
      rMin p x ≤ r ∧ r ≤ rMax p x := by
  cases hr : p.europe
  · by_cases hit : oldE x = ceiling x.oldWorld <;>
      simp [rMin, rMax, hr, hit, recovered] <;> unfold oldE cap ceiling at * <;> omega
  · simp [rMin, rMax, hr, oldE, cap, ceiling]
    omega

theorem allocation (p : View) (x : Costs) (h : valid p x) (u v : Nat) (fixed : u+v = totalUK x) :
    (u ≤ x.oldWorld ∧ v ≤ x.newWorld ∧ (p.currentUK = true → v = x.newUK)) ↔
      vMin p x ≤ v ∧ v ≤ vMax p x := by
  unfold valid at h
  unfold totalUK at fixed
  cases hv : p.currentUK <;> simp [hv, vMin, vMax, totalUK] <;> omega

-- The optional requirement old UK ≤ old European imposes one lower
-- bound on the sum. It does not require either measure to be known.
def floorSum (p : View) (x : Costs) := if p.nested then totalUK x else 0
def low (p : View) (x : Costs) := max (rMin p x + vMin p x) (floorSum p x)
def high (p : View) (x : Costs) := rMax p x + vMax p x

theorem choices (p : View) (x y : Costs) (h : valid p x) :
    fits p x y ↔
      y.oldWorld = x.oldWorld ∧ y.newWorld = x.newWorld ∧ totalUK y = totalUK x ∧
      rMin p x ≤ y.oldEurope ∧ y.oldEurope ≤ rMax p x ∧
      vMin p x ≤ y.newUK ∧ y.newUK ≤ vMax p x ∧ floorSum p x ≤ mixed y := by
  have fix : fits p x y → y.oldWorld = x.oldWorld ∧ y.newWorld = x.newWorld ∧ totalUK y = totalUK x := by
    intro t
    rcases t.2.1 with ⟨n, w, u, _⟩
    exact ⟨by omega, n, u⟩
  by_cases equal : y.oldWorld = x.oldWorld ∧ y.newWorld = x.newWorld ∧ totalUK y = totalUK x
  · rcases equal with ⟨w,n,t⟩
    rw [← @and_assoc (vMin p x ≤ _) (_ ≤ vMax p x) _, ← allocation p x h _ _ t]
    rw [← @and_assoc (rMin p x ≤ _) (_ ≤ rMax p x) _, ← european p x h.1]
    unfold fits valid common oldE mixed
    unfold totalUK at t
    have extra : x.oldUK + x.newUK ≤ y.oldEurope + y.newUK ↔ y.oldUK ≤ y.oldEurope := by omega
    cases hn : p.nested <;>
      simp [w, n, hn, floorSum, totalUK, t, extra, and_assoc, and_left_comm, and_comm]
  · have notFit : ¬ fits p x y := fun a => equal (fix a)
    simp only [notFit, false_iff]
    exact fun a => equal ⟨a.1, a.2.1, a.2.2.1⟩

-- Every integer sum in the interval is attainable. Choose just enough
-- earlier European expenditure for the balance to fit in the later period.
theorem sums (p : View) (x : Costs) (h : valid p x) (s : Nat) :
    (∃ y, fits p x y ∧ mixed y = s) ↔ low p x ≤ s ∧ s ≤ high p x := by
  unfold low high
  constructor
  · rintro ⟨y, hy, rfl⟩
    have bounds := (choices p x y h).mp hy
    unfold mixed at *
    omega
  · intro limits
    have self : fits p x x := ⟨h, ⟨rfl,rfl,rfl,rfl⟩, fun _ => rfl, fun _ => rfl⟩
    have bounds := (choices p x x h).mp self
    have available : vMax p x ≤ totalUK x := by
      unfold vMax totalUK
      split <;> omega
    let r := max (rMin p x) (s - vMax p x)
    let v := s - r
    let y : Costs := ⟨x.oldWorld, r, totalUK x - v, x.newWorld, v⟩
    refine ⟨y, (choices p x y h).mpr ?_, ?_⟩
    · change x.oldWorld = x.oldWorld ∧ x.newWorld = x.newWorld ∧
        totalUK x - v + v = totalUK x ∧ rMin p x ≤ r ∧ r ≤ rMax p x ∧
        vMin p x ≤ v ∧ v ≤ vMax p x ∧ floorSum p x ≤ r + v
      omega
    · change r + v = s
      omega

def lower (p : View) (x : Costs) := result x (low p x)
def upper (p : View) (x : Costs) := result x (high p x)

private theorem ordered (p : View) (x : Costs) (h : valid p x) : low p x ≤ high p x := by
  have self : fits p x x := ⟨h, ⟨rfl,rfl,rfl,rfl⟩, fun _ => rfl, fun _ => rfl⟩
  have limits := (sums p x h (mixed x)).mp ⟨x,self,rfl⟩
  omega

theorem sharp (p : View) (x : Costs) (h : valid p x) :
    (∀ y, fits p x y → lower p x ≤ after y ∧ after y ≤ upper p x) ∧
    (∃ y, fits p x y ∧ after y = lower p x) ∧
    (∃ y, fits p x y ∧ after y = upper p x) := by
  have endpoint (s : Nat) (a : low p x ≤ s) (b : s ≤ high p x) :
      ∃ y, fits p x y ∧ after y = result x s := by
    obtain ⟨y, hy, rfl⟩ := (sums p x h s).mpr ⟨a,b⟩
    exact ⟨y, hy, (calculation x y hy.2.1).2⟩
  have order := ordered p x h
  refine ⟨?_, endpoint _ (Nat.le_refl _) order, endpoint _ order (Nat.le_refl _)⟩
  intro y hy
  have bounds := (sums p x h (mixed y)).mp ⟨y,hy,rfl⟩
  rw [(calculation x y hy.2.1).2]
  unfold lower upper result cap
  omega

-- Width in fifths of a penny. Equality at either endpoint is included.
theorem width (p : View) (x : Costs) (h : valid p x) :
    upper p x - lower p x =
      min (5 * ((high p x : Int) - low p x))
          (max 0 (ceiling (x.oldWorld + x.newWorld) - 5 * (low p x : Int))) := by
  have order := ordered p x h
  unfold lower upper result cap
  omega

theorem identified (p : View) (x : Costs) (h : valid p x) :
    (∀ y, fits p x y → after y = after x) ↔
      low p x = high p x ∨ ceiling (x.oldWorld + x.newWorld) ≤ 5 * (low p x : Int) := by
  have order := ordered p x h
  obtain ⟨bounds, ⟨a, ha, la⟩, ⟨b, hb, ub⟩⟩ := sharp p x h
  have self := bounds x ⟨h, ⟨rfl,rfl,rfl,rfl⟩, fun _ => rfl, fun _ => rfl⟩
  constructor
  · intro fixed
    have e := fixed a ha
    have f := fixed b hb
    unfold lower result cap at la
    unfold upper result cap at ub
    omega
  · intro same y hy
    have other := bounds y hy
    unfold lower upper result cap at self other
    omega

-- A candidate inside the bounds must also be on the right money scale.
-- Only the combined ceiling can put Step 3 between two whole pennies.
theorem possible (p : View) (x : Costs) (h : valid p x) (z : Int) :
    (∃ y, fits p x y ∧ after y = z) ↔
    lower p x ≤ z ∧ z ≤ upper p x ∧
      (z + oldE x = ceiling (x.oldWorld + x.newWorld) ∨ (z + oldE x) % 5 = 0) := by
  constructor
  · rintro ⟨y,hy,rfl⟩
    have bounds := (sharp p x h).1 y hy
    refine ⟨bounds.1, bounds.2, ?_⟩
    rw [(calculation x y hy.2.1).2]
    unfold result cap
    omega
  · intro candidate
    let s := if z + oldE x = ceiling (x.oldWorld + x.newWorld) then high p x
             else (z + oldE x).toNat / 5
    have order := ordered p x h
    unfold lower upper result cap at candidate
    have existsSum : low p x ≤ s ∧ s ≤ high p x := by unfold s; split <;> omega
    obtain ⟨y,hy,same⟩ := (sums p x h s).mpr existsSum
    refine ⟨y,hy,?_⟩
    rw [(calculation x y hy.2.1).2, same]
    unfold result cap s
    split <;> omega

theorem old_answer (p : View) (x : Costs) (h : valid p x) :
    (∃ y, fits p x y ∧ after y = before x) ↔ lower p x ≤ before x ∧ before x ≤ upper p x := by
  rw [possible p x h]
  have scale : before x + oldE x = ceiling (x.oldWorld + x.newWorld) ∨
      (before x + oldE x) % 5 = 0 := by
    unfold before both step1Only cap
    omega
  simp [scale]

-- With current UK supplied, only the earlier cap can hide R.
def withUK (nested : Bool) : View := ⟨false, true, nested⟩
def withEurope (nested : Bool) : View := ⟨true, false, nested⟩

theorem uncapped (x : Costs) (nested : Bool) (h : valid (withUK nested) x)
    (below : oldE x < ceiling x.oldWorld) (y : Costs) (hy : fits (withUK nested) x y) :
    y.oldEurope = x.oldEurope ∧ after y = after x := by
  have bounds := (choices _ x y h).mp hy
  have ne : oldE x ≠ ceiling x.oldWorld := by omega
  have same : y.oldEurope = x.oldEurope := by
    simp [rMin, rMax, withUK, ne, recovered] at bounds
    unfold oldE cap ceiling at *
    omega
  refine ⟨same, (sufficient x y hy.2.1).2.mpr (.inl ?_)⟩
  unfold mixed
  rw [same, hy.2.2.2 rfl]

-- A useful simplification when the old total is a multiple of five pence.
theorem at_cap (x : Costs) (h : valid (withUK false) x) (hit : oldE x = ceiling x.oldWorld)
    (whole : x.oldWorld % 5 = 0) :
    lower (withUK false) x = current x ∧
    upper (withUK false) x - lower (withUK false) x =
      min (x.oldWorld : Int) (max 0 (ceiling x.newWorld - 5 * (x.newUK : Int))) := by
  constructor
  · simp [lower, low, result, withUK, vMin, rMin, recovered, floorSum, hit, current, cap]
    unfold ceiling
    omega
  · rw [width _ _ h]
    simp [low, high, withUK, vMin, vMax, rMin, rMax, recovered, floorSum, hit]
    unfold ceiling
    omega

theorem split_uk (x : Costs) (nested : Bool) (h : valid (withEurope nested) x) :
    low (withEurope nested) x = x.oldEurope +
      (totalUK x - (if nested then x.oldEurope else x.oldWorld)) ∧
    high (withEurope nested) x = x.oldEurope + min (totalUK x) x.newWorld := by
  have available := h.1
  cases nested <;>
    simp [low, high, withEurope, vMin, vMax, rMin, rMax, floorSum] <;> omega

-- Three histories give both pairs. The two hidden facts vary separately.
def atLimit : Costs := ⟨100000000,80000000,60000000,100000000,60000000⟩
def changedSupply : Costs := ⟨100000000,90000000,60000000,100000000,60000000⟩
def changedUse : Costs := ⟨100000000,90000000,70000000,100000000,50000000⟩

theorem paired :
    valid (withUK true) changedSupply ∧
    fits (withUK true) changedSupply atLimit ∧ fits (withEurope true) changedSupply changedUse ∧
    after atLimit = 300000000 ∧ after changedSupply = 350000000 ∧ after changedUse = 300000000 ∧
    before changedSupply = 200000000 := by
  simp only [valid, fits, common, totalUK, withUK, withEurope, atLimit, changedSupply, changedUse,
    before, after, both, step1Only, oldE, cap, ceiling, Bool.false_eq_true, false_implies, true_implies, true_and, and_true]
  omega

end Lexfold.Inputs
