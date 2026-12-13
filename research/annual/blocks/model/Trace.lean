import Quotation

open Lexfold.Quotation

def main : IO Unit := do
  for x in panel sample do
    let k := x.key
    IO.println (s!"{x.code} {x.sourceBlock} {x.paragraph} {k.act} {k.sourcePath} {k.mark} " ++
      s!"{k.targetId} {k.targetBlock} {k.targetPath} {k.targetWords} {k.localWords} {k.inside} {agrees x}")
