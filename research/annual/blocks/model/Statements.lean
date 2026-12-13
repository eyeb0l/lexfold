import Quotation

namespace Lexfold.Quotation

example : ∀ {α : Type} [DecidableEq α] (v : Passage → α) (cs : List Cell),
    cs.all (opposed v) = true → ∀ f : α → Answer,
    2 * pairs cs ≤ 2 * missed (f ∘ v) (panel cs) + referred (f ∘ v) (panel cs) := lower
example : ∀ {α : Type} [DecidableEq α] (v : Passage → α) (cs : List Cell),
    cs.all (opposed v) = true → separate v cs = true → ∀ k, k ≤ pairs cs →
    ∃ f : α → Answer, missed (f ∘ v) (panel cs) = pairs cs - k ∧
      referred (f ∘ v) (panel cs) = 2 * k := attain
example : ∀ {β : Type} (extra : Passage → β) (xs : List Passage),
    (∃ f : Key × β → Bool, ∀ x ∈ xs, f (x.key, extra x) = agrees x) ↔
    (∃ g : Key × β → Bool, ∀ x ∈ xs,
      g (x.key, extra x) = (x.sourceBlock == x.key.targetBlock)) := needed
example : ∀ xs : List Passage, ∃ f : Key × Nat → Bool,
    ∀ x ∈ xs, f (x.key, x.sourceBlock) = agrees x := keep_block
example : (panel sample).length = 140 ∧ (panel sample).countP agrees = 81 ∧
    (panel sample).countP (fun x => x.key.inside) = 136 := counts
example : (∀ f : Key → Answer,
    74 ≤ 2 * missed (f ∘ Passage.key) (panel sample) + referred (f ∘ Passage.key) (panel sample)) ∧
    (∀ k, k ≤ 37 → ∃ f : Key → Answer, missed (f ∘ Passage.key) (panel sample) = 37 - k ∧
      referred (f ∘ Passage.key) (panel sample) = 2 * k) := numbers
example : (∀ f : Key × Nat → Answer,
    62 ≤ 2 * missed (f ∘ extended) (panel sample) + referred (f ∘ extended) (panel sample)) ∧
    (∀ k, k ≤ 31 → ∃ f : Key × Nat → Answer, missed (f ∘ extended) (panel sample) = 31 - k ∧
      referred (f ∘ extended) (panel sample) = 2 * k) := with_words

end Lexfold.Quotation
