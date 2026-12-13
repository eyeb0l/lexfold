/-
Publication contract. Each theorem must still inhabit the type printed
below. The declarations are separate from the code that proves them.
The checker also pins the text of this file and checks the axiom reports.
-/
import Claims
open Lexfold

section
open Tax
example : ∀ a d, source a d = draft a d := restatement
example : ∀ a d, source a d = true ↔ d + 100000 ≤ a ∧ 5 * d ≤ 4 * a := deductionTest
example : ∀ a d, source a d ≠ excludeEquality a d ↔
  500000 ≤ a ∧ 5 * d = 4 * a := equalityGap
example : ∀ a, (∃ d, source a d ≠ excludeEquality a d) ↔
  500000 ≤ a ∧ a % 5 = 0 := equalityGrid
example : ∀ a d, source a d ≠ grossTest a d ↔
  100000 ≤ a ∧ a < d + 100000 ∧ 5 * d ≤ 4 * a := grossGap
example : ∀ a, (∃ d, source a d ≠ grossTest a d) ↔
  100000 ≤ a ∧ a ≤ 499995 := grossBand
example : ∀ a, (∃ d, source a d ≠ excludeEquality a d) →
  ∀ d, source a d = grossTest a d := separateTests
example : ∀ a d, stage13 (a - d) a = source a d := stageComparison
example : ∀ b a, stage13 b a ≠ worksheetLabel b a ↔
  100000 ≤ b ∧ 5 * b ≤ a := labelGap
example : ∀ a d x, stage13 (a + x - d - x) (a + x - x) = source a d := removeCharge
end

section
open Repair
example : ∀ l n, pause l n = l + n + 1 := inclusive
example : ∀ l q t, q ≤ t → source l q t = draft l q t := restatement
example : ∀ l q t, q ≤ l → q ≤ t →
  source l q t = t + max 7 (l + 1 - q) := remainingTime
example : ∀ l q t, q ≤ l → q ≤ t →
  source l q t - (t + 7) = l - q - 6 := sevenDayLoss
example : ∀ l q t, l ≤ 30 → 1 ≤ q → q ≤ l → q ≤ t →
  source l q t - (t + 7) ≤ 23 ∧
  (source l q t - (t + 7) = 23 ↔ l = 30 ∧ q = 1) := largestLoss
example : ∀ l q t, q ≤ t → (pause l (t - q) = t + 7 ↔ q + 6 = l) := candidatesTie
example : ∀ l q t, q ≤ l → q ≤ t →
  source l q t - max (t + 7) (l + (t - q)) =
    if q + 6 < l then 1 else 0 := oneDayLoss
example : ∀ l q t, check l q t = .pending ↔
  1 ≤ q ∧ q ≤ l ∧ l ≤ 30 ∧ t = none := pendingOnly
example : ∀ l q t day, check l q t = .deadline day ↔
  1 ≤ q ∧ q ≤ l ∧ l ≤ 30 ∧
  ∃ r, t = some r ∧ q ≤ r ∧ source l q r = day := completeOnly
end

#print axioms Lexfold.Tax.restatement
#print axioms Lexfold.Tax.deductionTest
#print axioms Lexfold.Tax.equalityGap
#print axioms Lexfold.Tax.equalityGrid
#print axioms Lexfold.Tax.grossGap
#print axioms Lexfold.Tax.grossBand
#print axioms Lexfold.Tax.separateTests
#print axioms Lexfold.Tax.stageComparison
#print axioms Lexfold.Tax.labelGap
#print axioms Lexfold.Tax.removeCharge
#print axioms Lexfold.Repair.inclusive
#print axioms Lexfold.Repair.restatement
#print axioms Lexfold.Repair.remainingTime
#print axioms Lexfold.Repair.sevenDayLoss
#print axioms Lexfold.Repair.largestLoss
#print axioms Lexfold.Repair.candidatesTie
#print axioms Lexfold.Repair.oneDayLoss
#print axioms Lexfold.Repair.pendingOnly
#print axioms Lexfold.Repair.completeOnly
