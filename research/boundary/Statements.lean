import Boundary

namespace Lexfold.Boundary

variable {T : Type}

example : ∀ (w : Windows T) h, A w h → B w h := a_implies_b
example : ∀ r : Record T, Fits r r.yes ∧ Fits r (fun i => ¬ r.no i) := extreme_files
example : ∀ (w : Windows T) r, Possible r (Neither w) ↔ ¬ B w r.yes := neither_possible
example : ∀ (w : Windows T) r, Possible r (Both w) ↔ OpenFor r w.last := both_possible
example : ∀ (w : Windows T) r, Possible r (Split w) ↔
    ∃ s, w.eligible s ∧ OpenFor r s ∧ ∃ t, w.last t ∧ ¬ r.yes t ∧ ¬ s t := split_possible
example : ∀ (w : Windows T) r, Forced r (Split w) ↔
    B w r.yes ∧ ∃ t, w.last t ∧ r.no t := split_forced
example : ∀ (w : Windows T) r, Minimal w r ↔
    w.eligible r.yes ∧ Irreducible w r.yes ∧
    ∃ t, w.last t ∧ ∀ i, r.no i ↔ i = t := minimal_evidence
example : ∀ (w : Windows T) r q, Within r q →
    Possible q (Split w) → Possible r (Split w) := refine_record
example : ∀ last others (p : Span Nat → Prop),
    (∃ s, (finiteWindows last others).eligible s ∧ p s) ↔
    ∃ xs ∈ last :: others, p (fun i => i ∈ xs) := finite_spans
example : ∀ i s, outside i s = true ↔ i ∉ s := outside_exact
example : ∀ last others m,
    let w := finiteWindows last others
    let r := notes m
    let a := outcomes last others m
    (a.neither = true ↔ Possible r (Neither w)) ∧
    (a.split = true ↔ Possible r (Split w)) ∧
    (a.both = true ↔ Possible r (Both w)) := finite_exact
example : ∀ (w : Windows Nat) (h : Span Nat),
    (∀ i, w.last i ↔ i = 1 ∨ i = 2) →
    w.eligible (fun i => i = 0 ∨ i = 1) →
    (∀ s, w.eligible s → s 1 ∧ (s 0 ∨ s 2)) →
    (A w h ↔ h 1 ∧ h 2) ∧ (B w h ↔ h 1 ∧ (h 0 ∨ h 2)) := three_blocks
example :
    let w := finiteWindows [1, 2] [[0, 1]]
    let r := notes fun i => if i = 1 then .unknown else .yes
    Possible r (Neither w) ∧ Possible r (Both w) ∧ ¬ Possible r (Split w) := shared_unknown

example : ∀ w early final, Landmarks w early final →
    ∀ c, Split w (through c) ↔ early ≤ c ∧ c < final := single_loss
example : ∀ w early final, Landmarks w early final → ∀ lo hi, lo ≤ hi →
    ((∃ c, lo ≤ c ∧ c ≤ hi ∧ Split w (through c)) ↔
      early < final ∧ early ≤ hi ∧ lo < final) ∧
    ((∀ c, lo ≤ c → c ≤ hi → Split w (through c)) ↔
      early ≤ lo ∧ hi < final) := uncertain_loss

example : ∀ (w v : Windows T) r, (∀ s, v.eligible s → w.eligible s) →
    ((∀ h, Fits r h → (B w h ↔ B v h)) ↔
      ∀ s, w.eligible s → OpenFor r s →
        ∃ u, v.eligible u ∧ ∀ i, u i → r.yes i ∨ s i) := compression_exact
example : ∀ (w : Windows T) r,
    (∀ h, B (suffixOnly w) h ↔ A w h) ∧
    ((∀ h, Fits r h → (B w h ↔ B (suffixOnly w) h)) ↔ ¬ Possible r (Split w)) := truncation

end Lexfold.Boundary
