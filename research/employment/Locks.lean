import Corrections

namespace Lexfold.Corrections

variable {C Y S : Type}

example : Separates pair := pairSeparates
example : ∀ s r, code s r < size s := inRange
example : ∀ s, ∀ i : Fin (size s), code s (readCode i.val) = i.val := allCodes
example : ∀ s r b m, permitted s b m →
    band (readCode (code s r)) b m = band r b m := preserves
example : ∀ s r t, (∀ b m, permitted s b m → band r b m = band t b m) →
    code s r = code s t := unique
example : ∀ s (table : C → Band → Y),
    ∃ store : Facts → Fin (size s), Replays s table store := sufficient
example : ∀ s (table : C → Band → Y), Separates table →
    ∀ store : Facts → S, Replays s table store →
    ∃ f : Fin (size s) → S, ∀ i j, f i = f j → i = j := necessary
example : ∀ s (store : Facts → S), Replays s pair store →
    ∃ f : Fin (size s) → S, ∀ i j, f i = f j → i = j := twoRows

end Lexfold.Corrections
