/- Compare a representative of each group of equal observations. -/
import Inputs

open Lexfold.Switch Lexfold.Inputs

private def number (s : String) : IO Nat := do
  let some n := s.toNat? | throw (IO.userError "expected natural")
  unless toString n = s do throw (IO.userError "non-canonical number")
  return n

private def check (fields : List Nat) : Option String := do
  let [a,b,c,w,r,u,n,v] := fields | none
  guard (a ≤ 1 ∧ b ≤ 1 ∧ c ≤ 1 ∧ r ≤ w ∧ u ≤ w ∧ v ≤ n ∧ (c = 1 → u ≤ r))
  let p : View := ⟨a == 1,b == 1,c == 1⟩
  let x : Costs := ⟨w,r,u,n,v⟩
  let answers : List Int := [oldE x, before x, after x, low p x, high p x, lower p x, upper p x]
  return String.intercalate "," (answers.map toString)

def main : IO Unit := do
  let input ← IO.getStdin
  let output ← IO.getStdout
  repeat
    let line ← input.getLine
    if line.isEmpty then break
    unless line.endsWith "\n" do throw (IO.userError "truncated row")
    let fields := (line.dropEnd 1).toString.splitOn ","
    let some result := check (← fields.mapM number) | throw (IO.userError "invalid row")
    output.putStrLn result
