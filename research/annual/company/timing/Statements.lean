import Timing

namespace Lexfold.Timing

example : ∀ claim start,
    (regime claim start = .former ↔ claim < 739330) ∧
    (regime claim start = .transition ↔ 739330 ≤ claim ∧ start ≤ 739189) ∧
    (regime claim start = .ordinary ↔ 739330 ≤ claim ∧ 739189 < start) := regimes
example : ∀ c l f, (timeTest .transition c l f = true ∧ timeTest .ordinary c l f = false) ↔
    l = true ∧ f = false := time_difference
example : ∀ x, (revokedByFiling x || loss6 .ordinary x) = x.event.erases := withdrawal_partition
example : ∀ r x, r ≠ .former → (survives r x = true ↔
    suitable x = true ∧ x.event.erases = false ∧
    (hadEffect x x.filed = true ∨ (r = .transition ∧ hadEffect x x.last = true))) := amended
example : ∀ x, survives .former x = true ↔
    suitable x = true ∧ hadEffect x x.last = true ∧ x.event.oldGround = false := former
example : ∀ x, (survives .transition x = true ∧ survives .ordinary x = false) ↔
    suitable x = true ∧ x.event.erases = false ∧
    hadEffect x x.last = true ∧ hadEffect x x.filed = false := transitional_gain
example : ∀ x, survives .former x = true → survives .transition x = true := former_survives
example : ∀ x : Record, x.last ≤ x.filed → (∀ d, x.event ≠ .revocation d true) →
    survives .former x = true → survives .ordinary x = false →
    ∃ d, x.event = .supersession d ∧ x.last < d ∧ d ≤ x.filed := old_only
example : ∀ x : Record, x.last ≤ x.filed →
    ((survives .transition x = true ∧ survives .former x = false ∧ survives .ordinary x = false) ↔
     suitable x = true ∧ x.since ≤ x.last ∧
       ∃ d, x.event = .expiry d ∧ x.last < d ∧ d ≤ x.filed) := transition_only
example : ∀ x : Record, x.last ≤ x.filed →
    (x.event = .none ∨ ∃ d, x.event = .revocation d false) →
    survives .transition x = survives .ordinary x := stable_dates
example : ∀ (x : Record) c s, 739330 ≤ c →
    ((completionLimb x c x.start = true ∧ completionLimb x c s = false) ↔
      x.start ≤ 739189 ∧ 739189 < s ∧ x.phase ≠ .pre ∧ suitable x = true ∧
      revokedByFiling x = false ∧ hadEffect x x.last = true ∧ hadEffect x x.filed = false) := later_period
example : ∀ r (x : Record), r ≠ .former → x.phase ≠ .pre → x.form = .interim →
    (survives r x = true ↔ x.phase = .abandoned ∧ x.accompanies = true ∧
     x.event.erases = false ∧
     (hadEffect x x.filed = true ∨ (r = .transition ∧ hadEffect x x.last = true))) := interim_at_completion
example : ∀ r (x : Record) d, r ≠ .former → x.event = .revocation d false → x.filed < d →
    suitable x = true → x.since ≤ x.filed →
    provisional r x = true ∧ survives r x = false := later_revocation
example : ∀ earlier later : List Bool, true ∈ earlier →
    ((∀ b ∈ earlier, link b (assessed later) = .failed) ↔ ∀ b ∈ later, b = false) := earlier_loss
example : let x := exampleReturn (.expiry 739283)
    survives .former x = false ∧ survives .transition x = true ∧
    survives .ordinary x = false := expiry_gap
example : let x := exampleReturn (.supersession 739283)
    survives .former x = true ∧ survives .transition x = true ∧
    survives .ordinary x = false := supersession_gap
example : let x := { exampleReturn .none with since := 739252 }
    survives .former x = false ∧ survives .transition x = true ∧
    survives .ordinary x = true := later_grant

end Lexfold.Timing
