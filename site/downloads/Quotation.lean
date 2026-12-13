import Init

/-!
Can a checker decide whether a recorded destination stays within the quotation
when the printed reference calls for it? The scope of the printed reference is a
supplied reading. No statement here establishes a legal meaning.

The finite tables use one number per distinct field value. Two equal numbers in
the same column denote equal values. The register and its two independent
extractions supply this representation. Source and target block numbers are
local to one document. Codes identify the passages and are hidden from a rule.
-/

namespace Lexfold.Quotation

structure Key where
  act : Nat
  sourcePath : Nat
  mark : Nat
  targetId : Nat
  targetBlock : Nat
  targetPath : Nat
  targetWords : Nat
  localWords : Nat
  inside : Bool
  deriving DecidableEq

structure Passage where
  code : Nat
  sourceBlock : Nat
  paragraph : Nat
  key : Key

def agrees (r : Passage) : Bool :=
  (r.sourceBlock == r.key.targetBlock) == r.key.inside

def extended (r : Passage) := (r.key, r.paragraph)

/-- A rule says "agrees", "disagrees", or refers the mark for review. -/
abbrev Answer := Option Bool

def missed (p : Passage → Answer) (xs : List Passage) : Nat :=
  xs.countP (fun x => p x == some (!agrees x))

def referred (p : Passage → Answer) (xs : List Passage) : Nat :=
  xs.countP (fun x => (p x).isNone)

/-- Cells partition a panel into singletons and conflicting pairs. -/
inductive Cell where
  | single (a : Passage)
  | pair (a b : Passage)

def entries : Cell → List Passage
  | .single a => [a]
  | .pair a b => [a, b]

def representative : Cell → Passage
  | .single a => a
  | .pair a _ => a

def charge : Cell → Nat
  | .single _ => 0
  | .pair _ _ => 1

def pairs (xs : List Cell) := (xs.map charge).sum
def panel (xs : List Cell) := xs.flatMap entries

variable {α : Type} [DecidableEq α]

def opposed (v : Passage → α) : Cell → Bool
  | .single _ => true
  | .pair a b => decide (v a = v b) && (agrees a != agrees b)

/-- One representative per observed input. Splitting repeated inputs between
cells preserves a lower bound but could make it unattainable. -/
def separate (v : Passage → α) : List Cell → Bool
  | [] => true
  | c :: cs => ((panel cs).all fun x => decide (v x ≠ v (representative c))) && separate v cs

private theorem one_cell (v : Passage → α) (f : α → Answer) (c : Cell)
    (cert : opposed v c = true) :
    2 * charge c ≤ 2 * missed (f ∘ v) (entries c) + referred (f ∘ v) (entries c) := by
  cases c with
  | single a => simp [charge]
  | pair a b =>
    simp [opposed] at cert
    obtain ⟨same, diff⟩ := cert
    cases ra : agrees a <;> cases rb : agrees b <;> cases hf : f (v a) with
    | none => simp_all [charge, missed, referred, entries, ← same]
    | some answer => cases answer <;> simp_all [charge, missed, referred, entries, ← same]

/-- With equal input a deterministic rule gives both members the same answer.
One mistaken classification or two referrals are unavoidable for each pair. -/
theorem lower (v : Passage → α) (cs : List Cell) (cert : cs.all (opposed v) = true)
    (f : α → Answer) :
    2 * pairs cs ≤ 2 * missed (f ∘ v) (panel cs) + referred (f ∘ v) (panel cs) := by
  induction cs with
  | nil => simp [pairs]
  | cons c cs ih =>
    simp only [List.all_cons, Bool.and_eq_true] at cert
    have step := one_cell v f c cert.1
    have tail := ih cert.2
    simp only [pairs, panel, List.map_cons, List.sum_cons, List.flatMap_cons, missed,
      referred, List.countP_append] at step tail ⊢
    omega

