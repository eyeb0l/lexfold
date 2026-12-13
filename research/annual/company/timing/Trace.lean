/- Private replay format. The calendar and case restrictions live in Python. -/
import Timing

open Lexfold.Timing

private def natural (s : String) : IO Nat := do
  let some n := s.toNat? | throw (IO.userError "expected natural")
  unless toString n = s do throw (IO.userError "non-canonical number")
  return n

private def row (values : List Nat) : Option Record := do
  let [start,last,filed,claim,since,event,onDay,direction,phase,form,carried,linked] := values
    | none
  let endEvent ← match event, onDay, direction with
    | 0, 0, 0 => some Event.none
    | 1, d+1, 0 => some (.expiry (d+1))
    | 2, d+1, 0 => some (.supersession (d+1))
    | 3, d+1, 0 => some (.revocation (d+1) false)
    | 3, d+1, 1 => some (.revocation (d+1) true)
    | _, _, _ => none
  let stage ← [Phase.pre,.completed,.abandoned][phase]?
  let kind ← [Form.interim,.final][form]?
  let attached ← [false,true][carried]?
  let review ← [Status.failed,.«open»,.met][linked]?
  return ⟨start,last,filed,claim,since,endEvent,stage,kind,attached,review⟩

private def classify (x : Record) : String :=
  let r := regime x.claim x.start
  let name := match r with
    | .former => "former"
    | .transition => "transition"
    | .ordinary => "ordinary"
  let status := match result r x with
    | .met => "met"
    | .«open» => "open"
    | .failed => "failed"
  s!"{name},{hadEffect x x.last},{hadEffect x x.filed},{dateTest r x}," ++
    s!"{provisional r x},{loss6 r x},{survives r x},{status}"

def main : IO Unit := do
  let input ← IO.getStdin
  let output ← IO.getStdout
  repeat
    let line ← input.getLine
    if line.isEmpty then break
    unless line.endsWith "\n" do throw (IO.userError "truncated row")
    match (line.dropEnd 1).toString.splitOn "," with
    | "S" :: claim :: start :: values =>
      let c ← natural claim
      let s ← natural start
      let some x := row (← values.mapM natural) | throw (IO.userError "invalid later row")
      output.putStrLn s!"{completionLimb x c x.start},{completionLimb x c s}"
    | values =>
      let some record := row (← values.mapM natural) | throw (IO.userError "invalid row")
      output.putStrLn (classify record)
