import Corrections

open Lexfold.Corrections

def name : Band → String
  | .low => "L"
  | .medium => "M"
  | .high => "H"

def main : IO Unit := do
  for b in [false, true] do
    for m in [false, true] do
      for i in [false, true] do
        let r := Facts.mk b m i
        let facts := s!"{b.toNat}{m.toNat}{i.toNat}"
        for u in [false, true] do
          for v in [false, true] do
            let rating := band r u v
            let answers := s!"{(pair false rating).toNat}{(pair true rating).toNat}"
            let codes := [Scope.fixed, .single, .both].map fun s =>
              if permitted s u v then toString (code s r) else "-"
            IO.println s!"{facts},{u.toNat}{v.toNat},{name rating},{answers},{String.join codes}"