private theorem choose_one (v : Passage → α) (c : Cell) (cert : opposed v c = true)
    (k : Nat) (hk : k ≤ charge c) :
    ∃ action, ∀ f : α → Answer, f (v (representative c)) = action →
      missed (f ∘ v) (entries c) = charge c - k ∧ referred (f ∘ v) (entries c) = 2 * k := by
  cases c with
  | single a =>
    have h : k = 0 := by simpa [charge] using hk
    refine ⟨some (agrees a), ?_⟩
    intro f ha
    simp [representative] at ha
    cases h₁ : agrees a <;> simp [missed, referred, entries, h, charge, ha, h₁]
  | pair a b =>
    simp [opposed] at cert
    obtain ⟨same, diff⟩ := cert
    simp [charge] at hk
    refine ⟨if k = 0 then some (agrees a) else none, ?_⟩
    intro f ha
    simp only [representative] at ha
    have h : k = 0 ∨ k = 1 := by omega
    rcases h with rfl | rfl <;> cases ra : agrees a <;> cases rb : agrees b <;>
      simp_all [missed, referred, entries, charge, ← same]

private theorem preserve (p q : Passage → Answer) (xs : List Passage)
    (eq : ∀ r ∈ xs, p r = q r) :
    missed p xs = missed q xs ∧ referred p xs = referred q xs := by
  constructor
  · apply List.countP_congr
    intro x hx
    rw [eq x hx]
  · apply List.countP_congr
    intro x hx
    rw [eq x hx]

/-- Every point of the bound can be attained on a separated panel. This is an
existence result for a table fitted to these readings, not a prediction. -/
theorem attain (v : Passage → α) (cs : List Cell) (cert : cs.all (opposed v) = true)
    (sep : separate v cs = true) (k : Nat) (hk : k ≤ pairs cs) :
    ∃ f : α → Answer, missed (f ∘ v) (panel cs) = pairs cs - k ∧
      referred (f ∘ v) (panel cs) = 2 * k := by
  induction cs generalizing k with
  | nil =>
    refine ⟨fun _ => none, ?_⟩
    simp [pairs] at hk
    simp [missed, referred, pairs, panel, hk]
  | cons c cs ih =>
    simp only [List.all_cons, Bool.and_eq_true] at cert
    simp only [separate, Bool.and_eq_true, List.all_eq_true, decide_eq_true_eq] at sep
    have size : pairs (c :: cs) = charge c + pairs cs := by simp [pairs]
    obtain ⟨f, left, right⟩ := ih cert.2 sep.2 (min k (pairs cs)) (Nat.min_le_right _ _)
    obtain ⟨choice, good⟩ := choose_one v c cert.1 (k - pairs cs) (by omega)
    let g := fun x => if x = v (representative c) then choice else f x
    have copy : ∀ r ∈ panel cs, (g ∘ v) r = (f ∘ v) r := by
      intro r mem
      simp [g, sep.1 r mem]
    have head := good g (by simp [g])
    have tail := preserve _ _ _ copy
    refine ⟨g, ?_⟩
    rw [size]
    simp only [missed, referred, panel, List.flatMap_cons, List.countP_append] at head tail left right ⊢
    omega

/-- On any set of marks, extra evidence permits exact classification precisely
when it permits recovery of the same-quotation bit. The key already includes
the scope reading. No particular source identifier is required. -/
theorem needed {β : Type} (extra : Passage → β) (xs : List Passage) :
    (∃ f : Key × β → Bool, ∀ x ∈ xs, f (x.key, extra x) = agrees x) ↔
    (∃ g : Key × β → Bool, ∀ x ∈ xs, g (x.key, extra x) = (x.sourceBlock == x.key.targetBlock)) := by
  constructor
  · rintro ⟨f, correct⟩
    refine ⟨fun p => f p == p.1.inside, ?_⟩
    intro x hx
    change (f (x.key, extra x) == x.key.inside) = _
    rw [correct x hx, agrees]
    cases x.sourceBlock == x.key.targetBlock <;> cases x.key.inside <;> rfl
  · rintro ⟨g, correct⟩
    refine ⟨fun p => g p == p.1.inside, ?_⟩
    intro x hx
    change (g (x.key, extra x) == x.key.inside) = _
    rw [correct x hx, agrees]

/-- Keeping the source block suffices for this comparison on every panel. -/
theorem keep_block (xs : List Passage) :
    ∃ f : Key × Nat → Bool, ∀ x ∈ xs, f (x.key, x.sourceBlock) = agrees x :=
  (needed Passage.sourceBlock xs).mpr ⟨fun p => p.2 == p.1.targetBlock, fun _ _ => rfl⟩

/-- Each cell was formed without its source paragraph. Read the paragraph too
and any pair with distinct text separates into two singletons. -/
def refineCell : Cell → List Cell
  | .single a => [.single a]
  | .pair a b => if a.paragraph = b.paragraph then [.pair a b] else [.single a, .single b]

