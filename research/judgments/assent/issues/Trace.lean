import Assent

open Lexfold.Assent

def render : Answer → String
  | .yes => "yes"
  | .no => "no"
  | .qualified => "qualified"
  | .inferred => "inferred"
  | .reserved => "reserved"
  | .silent => "silent"

def result : Result → String
  | .enforcement => "enforcement"
  | .remedy => "remedy"
  | .neither => "neither"

def line (answers : List Answer) : String :=
  String.intercalate " " (answers.map render)

def main : IO Unit := do
  for r in issues do
    IO.println (line (writers r) ++ "|" ++ line (panel r))
  for w in worlds do
    IO.println (line (complete w) ++ "|" ++ result (majority (complete w)))
  IO.println (line (panel lostCondition) ++ "|" ++ result (majority (panel lostCondition)))
  IO.println (line ((panel profitShare).map includeInference))
  for b in [false, true] do
    for r in [false, true] do
      IO.println (line (applications b r))
