import Observed

open Lexfold.Timeline

private def dates (x : Decision) := s!"{x.key},{x.first},{x.last},{x.handed}"

def main : IO Unit := do
  for p in observed do
    let delay := (p.cited.handed : Int) - p.citing.last
    let lead := (p.citing.handed : Int) - p.cited.handed
    IO.println (s!"{dates p.citing},{dates p.cited},{p.mentions},{p.updateOnly}," ++
      s!"{strict p},{inclusive p},{after p},{unheard p},{delay},{lead}")
