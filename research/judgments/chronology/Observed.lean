import Decisions

namespace Lexfold.Timeline

def excludingUpdates := observed.filter (fun p => !p.updateOnly)

set_option maxRecDepth 10000
set_option maxHeartbeats 5000000

/-- These are checks on the entered days, not a certificate of legal effect. -/
theorem counts :
    observed.length = 92 ∧ calls observed = 97 ∧ sources observed = 51 ∧
    observed.countP strict = 62 ∧ observed.countP inclusive = 63 ∧
    observed.countP after = 29 ∧ calls (observed.filter after) = 32 ∧
    sources (observed.filter after) = 22 ∧ observed.countP unheard = 6 := by
  decide +kernel

theorem both_ends :
    (∀ c, 62 ≤ observed.countP (present c) ∧ observed.countP (present c) ≤ 63) ∧
    observed.countP (present late) = 62 ∧ observed.countP (present early) = 63 := by
  have h := sharp observed
  rw [counts.2.2.2.1, counts.2.2.2.2.1] at h
  exact h

theorem all_paths (a b : Decision) (path : Follows observed a b) :
    b.handed < a.handed :=
  decreases observed (by decide +kernel) a b path

theorem lead_time (k : Nat) :
    (observed.all (enough k) = true ↔ k ≤ 7) ∧
    (excludingUpdates.all (enough k) = true ↔ k ≤ 9) :=
  ⟨advance observed 7 (by decide +kernel) k, advance excludingUpdates 9 (by decide +kernel) k⟩

end Lexfold.Timeline
