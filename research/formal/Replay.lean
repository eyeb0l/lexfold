/-
A line protocol for replaying Python's input grid against Lean's definitions.
Rows contain non-negative decimal pence or one-based days, never floats.
The protocol is solely for the cross-check. It is not a legal intake form.
-/
import Rules
open Lexfold

private def natural (s : String) : IO Nat := do
  let some n := s.toNat? | throw (IO.userError "expected decimal natural number")
  if toString n != s then throw (IO.userError "non-canonical number")
  return n

private def evaluate (line : String) : IO String := do
  match line.splitOn "," with
  | ["T", assessed, deducted] =>
    let a ← natural assessed
    let d ← natural deducted
    return s!"{Tax.source a d},{Tax.draft a d},{Tax.excludeEquality a d},{Tax.grossTest a d},{Tax.stage13 (a - d) a},{Tax.worksheetLabel (a - d) a}"
  | ["R", limit, request, receipt] =>
    let l ← natural limit
    let q ← natural request
    let t ← if receipt == "-" then pure none else some <$> natural receipt
    match Repair.check l q t with
    | .outside => return "outside"
    | .pending => return "pending"
    | .deadline day =>
      let some r := t | throw (IO.userError "no receipt for deadline")
      return s!"{Repair.source l q r},{day}"
  | _ => throw (IO.userError "unrecognised row")

def main : IO Unit := do
  let input ← IO.getStdin
  let output ← IO.getStdout
  repeat
    let line ← input.getLine
    if line.isEmpty then break
    unless line.endsWith "\n" do throw (IO.userError "truncated row")
    output.putStrLn (← evaluate (line.dropEnd 1).toString)
