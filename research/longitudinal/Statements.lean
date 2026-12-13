import Overlap

namespace Lexfold.Overlap

example : ∀ t c m e l s p x, Fits t c m e l s p x →
    lower c e l s p ≤ x ∧ x ≤ upper m e s :=
  necessary

example : ∀ c m e l s p x, s+p ≤ m+e+l → lower c e l s p ≤ x →
    x ≤ upper m e s → Fits (construct m e l s p x) c m e l s p x :=
  attainable

example : ∀ c m e l s p x, s+p ≤ m+e+l →
    ((∃ t, Fits t c m e l s p x) ↔ lower c e l s p ≤ x ∧ x ≤ upper m e s) :=
  exact_range

example : ∀ c m e l s p, s+p ≤ m+e+l → (c = true → p ≤ e+l) →
    lower c e l s p ≤ upper m e s :=
  nonempty

example : ∀ t c m e l s p x, Fits t c m e l s p x →
    p - l ≤ t.metPending + t.extPending :=
  pending_in_time

example : ∀ c m e l s p a b d f g,
    lower c (e+b) (l+d) (s+f) (p+g) ≤ lower c e l s p + lower c b d f g ∧
    upper m e s + upper a b f ≤ upper (m+a) (e+b) (s+f) :=
  split

example : ∀ e l s p, lower false e l s p ≤ lower true e l s p :=
  stricter

example : (∃ t, Fits t true 2 1 1 2 1 1) ∧ (∃ t, Fits t true 2 1 1 2 1 2) :=
  not_identified

end Lexfold.Overlap
