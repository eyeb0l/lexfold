import Rules

namespace Lexfold

namespace Tax

theorem restatement (a d : Nat) : source a d = draft a d := by
  simp only [source, draft, decide_eq_decide]
  omega

theorem deductionTest (a d : Nat) :
    source a d = true ↔ d + 100000 ≤ a ∧ 5 * d ≤ 4 * a := by
  simp [source]
  omega

theorem equalityGap (a d : Nat) :
    source a d ≠ excludeEquality a d ↔ 500000 ≤ a ∧ 5 * d = 4 * a := by
  simp only [Ne, source, excludeEquality, decide_eq_decide]
  omega

theorem equalityGrid (a : Nat) :
    (∃ d, source a d ≠ excludeEquality a d) ↔ 500000 ≤ a ∧ a % 5 = 0 := by
  constructor
  · rintro ⟨d, h⟩
    rw [equalityGap] at h
    omega
  · intro h
    exact ⟨(a / 5) * 4, (equalityGap _ _).mpr (by omega)⟩

theorem grossGap (a d : Nat) :
    source a d ≠ grossTest a d ↔
      100000 ≤ a ∧ a < d + 100000 ∧ 5 * d ≤ 4 * a := by
  simp only [Ne, source, grossTest, decide_eq_decide]
  omega

theorem grossBand (a : Nat) :
    (∃ d, source a d ≠ grossTest a d) ↔ 100000 ≤ a ∧ a ≤ 499995 := by
  constructor
  · rintro ⟨d, h⟩
    rw [grossGap] at h
    omega
  · intro h
    exact ⟨a - 99999, (grossGap _ _).mpr (by omega)⟩

theorem separateTests (a : Nat) :
    (∃ d, source a d ≠ excludeEquality a d) → ∀ d, source a d = grossTest a d := by
  rw [equalityGrid]
  intro h d
  apply Decidable.byContradiction
  intro mismatch
  have := (grossBand a).mp ⟨d, mismatch⟩
  omega

theorem stageComparison (a d : Nat) :
    stage13 (a - d) a = source a d := by
  simp only [stage13, source]
  split
  · simp
    omega
  · split <;> simp <;> omega

theorem labelGap (b a : Nat) :
    stage13 b a ≠ worksheetLabel b a ↔ 100000 ≤ b ∧ 5 * b ≤ a := by
  simp only [stage13, worksheetLabel]
  split
  · simp
    omega
  · split <;> split <;> simp <;> omega

theorem removeCharge (a d x : Nat) :
    stage13 (a + x - d - x) (a + x - x) = source a d := by
  have balance : a + x - d - x = a - d := by omega
  rw [balance, Nat.add_sub_cancel, stageComparison]

end Tax

namespace Repair

theorem inclusive (limit elapsed : Nat) :
    pause limit elapsed = limit + elapsed + 1 := by
  induction elapsed generalizing limit with
  | zero => rfl
  | succ n ih =>
    rw [pause, ih]
    omega

theorem restatement (l q t : Nat) (h : q ≤ t) : source l q t = draft l q t := by
  simp only [source, draft, inclusive]
  split <;> omega

theorem remainingTime (l q t : Nat) (hq : q ≤ l) (ht : q ≤ t) :
    source l q t = t + max 7 (l + 1 - q) := by
  simp only [source, inclusive]
  split <;> omega

theorem sevenDayLoss (l q t : Nat) (hq : q ≤ l) (ht : q ≤ t) :
    source l q t - (t + 7) = l - q - 6 := by
  rw [remainingTime l q t hq ht]
  omega

theorem largestLoss (l q t : Nat) (hl : l ≤ 30) (lo : 1 ≤ q) (hq : q ≤ l) (ht : q ≤ t) :
    source l q t - (t + 7) ≤ 23 ∧
    (source l q t - (t + 7) = 23 ↔ l = 30 ∧ q = 1) := by
  rw [sevenDayLoss l q t hq ht]
  omega

theorem candidatesTie (l q t : Nat) (ht : q ≤ t) :
    pause l (t - q) = t + 7 ↔ q + 6 = l := by
  rw [inclusive]
  omega

theorem oneDayLoss (l q t : Nat) (hq : q ≤ l) (ht : q ≤ t) :
    source l q t - max (t + 7) (l + (t - q)) = if q + 6 < l then 1 else 0 := by
  rw [remainingTime l q t hq ht]
  split <;> omega

theorem pendingOnly (l q : Nat) (t : Option Nat) :
    check l q t = .pending ↔ 1 ≤ q ∧ q ≤ l ∧ l ≤ 30 ∧ t = none := by
  cases t with
  | none => simp [check]
  | some r =>
    simp only [check]
    split
    · split <;> simp
    · simp

theorem completeOnly (l q : Nat) (t : Option Nat) (day : Nat) :
    check l q t = .deadline day ↔
      1 ≤ q ∧ q ≤ l ∧ l ≤ 30 ∧
      ∃ r, t = some r ∧ q ≤ r ∧ source l q r = day := by
  cases t with
  | none =>
    simp only [check]
    split <;> simp
  | some r =>
    by_cases h : q ≤ r
    · simp [check, h, restatement l q r h]
      split <;> simp_all
      omega
    · simp [check, h]

end Repair
end Lexfold
