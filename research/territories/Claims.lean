/- Append to Routes.lean. Assignment checks the types of all six public results. -/
open Lexfold
example (q : Country) (vs : List Surface) :
    route q vs = classify (candidates q vs) := correspondence q vs
example (q : Country) (vs : List Surface) (k : String) :
    route q vs = .one k ↔ candidates q vs = [k] := only q vs k
example (q : Country) (vs : List Surface) :
    route q vs = .none ↔ candidates q vs = [] := missing q vs
example (q : Country) (vs : List Surface) :
    route q vs = .several ↔ 2 ≤ (candidates q vs).length := conflict q vs
example (q : Country) (vs more : List Surface) (h : route q vs = .several) :
    route q (vs ++ more) = .several := stillConflict q vs more h
example (q : Country) (a b : Surface) (vs : List Surface)
    (ha : q ∈ a.countries) (hb : q ∈ b.countries) :
    route q (a :: b :: vs) = .several := duplicate q a b vs ha hb
