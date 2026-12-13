import Opening

open Lexfold.Fractions Lexfold.Opening

private def answer : Answer → String
  | .yes => "yes"
  | .unresolved => "open"
  | .noneFound => "none"

private def family : Family → String
  | .depart => "depart"
  | .disapprove => "disapprove"
  | .follow => "follow"
  | .overrule => "overrule"
  | .wrong => "wrong"

private def status : Option Bool → String
  | none => "?"
  | some true => "+"
  | some false => "-"

private def describe (r : Row) : String :=
  let x := entry r
  String.intercalate "|" [s!"{r.year}-{r.number}", answer r.web, answer r.paper,
    String.intercalate "," (r.families.map family), toString x.key, status x.reading,
    toString (narrow x), toString (wide x)]

-- Choices are recursive, with exclusions before inclusions at each free row.
private def choices : List Judgment → List (List Judgment)
  | [] => [[]]
  | x :: xs =>
    let tail := choices xs
    match x.reading with
    | some true => tail.map (x :: ·)
    | some false => tail
    | none => tail ++ tail.map (x :: ·)

private def bounds (c : Cells) : String :=
  s!"{c.lower.1}/{c.lower.2} {c.upper.1}/{c.upper.2}"

private def period (label : String) (rows : List Row) : IO Unit := do
  let xs := rows.map entry
  let opened := s!"{xs.length} {xs.countP narrow} {xs.countP wide}"
  let ranges := [narrow, wide, extra narrow wide].map (fun s => bounds (cells xs s))
  IO.println (String.intercalate "|" (label :: opened :: ranges))
  for ys in choices xs do
    let free := ys.filterMap fun y => if y.reading.isNone then some (toString y.key) else none
    let totals := s!"{ys.countP narrow} {ys.countP wide} {ys.length}"
    IO.println (String.intercalate "," free ++ "|" ++ totals)

def main : IO Unit := do
  for r in rowsAll do
    IO.println (describe r)
  period "2025" rows2025
  period "2024" rows2024
  period "2026" rows2026
  period "all" rowsAll
