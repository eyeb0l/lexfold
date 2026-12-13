import Language

/- Produce a line for each judgment, feature and resolution, then a separate
   total from the functions used in the proofs. No labels enter the key. -/
open Lexfold.Language

def csv (xs : List Nat) := String.intercalate "," (xs.map toString)

def main : IO Unit := do
  for (a, b) in [(false, false), (true, false), (false, true), (true, true)] do
    let vote := resolve a b
    for (v, i) in views.zipIdx do
      let key := project v
      let group := s!"{a.toNat}{b.toNat}/{i}"
      let pick := review sample key vote
      let best := majority sample key vote
      for row in sample do
        let k := key row
        let year := row.year
        let novel := !(sample.any fun r => r.year != year && key r == k)
        let reuse := transfer sample key vote row
        let numbers := [yes sample key vote k, no sample key vote k]
        let bits := [vote row, best k, pick k, reuse, reuse || novel]
        IO.println s!"{group}/{year}-{row.number} {csv k} {csv numbers} {csv (bits.map Bool.toNat)}"
      let totals := [(values sample key).length, bound sample key vote,
        errors sample key vote best, opened sample key pick, sample.countP (transfer sample key vote)]
      IO.println s!"{group} {csv totals}"
