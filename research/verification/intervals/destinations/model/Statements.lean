import Destinations

open Lexfold.Destinations
variable {H I C A : Type}

-- Spell out the observations and checks independently.
private def complete (f : H → I) (t : H → H × I) :=
  (∀ ⦃x y⦄, t x = t y → x = y) ∧
  ∀ h i, (∃ x, t x = (h, i)) ↔ i = f h

private def valid (f : H → I) (m : H → C) (k : H → Prop) (t : H → H × I) :=
  complete f t ∧ (∀ x, m (t x).1 = m x) ∧ (∀ x, k x → (t x).1 = x)

private def observations (f : H → I) (m : H → C) (k : H → Prop) (t : H → H × I) :=
  (Function.Injective t, fun h i => ∃ x, t x = (h, i), fun x => (t x).2 = f (t x).1,
    fun x => m (t x).1, fun x : {z // k z} => t x.val)

example : ∀ (f : H → I) (t : H → H × I), complete f t ↔
    ∃ p : H → H, Function.Injective p ∧ Function.Surjective p ∧
      ∀ x, t x = (p x, f (p x)) := inventory_iff

example : ∀ (f : H → I) (t : H → H × I), complete f t → ∀ x,
    (t x = (x, f x) ↔ (t x).1 = x) ∧
    (Function.Injective f → (t x = (x, f x) ↔ (t x).2 = f x)) := endpoint_checks

example : ∀ (f : H → I) (m : H → C) (k : H → Prop) (t : H → H × I),
    observations f m k t = observations f m k (fun x => (x, f x)) ↔ valid f m k t := report_iff

example : ∀ (f : H → I) (m : H → C) (k : H → Prop) (x y : H),
    (∃ t, valid f m k t ∧ t x = (y, f y)) ↔
      x = y ∨ (¬k x ∧ ¬k y ∧ m x = m y) := possible_pair

example : ∀ (f : H → I) (m : H → C) (k : H → Prop) (q : H × I → A) (x : H),
    (∀ t, valid f m k t → q (t x) = q (x, f x)) ↔
      ∀ y, ¬k x → ¬k y → m x = m y → q (y, f y) = q (x, f x) := answer_iff

example : ∀ (f : H → I) (m : H → C) (k : H → Prop),
    (∀ t, valid f m k t → t = fun x => (x, f x)) ↔
      ∀ x y, ¬k x → ¬k y → m x = m y → x = y := identified_iff

example : ∀ (f : H → I) (m : H → C) (k : H → Prop) (q : H × I → A) (x y : H),
    ¬k x → ¬k y → m x = m y → q (x, f x) ≠ q (y, f y) →
    ∀ predict : (Prop × (H → I → Prop) × (H → Prop) × (H → C) × ({z // k z} → H × I)) → A,
      ∃ t, valid f m k t ∧ predict (observations f m k t) ≠ q (t x) := no_decoder

-- Use numeric positions independently of the letter abbreviations.
example : page 0 = ⟨2, (0, 0), (0, 0)⟩ ∧ page 1 = ⟨3, (1, 1), (2, 2)⟩ ∧
    page 2 = ⟨6, (2, 2), (1, 1)⟩ ∧ page 3 = ⟨8, (3, 3), (3, 3)⟩ := recorded_rows

example : (∀ x, paragraph x = (x, .«an amount in respect of»)) ∧
    (∀ x, (page x).written = (x, x) ∧ (paragraph (page x).written.2).1 = x) := written_route

example : ∀ x, (paragraph (page x).paths.2).1 = (page x).paths.1 ∧
    ((page x).paths.1 ≠ x ↔ x = 1 ∨ x = 2) ∧
    ((page x).paths.2 ≠ (page x).written.2 ↔ x = 1 ∨ x = 2) := exchanged

example : ∀ k : Letter → Prop,
    observations id (fun x => (paragraph x).2) k (fun x => (page x).paths) =
    observations id (fun x => (paragraph x).2) k (fun x => (page x).written) ↔
      ¬k 1 ∧ ¬k 2 := missed_iff

example : ∀ q : Letter × Letter → A,
    (∀ t, observations id (fun x => (paragraph x).2) (fun x => x = 0 ∨ x = 3) t =
      observations id (fun x => (paragraph x).2) (fun x => x = 0 ∨ x = 3)
        (fun x => (page x).written) →
      q (t 1) = q (page 1).written) ↔ q (2, 2) = q (1, 1) := middle_question
