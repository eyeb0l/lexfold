/- One row is a count of new periods, the two old amounts, then one
   triple (world, UK, 0 or 1 for a claim) for each new period. -/
import Carry

open Lexfold.Carry

private def number (s : String) : IO Nat := do
  let some n := s.toNat? | throw (IO.userError "expected natural")
  unless toString n = s do throw (IO.userError "non-canonical number")
  return n

private def entries : List Nat → Option (List Entry × Spend)
  | [w,u,1] => do
      guard (u ≤ w)
      return ([], ⟨w,u⟩)
  | w :: u :: claimed :: rest => do
      guard (u ≤ w ∧ claimed ≤ 1)
      let (xs,z) ← entries rest
      return (⟨⟨w,u⟩,claimed == 1⟩ :: xs,z)
  | _ => none

private def run (fields : List Nat) : Option String := do
  let n :: w :: e :: input := fields | none
  guard (e ≤ w ∧ input.length = 3 * n)
  let (xs,z) ← entries input
  let o : Spend := ⟨w,e⟩
  let result := [total o, lastTotal o z (xs.map Entry.costs), claims o z (total o) xs,
                 lapse o z xs, adjacent o z xs, skipped o xs]
  let extra := match xs with
    | [p] =>
        let a := p.costs
        [total (add o a), carry o a z, restart o a z, total (add a z)]
    | _ => []
  return String.intercalate "," ((result ++ extra).map toString)

def main : IO Unit := do
  let input ← IO.getStdin
  let output ← IO.getStdout
  repeat
    let line ← input.getLine
    if line.isEmpty then break
    unless line.endsWith "\n" do throw (IO.userError "truncated row")
    let fields := (line.dropEnd 1).toString.splitOn ","
    let some result := run (← fields.mapM number) | throw (IO.userError "invalid row")
    output.putStrLn result
