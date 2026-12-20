import Capacity
open Lexfold.Capacity

-- A separate transcription. Position i is bit i of the answer mask.
-- The names come first, then any scope questions in lease order per holder.
def examples : List (String × Nat × Block) :=
  [("leases", 6, [[0,4], [0,5], [1,2], [3], []]),
   ("demise", 4, [[0], [0], [1,2], [3], []]),
   ("jointdemise", 6, [[0,1,4], [0,1,5], [2], [3], []]),
   ("short", 2, [[0], [0], [0], [1], []]),
   ("long", 3, [[0], [0], [1], [2], []]),
   ("pair", 8, [[0,1,4,6], [0,1,5,7], [2], [3], []]),
   ("overlap", 7, [[0,1,5], [0,2,6], [3], [4], []]),
   ("solo", 6, [[0,4], [0,2,5], [1], [3], []]),
   ("company", 3, [[0], [0], [1], [2], []]),
   ("two", 3, [[0,1], [2]]),
   ("three", 3, [[0,1], [2], []]),
   ("station", 3, [[0], [0], [1,2]]),
   ("portfolios", 2, [[0], [0], [0], [1]]),
   ("fairfield", 1, List.replicate 12 [0]),
   ("building", 2, [[0], [0], [1], [], []])]

def main : IO Unit := do
  for (name, width, b) in examples do
    IO.println (name ++ "|" ++ String.intercalate "," ((List.range width).map fun i => toString (reach b i)))
    for mask in [0:2^width] do
      let a := fun i => mask.testBit i
      IO.println (toString mask ++ "|" ++ toString (score b a) ++ "|" ++
        String.join (b.map fun row => toString (point a row)))
