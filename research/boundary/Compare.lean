import Boundary

/- Enumerate finite records in Lean. The Python comparison uses a separate
   enumeration of all completions of each record and evaluates A and B directly. -/
open Lexfold.Boundary

def marks : Nat → List (List Mark)
  | 0 => [[]]
  | n + 1 =>
    let rest := marks n
    [Mark.yes, Mark.no, Mark.unknown].flatMap fun m => rest.map (m :: ·)

def name : Mark → String
  | .yes => "Y"
  | .no => "N"
  | .unknown => "?"

def subsets {α} : List α → List (List α)
  | [] => [[]]
  | x :: xs =>
    let rest := subsets xs
    rest ++ rest.map (x :: ·)

def key (s : List Nat) := String.intercalate "." (s.map toString)

def rows (family : String) (n : Nat) (last : List Nat) (others : List (List Nat)) :
    IO Unit := do
  let tag := s!"{family},{key last},{String.intercalate "/" (others.map key)},"
  for ms in marks n do
    let r := outcomes last others fun i => ms[i]?.getD .unknown
    let answer := r.neither.toNat + 2 * r.split.toNat + 4 * r.both.toNat
    IO.println s!"{tag}{String.join (ms.map name)},{answer}"

def main : IO Unit := do
  for n in [1:8] do
    for k in [1:n+1] do
      let earlier := (List.range (n-k)).map fun start => List.range' start k
      rows "segments" n (List.range' (n-k) k) earlier
  let nonempty := (subsets [0,1,2]).filter (!·.isEmpty)
  for last in nonempty do
    for others in subsets (nonempty.erase last) do
      rows "families" 3 last others
  rows "blocks" 3 [1,2] [[0,1],[0,1,2]]
  rows "duplicate" 3 [2,1,2] [[1,0],[1,0],[2,1]]
  rows "empty" 3 [] [[0,1],[2]]
  rows "contained" 3 [0,1] [[],[0,1,2]]
