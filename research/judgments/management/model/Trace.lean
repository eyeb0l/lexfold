import Membership
open Lexfold.Membership

-- Include semantically impossible buildings in the mechanical comparison.
def main : IO Unit := do
  for f in [0:61] do
    for q in [0:f+1] do
      for m in [0:q+1] do
        IO.println (String.intercalate "|" [toString f, toString q, toString m,
          toString (decide (premises f q)), toString (decide (membership f q m)),
          toString (decide (enough f m)), toString (decide (shorthand q m)),
          toString (decide (byFlats f m)), toString (minimum f)])
