/-
Replay interface. A row carries a numeric key and a verified finite calendar.
Day 1 is the trigger. Day 0 permits a separate fax transmission date.
Every returned date must lie in the supplied window. This is test machinery.
-/
import Rules
open Lexfold.Clocks

private def natural (s : String) : IO Nat := do
  let some n := s.toNat? | throw (IO.userError "expected natural number")
  unless toString n == s do throw (IO.userError "non-canonical number")
  return n

private def calendar (s : String) (size : Nat) : IO (List Bool) := do
  unless s.length == size do throw (IO.userError "unexpected calendar length")
  s.toList.mapM fun c =>
    match c with
    | '0' => pure false
    | '1' => pure true
    | _ => throw (IO.userError "non-binary calendar")

private def method (s : String) : IO Service.Method :=
  match s with
  | "post" => pure .post
  | "exchange" => pure .exchange
  | "delivery" => pure .delivery
  | "fax" => pure .fax
  | "electronic" => pure .electronic
  | "personal" => pure .personal
  | _ => throw (IO.userError "unknown method")

private def bit (b : Bool) : String := if b then "1" else "0"

private def evaluate (line : String) : IO String := do
  match line.splitOn "," with
  | ["S", id, dates, mode, time, transmission] =>
    let key ← natural id
    let bits ← calendar dates 10
    let m ← method mode
    let sec ← natural time
    let sent ← natural transmission
    unless sec < 86400 && (sent == 1 || (m == .fax && sent == 0)) do
      throw (IO.userError "invalid time or transmission")
    let a := Service.table (weekday bits) (first bits) m 1 sec sent
    let b := Service.draft (weekday bits) (first bits) m 1 sec sent
    let c := Service.claim (first bits) 1
    unless max a (max b c) < bits.length do throw (IO.userError "insufficient service dates")
    return s!"{key},{a},{b},{c}"
  | ["R", id, dates] =>
    let key ← natural id
    let bits ← calendar dates 80
    let days := weekday bits
    let roll := first bits
    let d39 := Review.ordinal roll 1 39
    let d40 := Review.ordinal roll 1 40
    let d41 := Review.ordinal roll 1 41
    unless d41 < bits.length do throw (IO.userError "insufficient review dates")
    let actions := [1, 2, d39] ++ List.range' d40 (d41 + 1 - d40)
    let codes := actions.map fun a =>
      bit (Review.source roll 1 a) ++ bit (Review.draft days 1 a) ++ bit (Review.elapsedTest days 1 a)
    return s!"{key},{d40},{d41}," ++ String.intercalate "," codes
  | _ => throw (IO.userError "unknown row")

def main : IO Unit := do
  let input ← IO.getStdin
  let output ← IO.getStdout
  repeat
    let line ← input.getLine
    if line.isEmpty then break
    unless line.endsWith "\n" do throw (IO.userError "truncated row")
    output.putStrLn (← evaluate (line.dropEnd 1).toString)
