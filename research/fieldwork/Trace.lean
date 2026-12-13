import Envelope

open Lexfold.Pilot

def wordsOfLength : Nat → List Reader
  | 0 => [[]]
  | n + 1 => [Mark.M, .U, .O, .C].flatMap fun head =>
             (wordsOfLength n).map fun tail => head :: tail

def letter : Mark → Char
  | .M => 'M'
  | .U => 'U'
  | .O => 'O'
  | .C => 'C'

def main : IO Unit := do
  for r in wordsOfLength 6 do
    IO.println s!"{String.ofList (r.map letter)} {observed r} {uncertain r}"
