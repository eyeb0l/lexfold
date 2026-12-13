/- Restate the types separately. Expand the key restrictions and verdicts. -/
import Filing

namespace Lexfold.Filing

open Lexfold.Timing

example : ∀ (x : Record) u, x.since ≤ u → u ≤ x.filed →
    hadEffect x x.filed = true → hadEffect x u = true := interval
example : ∀ (x : Record) u, x.last < u → u ≤ x.filed → hadEffect x x.last = true →
    hadEffect x x.filed = true → hadEffect x u = true := no_gap
example : ∀ (x : Record) u d, x.last < u → u ≤ x.filed →
    (x.event = .expiry d ∨ x.event = .supersession d) →
    (observe x u = ⟨true, false, false⟩ ↔ x.since ≤ x.last ∧ x.last < d ∧ d ≤ u) ∧
    (observe x u = ⟨true, true, false⟩ ↔ x.since ≤ x.last ∧ u < d ∧ d ≤ x.filed) ∧
    (observe x u = ⟨false, true, false⟩ ↔
     x.last < x.since ∧ x.since ≤ u ∧ u < d ∧ d ≤ x.filed) := placement
example : ∀ (x : Record) u, x.start ≤ 739189 → 739330 ≤ x.filed → x.claim = x.filed →
    x.event.erases = false →
    test .transition (observe x u) = dateTest (regime x.claim x.start) x := timing_date
example : ∀ (x : Record) u, x.start ≤ 739189 → 739330 ≤ x.filed → x.claim = x.filed →
    (survives (regime x.claim x.start) x = true ↔
     suitable x = true ∧ x.event.erases = false ∧ test .transition (observe x u) = true) := timing_route
example : let x := exampleReturn (.expiry 739283)
    let missing := { x with accompanies := false }
    let lost := { x with completion := .failed }
    observe x 739266 = observe missing 739266 ∧ observe x 739266 = observe lost 739266 ∧
    test .transition (observe x 739266) = true ∧
    result .transition x = .«open» ∧ result .transition missing = .failed ∧
    result .transition lost = .failed := unchanged_dates
example : ∀ b : Days, (b.filed = true → b.uploaded = true) →
    (test .substitute b ≠ test .upload b ↔ b = ⟨true, false, false⟩) ∧
    (test .filing b ≠ test .additional b ↔ b = ⟨true, true, false⟩) ∧
    (test .additional b ≠ test .upload b ↔ b = ⟨false, true, false⟩) := forced_pairs
example : ∀ bs : List Days, ⟨true, false, false⟩ ∈ bs → ⟨true, true, false⟩ ∈ bs →
    ⟨false, true, false⟩ ∈ bs → ∀ r s : Rule, r ≠ s → ∃ b ∈ bs, test r b ≠ test s b := sufficient
example : ∀ bs : List Days, (∀ b ∈ bs, b.filed = true → b.uploaded = true) →
    ((∀ r s : Rule, r ≠ s → ∃ b ∈ bs, test r b ≠ test s b) ↔
     ⟨true, false, false⟩ ∈ bs ∧ ⟨true, true, false⟩ ∈ bs ∧
     ⟨false, true, false⟩ ∈ bs) := necessary_and_sufficient
example : ∀ b : Days, (∀ r s, test r b = test s b) ↔
    b = ⟨false, false, false⟩ ∨ b = ⟨true, true, true⟩ ∨ b = ⟨false, true, true⟩ := unanimous
example : ∀ b r, test r b = true → ∃ s : Rule, s ≠ r ∧ test s b = true := ambiguous_pass
example : ∀ b : Days, (b.filed = true → b.uploaded = true) →
    (test .transition b ≠ b.last ↔ b = ⟨false, true, true⟩) := sixth_rule
example : let x := { exampleReturn .none with since := 739283 }
    let late := observe x 739266
    late = ⟨false, false, true⟩ ∧
    separates [endOnly, late, uploadOnly] ∧ untilUpload ∉ [endOnly, late, uploadOnly] := late_start
example : let gap : Days := ⟨true, false, true⟩
    separates [gap, untilUpload, uploadOnly] ∧ endOnly ∉ [gap, untilUpload, uploadOnly] := interrupted
example : let game := { exampleReturn (.expiry 739283) with since := 738187 }
    let film := { exampleReturn (.supersession 739313) with since := 739253 }
    observe game 739285 = ⟨true, false, false⟩ ∧ observe game 739266 = ⟨true, true, false⟩ ∧
    observe film 739266 = ⟨false, true, false⟩ ∧
    observe { game with since := 738246, event := .expiry 739342 } 739266 = ⟨true, true, true⟩ ∧
    observe { game with since := 738125, event := .expiry 739221 } 739266 = ⟨false, false, false⟩ ∧
    observe { film with event := .supersession 739344 } 739266 = ⟨false, true, true⟩ := dated_rows

end Lexfold.Filing
