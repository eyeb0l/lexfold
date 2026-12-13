/-
A projection of the continuing-game example. Fix a hypothetical Costs
history and all alternatives giving the same selected totals. The earlier
deduction flag is fixed to yes. The model makes no claim about a service.
-/
import Switch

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
