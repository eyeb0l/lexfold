import Fractions

open Lexfold.Fractions

-- Synthetic rows only. Each digit records one of three readings and one
-- of three search outcomes (neither, wider only, both). Repetition is allowed.
private def row (d : Nat) : Judgment :=
  ⟨d % 3, if d < 3 then some false else if d < 6 then some true else none⟩

private def narrow (x : Judgment) : Bool := x.key == 2
private def wide (x : Judgment) : Bool := x.key != 0

private def trials : Nat → List (List Nat)
  | 0 => [[]]
  | n + 1 =>
    let tails := trials n
    (List.range 9).flatMap (fun d => tails.map (d :: ·))

private def report (c : Cells) : String :=
  let counts := s!"{c.h},{c.m},{c.u},{c.v}"
  if c.possible = 0 then counts ++ " -"
  else counts ++ s!" {c.lower.1}/{c.lower.2} {c.upper.1}/{c.upper.2}"

def main : IO Unit := do
  for n in [0:5] do
    for ds in trials n do
      let xs := ds.map row
      let tag := String.join (ds.map toString)
      let results := [narrow, wide, extra narrow wide].map (fun s => report (cells xs s))
      IO.println (String.intercalate " | " (tag :: results))
