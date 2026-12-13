/- Test protocol. The independently computed Python answers are never
   supplied to this program. Input fields use canonical natural numbers. -/
import Place
open Place

private def invalid {α : Type} : IO α :=
  throw (IO.userError "invalid test row")

private def nat (s : String) : IO Nat := do
  let some n := s.toNat? | invalid
  if toString n != s then invalid else return n

private def bit : Nat → IO Bool
  | 0 => pure false
  | 1 => pure true
  | _ => invalid

private def opt : Nat → IO (Option Bool)
  | 2 => pure none
  | v => some <$> bit v

private def use : Nat → IO Deposit.Use
  | 0 => pure .freshSecurity
  | 1 => pure .firstRent
  | 2 => pure .toSecurity
  | 3 => pure .unallocated
  | _ => invalid

private def officer : Nat → IO Record.Officer
  | 0 => pure .secretary
  | 1 => pure .authorised
  | 2 => pure .other
  | _ => invalid

private def message : Nat → IO Record.Message
  | 0 => pure .completed
  | 1 => pure .declined
  | 2 => pure .other
  | _ => invalid

private def yn (b : Bool) := if b then "1" else "0"

private def raw : Option Bool → String
  | none => "x"
  | some b => yn b

private def status : Deposit.Result → String
  | .credited day => toString day
  | .outside => "x"
  | .unresolved => "?"
  | .noDate => "-"

private def finding : Record.Finding → String
  | .outside => "x"
  | .fails => "0"
  | .meets => "1"
  | .review => "?"

private def ledger : List Nat → IO (List (Nat × Nat))
  | [] => pure []
  | day :: amount :: tail => List.cons (day, amount) <$> ledger tail
  | [_] => invalid

private def evaluate (line : String) : IO String := do
  let kind :: fields := line.splitOn "," | invalid
  let args ← fields.mapM nat
  match kind, args with
  | "D", [k, housing, fees, consent, paid, agreement, amount, start, cutoff] =>
    let e : Deposit.Entry :=
      ⟨← use k, ← bit housing, ← bit fees, ← opt consent, paid, agreement, amount⟩
    let source := Deposit.before e
    let rule := Deposit.after start
    let x := Deposit.reached (Deposit.ledger Deposit.before [e]) cutoff
    let y := Deposit.reached (Deposit.ledger rule [e]) cutoff
    return String.intercalate "," [status source, status (Deposit.proposed e),
      status (rule e), yn (Deposit.useInsertion start e), toString x, toString y]
  | "H", d :: tail =>
    if tail.length > 1 then invalid
    else return s!"{Deposit.agreementDay d tail.head?},{Deposit.repaymentEnd d tail.head?}"
  | "L", cutoff :: target :: tail =>
    let xs ← ledger tail
    return s!"{Deposit.reached xs cutoff},{Deposit.onDay xs target}"
  | "P", [live, begun, permission, terms, granted, notified, toWhom, access,
          first, last, month, fromWhom, role, replied, writing, content, start] =>
    let f : Record.File :=
      ⟨← bit live, begun, ← bit permission, ← bit terms, granted, notified,
       Record.evidence (← opt toWhom), Record.evidence (← opt access), first, last,
       ← bit month, Record.evidence (← opt fromWhom), ← officer role, replied,
       ← bit writing, ← message content⟩
    let source := Record.section8 Record.order
    let draft := Record.after start
    return String.intercalate "," [raw (source f), raw (Record.proposed f), raw (draft f),
      finding (Record.cautious source f), finding (Record.cautious draft f),
      yn (Record.useSubstitution start f), finding (Record.cautious draft (Record.discard start f))]
  | "Q", [n,a,r,notice,x,y] =>
    let v : Record.Variant := (← bit n, ← bit a, ← bit r)
    let q : Record.Query := (← bit notice, ← opt x, ← opt y)
    let names := Record.labels v.1 v.2.1 v.2.2
    let direct := Record.section8 names (Record.file q.1 q.2)
    return s!"{yn (Record.answer v q)},{raw direct}"
  | "A", [n,a,r] =>
    let who ← bit n
    let access ← bit a
    let reply ← bit r
    let (x, y, z, w) := Record.adaptive (who,access,reply)
    let (left, right) := Record.report Record.triple Record.pair who access reply
    return (String.join ([x,y,z,w].map yn) ++ "," ++ String.join ((left ++ right).map yn))
  | _, _ => invalid

def main : IO Unit := do
  let input ← IO.getStdin
  let output ← IO.getStdout
  repeat
    let line ← input.getLine
    if line.isEmpty then break
    unless line.endsWith "\n" do invalid
    output.putStrLn (← evaluate (line.dropEnd 1).toString)
