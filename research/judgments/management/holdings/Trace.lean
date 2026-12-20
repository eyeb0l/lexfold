import Holdings
open Lexfold.Membership Lexfold.Holdings

-- Each digit assigns one of three people to a flat. 0 means no interest,
-- 1 a qualifying holder without membership, 2 an established member.
def decode (code : Nat) : Flat := (List.range 3).filterMap fun p =>
  match code / 3 ^ p % 3 with
  | 0 => none
  | 1 => some (p, false)
  | _ => some (p, true)

def traceBlocks (codes : List Nat) (start : Nat) : Nat → IO Unit
  | 0 => do
    let b := codes.map decode
    IO.println (String.intercalate "|" [
      String.intercalate "," (codes.map toString),
      toString (tally present b), toString (tally represented b),
      toString (people (entries b)), toString (repeats (entries b)),
      toString (tally additional b), toString (tally partialOnly b),
      toString (decide (premises b.length (tally present b))),
      toString (decide (supported b)),
      toString (decide (enough b.length (tally represented b)))])
  | n+1 => do
    for i in [start:27] do
      traceBlocks (codes ++ [i]) i n

def main : IO Unit := do
  for n in [1:5] do traceBlocks [] 0 n
