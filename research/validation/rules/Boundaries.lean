/-
A controlled test of three independent reading choices. The arguments are the
already classified assessment and deductions in whole pence. An answer concerns
thresholds only. No statement is made about the inputs to a Treasury forecast.
-/
import Rules

namespace Lexfold.Review

/-- First switch: require strictly more than £1,000.
    Second: require strictly less than 80% deducted.
    Third: apply the cash test to the assessment instead of the excess.
    Every variant requires a positive excess. -/
def reading (strictCash strictPercent gross : Bool) (a d : Nat) : Bool :=
  let cash := if gross then a else a - d
  decide (d < a) &&
  (if strictCash then decide (100000 < cash) else decide (100000 ≤ cash)) &&
  (if strictPercent then decide (5 * d < 4 * a) else decide (5 * d ≤ 4 * a))

private theorem boolExt (a b : Bool) : a = b ↔ (a = true ↔ b = true) := by
  cases a <;> cases b <;> decide

/-- Link the baseline directly to the model being reviewed. -/
theorem matchesOriginal (a d : Nat) :
    reading false false false a d = Tax.source a d := by
  rw [boolExt]
  simp [reading, Tax.source]
  omega

/-- With the model’s inputs fixed, changing both inequalities can only
    exclude a previously qualifying case at one of the two equalities. -/
theorem difference (a d : Nat) :
    (Tax.source a d ≠ reading true true false a d) ↔
      (a = d + 100000 ∧ 5 * d ≤ 4 * a) ∨
      (a ≥ d + 100000 ∧ 5 * d = 4 * a) := by
  rw [Ne, boolExt]
  simp [reading, Tax.source]
  omega

/-- Only the £5,000/£4,000 pair can fail both single-switch checks together. -/
theorem bothEqualities (a d : Nat) :
    (Tax.source a d = true ∧ reading true false false a d = false ∧
      reading false true false a d = false) ↔
    a = 500000 ∧ d = 400000 := by
  simp [reading, Tax.source]
  omega

/-- A deliberately small diagnostic panel. -/
def panel (c p g : Bool) : Bool × Bool × Bool :=
  (reading c p g 100000 0, reading c p g 1000000 800000, reading c p g 200000 150000)

theorem answers (c p g : Bool) : panel c p g = (!c, !p, g) := by
  cases c <;> cases p <;> cases g <;> decide

theorem distinct (c p g c' p' g' : Bool) :
    panel c p g = panel c' p' g' ↔ c = c' ∧ p = p' ∧ g = g' := by
  simp [answers]

/-- Any two yes/no questions assign at most four answer pairs.
    Even the first five readings must include a collision. -/
private theorem collision :
    ∀ a b c d e f g h i j : Bool,
      (a, b) = (c, d) ∨ (a, b) = (e, f) ∨ (a, b) = (g, h) ∨ (a, b) = (i, j) ∨
      (c, d) = (e, f) ∨ (c, d) = (g, h) ∨ (c, d) = (i, j) ∨
      (e, f) = (g, h) ∨ (e, f) = (i, j) ∨ (g, h) = (i, j) := by
  decide

/-- No two-bit output, even with an adaptive second question, can identify
    all eight choices. This bound is specific to yes/no observations. -/
theorem cannotUseTwo (answersFor : Bool → Bool → Bool → Bool × Bool) :
    ¬ (∀ c p g c' p' g', answersFor c p g = answersFor c' p' g' →
        c = c' ∧ p = p' ∧ g = g') := by
  intro unique
  let x := answersFor false false false
  let y := answersFor true false false
  let z := answersFor false true false
  let w := answersFor false false true
  let v := answersFor true true false
  rcases collision x.1 x.2 y.1 y.2 z.1 z.2 w.1 w.2 v.1 v.2 with
    h | h | h | h | h | h | h | h | h | h <;>
    have contra := unique _ _ _ _ _ _ h <;> simp at contra

end Lexfold.Review
