import Pairs

open Lexfold.Reports

def parse (line : String) : IO Fact := do
  match line.splitOn "\t" with
  | [a, b, c, d, e] => return ⟨a,b,c,d,e⟩
  | _ => throw (IO.userError "Expected five fields")

def group (back : Bool) (rows : List Fact) : List (List Fact) :=
  let sorted := rows.mergeSort (fun a b =>
    let x := key back a
    let y := key back b
    if x.1 == y.1 then compare x.2 y.2 != .gt else compare x.1 y.1 != .gt)
  sorted.foldr (fun r groups =>
    match groups with
    | (x :: tail) :: rest =>
      if key back r == key back x then (r :: x :: tail) :: rest else [r] :: groups
    | _ => [r] :: groups) []

def yn (value : Bool) : String := if value then "1" else "0"

def record (back : Bool) (rows : List Fact) : IO Unit := do
  let head := (if back then "R:" else "F:") ++ String.intercalate "," (rows.map (·.site))
  IO.println (head ++ ":" ++ yn (flag back rows))
  if flag back rows then return
  let change := fun selected => yn (flag back (rows.map (edit back selected "99999")))
  for x in rows do
    IO.println ("S:" ++ x.site ++ ":" ++ change (fun z => z.site == x.site))
  for name in (rows.map (·.owner)).eraseDups do
    IO.println ("J:" ++ name ++ ":" ++ change (fun z => z.owner == name))
  IO.println ("A:" ++ change (fun _ => true))

def options : Packing → List (List String)
  | [] => [[]]
  | (x,y) :: tail =>
    let rest := options tail
    rest.map (x.site :: ·) ++ rest.map (y.site :: ·)

def main (args : List String) : IO Unit := do
  let [input] := args | throw (IO.userError "Supply one input file")
  let lines := (← IO.FS.readFile input).trimAscii.toString.splitOn "\n"
  let rows ← lines.mapM parse
  let placed := ends witness
  let unrepeated := rows.filter (fun z => !placed.contains z)
  if rows.length != 1490 || placed.eraseDups.length != placed.length ||
      (rows.map (·.site)).eraseDups.length != rows.length ||
      !placed.all (rows.contains ·) || !pressure.all (fun p => unrepeated.contains p.2) then
    throw (IO.userError "Witnesses do not fit the table")
  let mut disputed := []
  for back in [false,true] do
    for g in group back rows do
      record back g
      if flag back g then disputed := g ++ disputed
  for removed in options witness do
    let remaining := disputed.eraseDups.filter (fun r => !removed.contains r.site)
    let okay := !(flag false remaining || flag true remaining)
    IO.println ("C:" ++ String.intercalate "," removed ++ ":" ++ yn okay)
