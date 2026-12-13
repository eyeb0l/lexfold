/- Public statements. A proof of a weakened proposition must fail here
   even when it type-checks in the edited Claims module. -/
import Claims
open Place

section
open Deposit

example : ∀ e, before e = proposed e := receipt
example : ∀ start es, ledger before es = ledger (after start) es := relocation
example : ∀ e : Entry, useInsertion e.agreement e = true ∧
    useInsertion (e.agreement + 1) e = false ∧
    after e.agreement e = after (e.agreement + 1) e := changeOfText
example : ∀ xs d, reached xs (d+29) = reached xs (d+28) + onDay xs d := recover
example : ∀ xs ys, (∀ k, reached xs k = reached ys k) ↔
    (∀ d, onDay xs d = onDay ys d) := sufficientAndNecessary
example : ∀ d e a b t, d < e → 0 < a → 0 < b →
    reached [(d,a), (e,b)] (d+29) ≠ reached [(t,a+b)] (d+29) := cannotMerge
example : ∀ d other, agreementDay d none + 1 = d + 15 ∧ repaymentEnd d none = d + 20 ∧
    agreementDay d (some other) = other ∧ repaymentEnd d (some other) = other + 6 := inclusiveCount
end

section
open Record

example : ∀ f, section8 order f = proposed f := recording
example : ∀ start f, section8 order f = after start f := continuity
example : ∀ f : File, useSubstitution f.begun f = true ∧
    useSubstitution (f.begun + 1) f = false ∧
    after f.begun f = after (f.begun + 1) f := changeOfText
example : ∀ start f, cautious (section8 order) f = cautious (after start) f ∧
    (cautious (after start) f = .review ↔
      section8 order f = some true ∧ f.notified ≤ f.granted) := scopeOfCaution
example : ∀ start (f : File), f.notified < start → start ≤ f.begun →
    cautious (section8 order) f = .meets →
    useSubstitution start f = true ∧ cautious (after start) f = .meets ∧
    cautious (after start) (discard start f) = .fails := earlierNotice
example : ∀ p notice n a r, section8 (labels n a r) (file notice p) =
    some (answer (n,a,r) (notice,p)) := probe
example : ∀ (new old : List Probe) n a r,
    ((new.map fun p => section8 (labels n a r) (file true p)),
     (old.map fun p => section8 (labels n a r) (file false p))) =
    ((report new old n a r).1.map some, (report new old n a r).2.map some) := grouped
example : confirms pair [] ∧
    ∀ new old, confirms new old → 2 ≤ new.length + old.length := twoToConfirm
example : diagnoses triple pair ∧
    ∀ new old, diagnoses new old → 5 ≤ new.length + old.length := fiveToDiagnose
example : (∀ n a r m b s : Bool, adaptive (n,a,r) = adaptive (m,b,s) →
    n = m ∧ a = b ∧ r = s) ∧
    (∀ first second third, ¬ ∀ x y,
      three first second third x = three first second third y → x = y) := fourAdaptive
end

#print axioms Place.Deposit.receipt
#print axioms Place.Deposit.relocation
#print axioms Place.Deposit.changeOfText
#print axioms Place.Deposit.recover
#print axioms Place.Deposit.sufficientAndNecessary
#print axioms Place.Deposit.cannotMerge
#print axioms Place.Deposit.inclusiveCount
#print axioms Place.Record.recording
#print axioms Place.Record.continuity
#print axioms Place.Record.changeOfText
#print axioms Place.Record.scopeOfCaution
#print axioms Place.Record.earlierNotice
#print axioms Place.Record.probe
#print axioms Place.Record.grouped
#print axioms Place.Record.twoToConfirm
#print axioms Place.Record.fiveToDiagnose
#print axioms Place.Record.fourAdaptive
