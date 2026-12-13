import Scope

open Lexfold.Scope

def main : IO Unit := do
  for d in observations do
    let row := [d.host, d.start, d.receiver] ++ positions d
    IO.println (String.intercalate " " (row.map toString))
  for p in probes do
    let row := [p.host, p.position, p.linked] ++ destinations p
    IO.println ("M " ++ String.intercalate " " (row.map toString))
