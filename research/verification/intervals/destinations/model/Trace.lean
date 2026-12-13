import Destinations

open Lexfold.Destinations

private def letters := List.finRange 4

private def letter : Letter → String
  | 0 => "a"
  | 1 => "b"
  | 2 => "c"
  | 3 => "d"

private def pair (p : Letter × Letter) := letter p.1 ++ letter p.2
private def bit (b : Bool) := if b then "1" else "0"
private def sequence (f : Letter → String) := String.join (letters.map f)
private def bits (f : Letter → Bool) := sequence fun x => bit (f x)

private def columns {α : Type} (entries : List α) : List (Letter → α) :=
  entries.flatMap fun w => entries.flatMap fun x => entries.flatMap fun y =>
    entries.map fun z => fun
      | 0 => w
      | 1 => x
      | 2 => y
      | 3 => z

private def phrase : Phrase → String
  | .«the cash equivalent of» => "the cash equivalent of"
  | .«an amount in respect of» => "an amount in respect of"

private def pageRow (x : Letter) : IO Unit := do
  let note := page x
  let paths := note.paths
  let (host, words) := paragraph x
  IO.println (String.intercalate "|" ["page", letter x, s!"F{note.number}",
    pair note.written, pair paths, letter host, phrase words, letter (paragraph paths.2).1])

private def permutation (f : Letter → Letter) : Bool :=
  @decide (Function.Injective f ∧ Function.Surjective f)
    (by unfold Function.Injective Function.Surjective; infer_instance)

private def tableRow (p q : Letter → Letter) : IO Unit := do
  let t := fun x => (p x, q x)
  let agree := decide (∀ x, q x = p x)
  let aligned := bits fun x => decide (t x = expected id x)
  let full := @decide (Inventory id t) (by unfold Inventory Function.Injective; infer_instance)
  IO.println (String.intercalate "|" ["paths", sequence (letter ∘ p), sequence (letter ∘ q),
    bit (permutation p), bit (permutation q), bit agree, bit full, aligned])

private def checks (permutations : List (Letter → Letter)) (m k : Letter → Bool) : IO Unit := do
  let unique := decide (∀ x y, ¬k x → ¬k y → m x = m y → x = y)
  let candidates := sequence fun x => bits fun y =>
    decide (x = y ∨ (¬k x ∧ ¬k y ∧ m x = m y))
  for p in permutations do
    let t := fun x => (p x, p x)
    let passes := @decide (Passes id m (fun x => k x) t)
      (by unfold Passes Inventory Function.Injective; infer_instance)
    IO.println (String.intercalate "|" ["check", bits m, bits k, sequence (letter ∘ p),
      bit passes, bit unique, candidates])

def main : IO Unit := do
  for x in letters do
    pageRow x
  let all := columns letters
  for p in all do
    for q in all do
      tableRow p q
  let permutations := all.filter permutation
  let masks := columns [false, true]
  for m in masks do
    for k in masks do
      checks permutations m k
