/- See interchange.md for the private, canonical rows used in the comparison. -/
import Dates

open Lexfold.Departure

private def number (s : String) : IO Nat := do
  let some n := s.toNat? | throw (IO.userError "expected natural")
  unless toString n = s do throw (IO.userError "non-canonical number")
  return n

private def check (tag : String) (fields : List Nat) : Option (List Nat) := do
  match tag, fields with
  | "T", [p,u,c,n] =>
    guard (0 < p ∧ p ≤ u ∧ 0 < c ∧ u ≤ p + n)
    let t : Events := ⟨p,u⟩
    let mix := readDates c t (.country,.prison)
    let swap := readDates c t (.prison,.country)
    return [swap.1, mix.1, mix.2, swap.2, missingExit p c n, missingPrison u c n].map Bool.toNat
  | "C", [p,a,r,e] =>
    guard (0 < p ∧ p < a ∧ p < r ∧ a < e ∧ r ≤ e)
    let x : Calendar := ⟨p,a,r,e⟩
    return [balance x, delay x, candidate x, (capped x).1, (deferred x).1, (deferred x).2]
  | _, _ => none

def main : IO Unit := do
  let input ← IO.getStdin
  let output ← IO.getStdout
  let mut count := 0
  repeat
    let line ← input.getLine
    if line.isEmpty then break
    unless line.endsWith "\n" do throw (IO.userError "truncated row")
    let tag :: fields := (line.dropEnd 1).toString.splitOn "," | throw (IO.userError "empty row")
    let some result := check tag (← fields.mapM number) | throw (IO.userError "invalid row")
    output.putStrLn (String.intercalate "," (result.map toString))
    count := count + 1
  if count = 0 then throw (IO.userError "empty file")