private theorem unchanged (cs : List Cell) : panel (cs.flatMap refineCell) = panel cs := by
  induction cs with
  | nil => rfl
  | cons c cs ih =>
    simp only [panel, List.flatMap_cons, List.flatMap_append] at ih ⊢
    rw [ih]
    cases c with
    | single => rfl
    | pair a b => simp only [refineCell]; split <;> rfl

def sharp (v : Passage → α) (xs : List Passage) (n : Nat) : Prop :=
  (∀ f : α → Answer, 2 * n ≤ 2 * missed (f ∘ v) xs + referred (f ∘ v) xs) ∧
  (∀ k, k ≤ n → ∃ f : α → Answer,
    missed (f ∘ v) xs = n - k ∧ referred (f ∘ v) xs = 2 * k)

private theorem certify (v : Passage → α) (cs : List Cell) (n : Nat)
    (cert : cs.all (opposed v) = true) (sep : separate v cs = true) (size : pairs cs = n) :
    sharp v (panel cs) n := by
  subst n
  exact ⟨lower v cs cert, attain v cs cert sep⟩

/- Each entry gives the panel code in hex, source block, paragraph and then the
nine fields of Key in order. The codes lead back to both reading sheets. -/
-- BEGIN DATA
def sample : List Cell := [
  .single ⟨0x8ea223fa, 114, 76, ⟨1, 43, 27, 41, 114, 39, 24, 24, true⟩⟩,
  .single ⟨0xab0b6937, 121, 77, ⟨1, 43, 27, 42, 121, 39, 24, 24, true⟩⟩,
  .single ⟨0x8fe4a70e, 114, 89, ⟨1, 44, 27, 41, 114, 39, 24, 24, true⟩⟩,
  .single ⟨0x8a28c0e2, 121, 89, ⟨1, 44, 27, 42, 121, 39, 24, 24, true⟩⟩,
  .pair ⟨0xb6c3c06b, 55, 67, ⟨2, 1, 1, 17, 55, 22, 5, 5, true⟩⟩ ⟨0xb9a0e2c5, 60, 67, ⟨2, 1, 1, 17, 55, 22, 5, 5, true⟩⟩,
  .single ⟨0x2522af72, 60, 68, ⟨2, 1, 18, 16, 55, 21, 43, 44, true⟩⟩,
  .pair ⟨0xf4c25501, 55, 12, ⟨2, 3, 14, 28, 55, 1, 2, 2, true⟩⟩ ⟨0x63dbfe49, 60, 11, ⟨2, 3, 14, 28, 55, 1, 2, 2, true⟩⟩,
  .pair ⟨0xcb555fb4, 55, 20, ⟨2, 7, 5, 10, 55, 13, 38, 38, true⟩⟩ ⟨0x2abe56b8, 60, 20, ⟨2, 7, 5, 10, 55, 13, 38, 38, true⟩⟩,
  .pair ⟨0x649ce48e, 55, 65, ⟨2, 8, 1, 17, 55, 22, 5, 5, true⟩⟩ ⟨0xa5d474ce, 60, 65, ⟨2, 8, 1, 17, 55, 22, 5, 5, true⟩⟩,
  .single ⟨0xbe7a21f5, 60, 66, ⟨2, 8, 18, 16, 55, 21, 43, 44, true⟩⟩,
  .pair ⟨0x85ad6847, 55, 44, ⟨2, 9, 2, 9, 55, 10, 16, 16, true⟩⟩ ⟨0x0575f894, 60, 44, ⟨2, 9, 2, 9, 55, 10, 16, 16, true⟩⟩,
  .pair ⟨0xbc64f48e, 55, 48, ⟨2, 10, 2, 9, 55, 10, 16, 16, true⟩⟩ ⟨0xc283e799, 60, 48, ⟨2, 10, 2, 9, 55, 10, 16, 16, true⟩⟩,
  .pair ⟨0x8fad68c2, 55, 9, ⟨2, 12, 2, 9, 55, 10, 16, 16, true⟩⟩ ⟨0x8257e76e, 60, 8, ⟨2, 12, 2, 9, 55, 10, 16, 16, true⟩⟩,
  .pair ⟨0x0417858d, 55, 7, ⟨2, 12, 2, 14, 55, 17, 18, 18, true⟩⟩ ⟨0x98ce03bb, 60, 6, ⟨2, 12, 2, 14, 55, 17, 18, 18, true⟩⟩,
  .single ⟨0x4c683cb7, 60, 10, ⟨2, 12, 16, 8, 55, 9, 22, 23, true⟩⟩,
  .pair ⟨0x94433e7b, 55, 80, ⟨2, 13, 5, 10, 55, 13, 38, 38, true⟩⟩ ⟨0x498e42ea, 60, 80, ⟨2, 13, 5, 10, 55, 13, 38, 38, true⟩⟩,
  .pair ⟨0x5925a7e5, 55, 79, ⟨2, 13, 9, 11, 55, 14, 52, 52, true⟩⟩ ⟨0x3f66c862, 60, 79, ⟨2, 13, 9, 11, 55, 14, 52, 52, true⟩⟩,
  .single ⟨0xb9dfd415, 60, 81, ⟨2, 13, 16, 8, 55, 9, 22, 23, true⟩⟩,
  .single ⟨0x606340f5, 81, 37, ⟨2, 14, 2, 9, 55, 10, 16, 20, true⟩⟩,
  .pair ⟨0xa5e7dca1, 55, 40, ⟨2, 15, 4, 15, 55, 18, 30, 30, true⟩⟩ ⟨0xfbd8aae8, 60, 40, ⟨2, 15, 4, 15, 55, 18, 30, 30, true⟩⟩,
  .pair ⟨0xeb6dc4a9, 55, 90, ⟨2, 16, 6, 12, 55, 15, 41, 41, true⟩⟩ ⟨0x5b66e7d5, 60, 90, ⟨2, 16, 6, 12, 55, 15, 41, 41, true⟩⟩,
  .single ⟨0x002769ec, 60, 91, ⟨2, 16, 16, 8, 55, 9, 22, 23, true⟩⟩,
  .pair ⟨0xc39fd082, 55, 49, ⟨2, 17, 4, 15, 55, 18, 30, 30, true⟩⟩ ⟨0xf482b02f, 60, 49, ⟨2, 17, 4, 15, 55, 18, 30, 30, true⟩⟩,
  .pair ⟨0x7c0f78be, 55, 57, ⟨2, 18, 4, 15, 55, 18, 30, 30, true⟩⟩ ⟨0x830a9493, 60, 57, ⟨2, 18, 4, 15, 55, 18, 30, 30, true⟩⟩,
  .single ⟨0xcf7c46cd, 81, 5, ⟨2, 20, 2, 14, 55, 17, 18, 17, true⟩⟩,
  .pair ⟨0xef465812, 55, 18, ⟨2, 21, 1, 17, 55, 22, 5, 5, true⟩⟩ ⟨0x2724f679, 60, 19, ⟨2, 21, 1, 17, 55, 22, 5, 5, true⟩⟩,
  .single ⟨0x46d678cc, 60, 36, ⟨2, 22, 2, 18, 55, 23, 14, 15, true⟩⟩,
  .single ⟨0xffa06fcb, 60, 35, ⟨2, 22, 10, 19, 55, 24, 57, 58, true⟩⟩,
  .single ⟨0x63437295, 60, 34, ⟨2, 22, 13, 20, 55, 25, 64, 63, true⟩⟩,
  .pair ⟨0x39d0574d, 55, 70, ⟨2, 23, 9, 22, 55, 27, 51, 51, true⟩⟩ ⟨0xb8cc6c6d, 60, 69, ⟨2, 23, 9, 22, 55, 27, 51, 51, true⟩⟩,
  .single ⟨0xbc6e7705, 81, 41, ⟨2, 24, 4, 15, 55, 18, 30, 27, true⟩⟩,
  .pair ⟨0x5fe86cac, 55, 45, ⟨2, 24, 19, 24, 55, 29, 47, 47, true⟩⟩ ⟨0x0e98f1a4, 60, 45, ⟨2, 24, 19, 24, 55, 29, 47, 47, true⟩⟩,
  .pair ⟨0x57057f3b, 55, 50, ⟨2, 25, 1, 17, 55, 22, 5, 5, true⟩⟩ ⟨0x3c94bf64, 60, 50, ⟨2, 25, 1, 17, 55, 22, 5, 5, true⟩⟩,
  .single ⟨0x8d76afa0, 60, 52, ⟨2, 25, 2, 18, 55, 23, 14, 15, true⟩⟩,
  .single ⟨0x5487fc0e, 81, 49, ⟨2, 25, 4, 15, 55, 18, 30, 27, true⟩⟩,
  .single ⟨0x9fef97bb, 60, 51, ⟨2, 25, 4, 21, 55, 26, 26, 25, true⟩⟩,
  .single ⟨0x53b46df6, 81, 57, ⟨2, 26, 4, 15, 55, 18, 30, 27, true⟩⟩,
  .single ⟨0x6014c131, 55, 56, ⟨2, 26, 6, 23, 55, 28, 42, 42, true⟩⟩,
  .pair ⟨0xa8713e83, 55, 74, ⟨2, 27, 1, 17, 55, 22, 5, 5, true⟩⟩ ⟨0x52620cdf, 60, 74, ⟨2, 27, 1, 17, 55, 22, 5, 5, true⟩⟩,
  .single ⟨0x4fc9ab2a, 60, 75, ⟨2, 27, 18, 16, 55, 21, 43, 44, true⟩⟩,
  .pair ⟨0x7617a9d8, 55, 22, ⟨2, 28, 1, 17, 55, 22, 5, 5, true⟩⟩ ⟨0xc094b1bd, 60, 22, ⟨2, 28, 1, 17, 55, 22, 5, 5, true⟩⟩,
  .single ⟨0xb353f27b, 60, 23, ⟨2, 28, 18, 16, 55, 21, 43, 44, true⟩⟩,
  .pair ⟨0x720eb973, 55, 63, ⟨2, 29, 1, 17, 55, 22, 5, 5, true⟩⟩ ⟨0x3072bc5c, 60, 63, ⟨2, 29, 1, 17, 55, 22, 5, 5, true⟩⟩,
  .pair ⟨0x9c6edb7b, 55, 61, ⟨2, 29, 4, 29, 55, 2, 28, 28, true⟩⟩ ⟨0xc6e7c012, 60, 61, ⟨2, 29, 4, 29, 55, 2, 28, 28, true⟩⟩,
  .pair ⟨0x080a0bb0, 55, 60, ⟨2, 29, 8, 30, 55, 3, 50, 50, true⟩⟩ ⟨0xed82ef98, 60, 60, ⟨2, 29, 8, 30, 55, 3, 50, 50, true⟩⟩,
  .pair ⟨0x9c071215, 55, 62, ⟨2, 29, 14, 28, 55, 1, 2, 2, true⟩⟩ ⟨0x363d73cb, 60, 62, ⟨2, 29, 14, 28, 55, 1, 2, 2, true⟩⟩,
  .single ⟨0x39c2cb64, 60, 64, ⟨2, 29, 18, 16, 55, 21, 43, 44, true⟩⟩,
  .pair ⟨0xa5ae05be, 55, 4, ⟨2, 30, 2, 26, 55, 31, 19, 19, true⟩⟩ ⟨0x259d9627, 60, 4, ⟨2, 30, 2, 26, 55, 31, 19, 19, true⟩⟩,
  .pair ⟨0x895c1bc3, 55, 3, ⟨2, 30, 4, 27, 55, 32, 29, 29, true⟩⟩ ⟨0x553c6035, 60, 3, ⟨2, 30, 4, 27, 55, 32, 29, 29, true⟩⟩,
  .pair ⟨0xbbb5db0d, 55, 84, ⟨2, 32, 4, 15, 55, 18, 30, 30, true⟩⟩ ⟨0xcd4d2873, 60, 84, ⟨2, 32, 4, 15, 55, 18, 30, 30, true⟩⟩,
  .single ⟨0x0eaed912, 60, 85, ⟨2, 32, 17, 13, 55, 16, 36, 35, true⟩⟩,
  .pair ⟨0xee504d03, 55, 72, ⟨2, 33, 1, 17, 55, 22, 5, 5, true⟩⟩ ⟨0xd5905ef2, 60, 72, ⟨2, 33, 1, 17, 55, 22, 5, 5, true⟩⟩,
  .single ⟨0xc2d5368b, 60, 73, ⟨2, 33, 18, 16, 55, 21, 43, 44, true⟩⟩,
  .pair ⟨0xd2d87476, 55, 83, ⟨2, 34, 19, 24, 55, 29, 47, 47, true⟩⟩ ⟨0xf1345421, 60, 83, ⟨2, 34, 19, 24, 55, 29, 47, 47, true⟩⟩,
  .pair ⟨0x077c0ec3, 55, 82, ⟨2, 35, 4, 27, 55, 32, 29, 29, true⟩⟩ ⟨0xde45f825, 60, 82, ⟨2, 35, 4, 27, 55, 32, 29, 29, true⟩⟩,
  .pair ⟨0x850c2859, 55, 53, ⟨2, 36, 1, 25, 55, 30, 6, 6, true⟩⟩ ⟨0x43f32ca1, 60, 53, ⟨2, 36, 1, 25, 55, 30, 6, 6, true⟩⟩,
  .single ⟨0x8b3bd3a9, 127, 93, ⟨3, 38, 20, 43, 127, 34, 49, 49, true⟩⟩,
  .single ⟨0xcbc25d93, 169, 92, ⟨3, 38, 20, 48, 169, 34, 49, 49, true⟩⟩,
  .single ⟨0x240084b1, 27, 25, ⟨3, 41, 25, 31, 25, 35, 11, 10, true⟩⟩,
  .single ⟨0xe04b7321, 27, 26, ⟨3, 42, 25, 31, 25, 35, 11, 10, true⟩⟩,
  .single ⟨0xdd2b3a24, 66, 46, ⟨3, 45, 28, 36, 66, 41, 37, 37, true⟩⟩,
  .single ⟨0xc4521e2b, 69, 46, ⟨3, 45, 28, 37, 69, 41, 37, 37, true⟩⟩,
  .single ⟨0x79e03a29, 66, 47, ⟨3, 46, 28, 36, 66, 41, 37, 37, true⟩⟩,
  .single ⟨0x3dbda27e, 69, 47, ⟨3, 46, 28, 37, 69, 41, 37, 37, true⟩⟩,
  .single ⟨0xc2aaf5e1, 196, 86, ⟨3, 50, 10, 49, 195, 44, 56, 54, false⟩⟩,
  .single ⟨0x18dd4297, 133, 87, ⟨3, 51, 11, 44, 129, 45, 60, 59, false⟩⟩,
  .single ⟨0xf3c95565, 194, 38, ⟨4, 6, 11, 51, 194, 8, 61, 61, true⟩⟩,
  .single ⟨0x21d8e9ea, 195, 38, ⟨4, 6, 11, 58, 195, 8, 61, 61, true⟩⟩,
  .single ⟨0xbc583860, 194, 39, ⟨4, 6, 22, 50, 194, 7, 8, 8, true⟩⟩,
  .single ⟨0x2aaf2344, 195, 39, ⟨4, 6, 22, 57, 195, 7, 8, 8, true⟩⟩,
  .single ⟨0xda4fe0be, 195, 16, ⟨4, 7, 2, 57, 195, 7, 8, 8, true⟩⟩,
  .single ⟨0xbf46a4a1, 195, 15, ⟨4, 7, 11, 58, 195, 8, 61, 61, true⟩⟩,
  .single ⟨0xbee6d0ee, 195, 17, ⟨4, 7, 21, 56, 195, 6, 7, 7, true⟩⟩,
  .single ⟨0x13e56e60, 194, 42, ⟨4, 9, 12, 53, 194, 12, 62, 62, true⟩⟩,
  .single ⟨0xa3bc644a, 195, 42, ⟨4, 9, 12, 60, 195, 12, 62, 62, true⟩⟩,
  .single ⟨0xef314e74, 194, 43, ⟨4, 9, 23, 52, 194, 11, 21, 21, true⟩⟩,
  .single ⟨0xa6eaa9e6, 195, 43, ⟨4, 9, 23, 59, 195, 11, 21, 21, true⟩⟩,
  .single ⟨0xd698d1e2, 194, 32, ⟨4, 19, 10, 55, 194, 20, 55, 55, true⟩⟩,
  .single ⟨0xad0c79f1, 195, 32, ⟨4, 19, 10, 62, 195, 20, 55, 55, true⟩⟩,
  .single ⟨0x95d5569c, 194, 33, ⟨4, 19, 22, 54, 194, 19, 9, 9, true⟩⟩,
  .single ⟨0x393c179a, 195, 33, ⟨4, 19, 22, 61, 195, 19, 9, 9, true⟩⟩,
  .single ⟨0x23cd2877, 170, 71, ⟨4, 48, 7, 45, 169, 43, 45, 46, false⟩⟩,
  .single ⟨0xe5741afd, 9, 55, ⟨5, 47, 5, 1, 9, 40, 33, 33, true⟩⟩,
  .single ⟨0x5d586cb2, 18, 55, ⟨5, 47, 5, 3, 18, 40, 33, 33, true⟩⟩,
  .pair ⟨0x600eaff7, 9, 54, ⟨5, 47, 6, 2, 9, 42, 39, 39, true⟩⟩ ⟨0x329550f8, 18, 54, ⟨5, 47, 6, 2, 9, 42, 39, 39, true⟩⟩,
  .pair ⟨0x6e17e9ce, 30, 58, ⟨6, 2, 6, 6, 30, 4, 40, 40, true⟩⟩ ⟨0x21da9f38, 78, 58, ⟨6, 2, 6, 6, 30, 4, 40, 40, true⟩⟩,
  .pair ⟨0x59a558d2, 30, 13, ⟨6, 4, 15, 7, 30, 5, 3, 3, true⟩⟩ ⟨0xc47d9c70, 78, 13, ⟨6, 4, 15, 7, 30, 5, 3, 3, true⟩⟩,
  .pair ⟨0xe85e15bb, 30, 2, ⟨6, 5, 15, 7, 30, 5, 3, 3, true⟩⟩ ⟨0xe2665f50, 78, 1, ⟨6, 5, 15, 7, 30, 5, 3, 3, true⟩⟩,
  .pair ⟨0x26acb845, 30, 88, ⟨6, 11, 17, 4, 30, 16, 31, 31, true⟩⟩ ⟨0x2669237c, 78, 88, ⟨6, 11, 17, 4, 30, 16, 31, 31, true⟩⟩,
  .pair ⟨0xda7c21a2, 30, 21, ⟨6, 31, 1, 5, 30, 30, 1, 1, true⟩⟩ ⟨0x9cd87f9d, 78, 21, ⟨6, 31, 1, 5, 30, 30, 1, 1, true⟩⟩,
  .single ⟨0x4171b283, 214, 27, ⟨6, 42, 3, 63, 214, 37, 13, 13, true⟩⟩,
  .single ⟨0xc46ff467, 216, 27, ⟨6, 42, 3, 64, 216, 37, 13, 13, true⟩⟩,
  .single ⟨0xf3f4df1c, 56, 24, ⟨7, 39, 3, 34, 56, 37, 12, 12, true⟩⟩,
  .single ⟨0x64cfe3c7, 68, 24, ⟨7, 39, 3, 39, 68, 37, 12, 12, true⟩⟩,
  .single ⟨0xe994a686, 56, 78, ⟨7, 40, 20, 33, 56, 36, 48, 48, true⟩⟩,
  .single ⟨0x60e3eed0, 68, 78, ⟨7, 40, 20, 38, 68, 36, 48, 48, true⟩⟩,
  .single ⟨0x39549086, 56, 28, ⟨7, 42, 10, 35, 56, 38, 53, 53, true⟩⟩,
  .single ⟨0xe52a3de3, 68, 29, ⟨7, 42, 10, 40, 68, 38, 53, 53, true⟩⟩,
  .single ⟨0xf7b701b2, 56, 30, ⟨7, 42, 26, 34, 56, 37, 12, 12, true⟩⟩,
  .single ⟨0x959d58b7, 68, 31, ⟨7, 42, 26, 39, 68, 37, 12, 12, true⟩⟩,
  .single ⟨0x78abbddc, 150, 14, ⟨8, 37, 24, 46, 150, 33, 4, 4, true⟩⟩,
  .single ⟨0x6b645874, 153, 14, ⟨8, 37, 24, 47, 153, 33, 4, 4, true⟩⟩,
  .single ⟨0x3a209da2, 50, 59, ⟨9, 49, 5, 32, 49, 40, 34, 32, false⟩⟩]
-- END DATA

set_option maxRecDepth 30000
set_option maxHeartbeats 8000000

theorem counts :
    (panel sample).length = 140 ∧ (panel sample).countP agrees = 81 ∧
    (panel sample).countP (fun x => x.key.inside) = 136 := by decide +kernel

/-- The key includes both the recorded destination and the complete words
found at its numbered path inside the source quotation. -/
theorem numbers : sharp Passage.key (panel sample) 37 := by
  apply certify
  · decide +kernel
  · decide +kernel
  · decide +kernel

/-- Even with the entire marked unit, including the position of the mark. -/
theorem with_words : sharp extended (panel sample) 31 := by
  rw [← unchanged sample]
  apply certify
  · decide +kernel
  · decide +kernel
  · decide +kernel

end Lexfold.Quotation
