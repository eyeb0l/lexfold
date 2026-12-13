import Contribution

open Lexfold.Contribution

private def examples : List (String × Bool × List Event) :=
  [("offer-only", false, [.offer 1]),
   ("agreement-only", true, [.offer 1, .agreement 3]),
   ("admitted", true, [.agreement 3, .payment 7]),
   ("reserved", false, [.agreement 3, .payment 7]),
   ("same-day", false, [.payment 3, .agreement 3]),
   ("payment-only", true, [.payment 3]),
   ("payment-delayed", true, [.payment 7]),
   ("payment-first", true, [.payment 3, .agreement 7]),
   ("later-note", false, [.note 9, .payment 7, .agreement 3]),
   ("repeated-records", false, [.payment 7, .agreement 3, .offer 1, .payment 7, .agreement 3])]

private def encode : Event → String
  | .agreement d => s!"a{d}"
  | .payment d => s!"p{d}"
  | .offer d => s!"o{d}"
  | .note d => s!"n{d}"

private def date (day : Option Nat) := (day.map toString).getD "-"

private def traceRow (label : String) (b : Bool) (xs : List Event) : IO Unit := do
  let (original, agreed, paid, first) := readings b xs
  IO.println (String.intercalate "|" [label, toString b, String.intercalate "," (xs.map encode),
    date original, date agreed, date paid, date first])

private def alphabet : List Event :=
  [0, 1, 2].flatMap fun d => [.agreement d, .payment d, .offer d, .note d]

private def histories : Nat → List (List Event)
  | 0 => [[]]
  | n + 1 =>
    let tails := histories n
    alphabet.flatMap fun event => tails.map (event :: ·)

-- Check the records directly, independently of the extraction in Contribution.
private def consistent (xs : List Event) : Bool :=
  xs.all fun
    | .payment p => xs.all fun
        | .payment q => p == q
        | _ => true
    | _ => true

def main : IO Unit := do
  for (label, b, xs) in examples do
    traceRow label b xs
  for n in [0:5] do
    for xs in histories n do
      if consistent xs then
        for b in [false, true] do
          traceRow "grid" b xs
