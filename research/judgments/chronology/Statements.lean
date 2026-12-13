import Observed

namespace Lexfold.Timeline

example : ∀ p, (∀ c, present c p = true) ↔ p.cited.handed < p.citing.last := certain
example : ∀ p, (∃ c, present c p = true) ↔ p.cited.handed ≤ p.citing.last := possible
example : ∀ xs : List Pair,
    (∀ c, xs.countP strict ≤ xs.countP (present c) ∧
      xs.countP (present c) ≤ xs.countP inclusive) ∧
    xs.countP (present late) = xs.countP strict ∧
    xs.countP (present early) = xs.countP inclusive := sharp
example : ∀ xs : List Pair, xs.all ordered = true →
    ∀ a b, Follows xs a b → b.handed < a.handed := decreases
example : ∀ xs : List Pair, xs.all ordered = true →
    ∀ a b, Follows xs a b → ∀ d, a.handed ≤ d → b.handed ≤ d ∧ a ≠ b := closed
example : ∀ xs n, boundary xs n = true → ∀ k, xs.all (enough k) = true ↔ k ≤ n := advance
example : observed.length = 92 ∧ calls observed = 97 ∧ sources observed = 51 ∧
    observed.countP strict = 62 ∧ observed.countP inclusive = 63 ∧
    observed.countP after = 29 ∧ calls (observed.filter after) = 32 ∧
    sources (observed.filter after) = 22 ∧ observed.countP unheard = 6 := counts
example : (∀ c, 62 ≤ observed.countP (present c) ∧ observed.countP (present c) ≤ 63) ∧
    observed.countP (present late) = 62 ∧ observed.countP (present early) = 63 := both_ends
example : ∀ a b, Follows observed a b → b.handed < a.handed := all_paths
example : ∀ k, (observed.all (enough k) = true ↔ k ≤ 7) ∧
    (excludingUpdates.all (enough k) = true ↔ k ≤ 9) := lead_time

end Lexfold.Timeline
