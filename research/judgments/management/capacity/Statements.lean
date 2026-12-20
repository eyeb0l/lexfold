import Capacity
open Lexfold.Capacity

-- The statements specify the claim over all block sizes and all hole lists.
example : ∀ (a : Answers) (us : List Nat) (v : Bool) (i : Nat),
    i ∉ us → fill a us v i = a i := completion

example : ∀ (b : Block) (x y : Answers),
    (∀ i, x i = true → y i = true) → score b x ≤ score b y := increasing

example : ∀ (b : Block) (a : Answers) (us : List Nat) (n : Nat),
    (∃ x, Fits a us x ∧ score b x = n) →
      score b (fill a us false) ≤ n ∧ n ≤ score b (fill a us true) := extremes

example : ∀ (b : Block) (a : Answers) (i n : Nat),
    (∃ x, Fits a [i] x ∧ score b x = n) ↔
      n = score b (fill a [i] false) ∨ n = score b (fill a [i] true) := one_answer

example : ∀ (b : Block) (x y : Answers) (i : Nat),
    (∀ j, j ≠ i → x j = y j) → score b y ≤ score b x + reach b i := one_step

example : ∀ (b : Block) (a : Answers) (us : List Nat) (t : Nat),
    score b (fill a us false) < t → t ≤ score b (fill a us true) →
    ∃ i ∈ us, ∃ x y, Fits a us x ∧ Fits a us y ∧
      (∀ j, j ≠ i → x j = y j) ∧ score b x < t ∧ t ≤ score b y := crossing

example : ∀ (b : Block) (a : Answers) (us : List Nat) (l u : Nat),
    Possible b a us l → Possible b a us u → l < u →
    (∀ n, l < n → n < u → ¬ Possible b a us n) →
    ∃ i ∈ us, u ≤ l + reach b i := gap

example : ∀ (b : Block) (a : Answers) (us : List Nat) (n : Nat),
    (∀ i ∈ us, reach b i ≤ 1) →
    (Possible b a us n ↔ score b (fill a us false) ≤ n ∧ n ≤ score b (fill a us true)) := no_holes

example : ∀ (b : Block) (a : Answers) (us s : List Nat) (t : Nat),
    (∀ x, Fits a us x → (∀ i, i ∈ us → i ∈ s → x i = true) → t ≤ score b x) ↔
      t ≤ score b (trial a us s true) := sufficient

example : ∀ (b : Block) (a : Answers) (us s : List Nat) (t : Nat),
    (∀ x, Fits a us x → (∀ i, i ∈ us → i ∈ s → x i = false) → score b x < t) ↔
      score b (trial a us s false) < t := blocking

example : ∀ (a b empty : Nat), 2 < a + b →
    (((a + b = 2 ∧ a = 2) ∨ (a + b ≠ 2 ∧ a + b + empty ≤ 2 * a)) ↔ b + empty ≤ a) := two_groups
