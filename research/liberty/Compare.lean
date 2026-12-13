import Liberty
open Lexfold.Liberty

private def flag (b : Bool) : String := if b then "1" else "0"

-- The lowest-order bit corresponds to the first field in each structure.
private def row (n : Nat) : File :=
  ⟨n.testBit 0, n.testBit 1, n.testBit 2, n.testBit 3, n.testBit 4, n.testBit 5,
   n.testBit 6, n.testBit 7⟩

private def answers (n : Nat) : Answers :=
  ⟨n.testBit 0, n.testBit 1, n.testBit 2, n.testBit 3, n.testBit 4, n.testBit 5⟩

def main : IO Unit := do
  for n in [:256] do
    let f := row n
    let (r, o) := marks f
    let mut line := s!"{n},{flag r}{flag o},"
    for k in [:64] do
      line := line ++ flag (decide (Fits f (answers k)))
    IO.println line
