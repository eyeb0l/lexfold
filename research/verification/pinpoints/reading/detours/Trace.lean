import Detours

open Lexfold.Detours

/-- Print the two edge indicators in numeric order, including the diagonal. -/
def main : IO Unit := do
  for x in List.finRange 61 do
    for y in List.finRange 61 do
      letI : Decidable (original x y) := by unfold original; infer_instance
      letI : Decidable (retained x y) := by unfold retained original; infer_instance
      IO.println s!"{x.val},{y.val},{decide (original x y)},{decide (retained x y)}"
