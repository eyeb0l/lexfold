import Entries

/- A small, deterministic run for comparison with the date-based interpreter.
The program labels every row so reordering cannot conceal a missing case. -/
open Lexfold

def hearings : List Nat := [20201130, 20201201, 20201202, 20250101]
def convictions : List (Option Nat) :=
  [none, some 19900209, some 20201130, some 20201201, some 20201202,
   some 20240229, some 20250101, some 20250102]
def days : List Nat :=
  [20190628, 20200229, 20200413, 20200414, 20201201, 20220615, 20220616, 20250101]

def occasion : Entry.Occasion → String
  | .offence => "offence"
  | .sentence => "sentence"

def label : Entry.Result → String
  | .beforeModel => "outside"
  | .missing => "unknown"
  | .impossible => "inconsistent"
  | .preserved act => "saved-" ++ occasion act
  | .notExcluded => "no-exclusion"

def groupRow (x : Nat) (xs : List Nat) : IO Unit := do
  let key := String.intercalate "/" ((x :: xs).map toString)
  IO.println s!"group,{key},{Charge.reading x xs},{Charge.earliest x xs}"

def main : IO Unit := do
  for h in hearings do
    for d in convictions do
      for a in [Entry.Occasion.offence, .sentence] do
        for b in [false, true] do
          let original := label (Entry.source h d a b)
          let proposed := label (Entry.draft h d a)
          IO.println s!"entry,{h},{d.getD 0},{occasion a},{b},{original},{proposed}"
  for x in days do
    groupRow x []
    for y in days do
      groupRow x [y]
    for y in days do
      for z in days do
        groupRow x [y,z]
