import Overlap
open Lexfold.Overlap

private def count (text : String) : IO Nat := do
  let some n := text.toNat? | throw (IO.userError "missing count")
  if toString n != text then throw (IO.userError "bad count")
  return n

private def emit (m e l s p x : Nat) : IO Unit := do
  let t := construct m e l s p x
  let matrix := [t.metSelected,t.metPending,t.metOther,t.extSelected,t.extPending,t.extOther,
                 t.lateSelected,t.latePending,t.lateOther]
  IO.println (String.intercalate "," ((x::matrix).map toString))

def main : IO Unit := do
  let input ← IO.getStdin
  repeat
    let line ← input.getLine
    if line.isEmpty then break
    unless line.endsWith "\n" do throw (IO.userError "incomplete input")
    match (line.dropEnd 1).toString.splitOn "," with
    | [a,b,c,d,f] =>
      let m ← count a
      let e ← count b
      let l ← count c
      let s ← count d
      let p ← count f
      if s+p > m+e+l || p > e+l then throw (IO.userError "infeasible counts")
      for x in [lower false e l s p, lower true e l s p, upper m e s] do
        emit m e l s p x
    | _ => throw (IO.userError "wrong input size")
