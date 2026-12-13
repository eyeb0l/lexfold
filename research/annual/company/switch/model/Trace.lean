/- Private replay of valid non-negative costs on a supplied start day. -/
import Switch

open Lexfold.Switch

private def number (s : String) : IO Nat := do
  let some n := s.toNat? | throw (IO.userError "expected natural")
  unless toString n = s do throw (IO.userError "non-canonical number")
  return n

private def evaluate (values : List Nat) : Option String := do
  let [start, world, europe, uk, now, used] := values | none
  guard (0 < start ∧ europe ≤ world ∧ uk ≤ world ∧ used ≤ now)
  let x : Costs := ⟨world, europe, uk, now, used⟩
  let q := if start < 739581 then uk else europe
  let bases := [current x, step1Only x q, step4Only x, selected x start]
  let fifths := (oldE x :: bases).map toString
  let scaled := bases.map fun b => ((projected b).map toString).getD "-"
  return String.intercalate "," (fifths ++ scaled)

def main : IO Unit := do
  let input ← IO.getStdin
  let output ← IO.getStdout
  repeat
    let line ← input.getLine
    if line.isEmpty then break
    unless line.endsWith "\n" do throw (IO.userError "truncated row")
    let fields := (line.dropEnd 1).toString.splitOn ","
    let some result := evaluate (← fields.mapM number) | throw (IO.userError "invalid row")
    output.putStrLn result
