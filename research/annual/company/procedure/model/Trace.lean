/-
Replay ordered calendars or test an arbitrary triple directly.
The latter format includes counterfactual observations with no such calendar.
-/
import Filing

open Lexfold.Filing Lexfold.Timing

private def number (s : String) : IO Nat := do
  let some n := s.toNat? | throw (IO.userError "expected natural")
  unless toString n = s do throw (IO.userError "non-canonical number")
  return n

private def bit (b : Bool) : String := if b then "1" else "0"

private def classify (b : Days) : String :=
  let rules : List Rule := [.transition, .filing, .additional, .substitute, .upload]
  let signature := String.join (rules.map fun r => bit (test r b))
  s!"{bit b.last}{bit b.uploaded}{bit b.filed},{signature}"

private def calendar (values : List Nat) : Option String := do
  let [start, last, since, u, filed, event, d] := values | none
  guard (0 < start ∧ start ≤ last ∧ last < u ∧ u ≤ filed ∧ 0 < since)
  let stop ← match event, d with
    | 0, 0 => some Event.none
    | 1, _ => if since < d then some (.expiry d) else none
    | 2, _ => if since < d then some (.supersession d) else none
    | _, _ => none
  let x : Record := ⟨start, last, filed, filed, since, stop, .pre, .interim, true, .«open»⟩
  let r := regime x.claim x.start
  let name := match r with
    | .former => "former"
    | .transition => "transition"
    | .ordinary => "ordinary"
  return s!"{classify (observe x u)},{name},{bit (dateTest r x)},{bit (survives r x)}"

def main : IO Unit := do
  let input ← IO.getStdin
  let output ← IO.getStdout
  repeat
    let line ← input.getLine
    if line.isEmpty then break
    unless line.endsWith "\n" do throw (IO.userError "truncated row")
    match (line.dropEnd 1).toString.splitOn "," with
    | "B" :: [a, b, c] =>
      let [e, u, f] ← [a, b, c].mapM number | throw (IO.userError "expected three bits")
      unless e ≤ 1 ∧ u ≤ 1 ∧ f ≤ 1 do throw (IO.userError "invalid bit")
      output.putStrLn (classify ⟨e == 1, u == 1, f == 1⟩)
    | "C" :: values =>
      let some result := calendar (← values.mapM number) | throw (IO.userError "invalid calendar")
      output.putStrLn result
    | _ => throw (IO.userError "unknown record")
