/-
Two comparisons at 1 January 2025. The deposit study uses civil day ordinals
and whole pence. The recording study uses the order of events, including
events on the same date. No conversion between seconds and days is made.
The evidence tests in this file receive legal and factual classifications.
-/
import Init

namespace Place

namespace Deposit

inductive Use where
  | freshSecurity | firstRent | toSecurity | unallocated
  deriving DecidableEq

/-- A portion, after splitting payments according to their use. The fresh
    route stipulates actual receipt by the landlord. For a conversion,
    agreement means the date of the tenancy agreement identified by s 28.
    The two scope tests are independent. A missing finding about consent is
    represented by none. -/
structure Entry where
  use : Use
  coveredBy213 : Bool
  inSchedule : Bool
  paidByConsentingPerson : Option Bool
  received : Nat
  agreement : Nat
  pence : Nat

inductive Result where
  | outside | unresolved | noDate | credited (day : Nat)
  deriving DecidableEq

/-- TFA 2019 Sch 2 paras 6–7. This intermediate decision records only
    whether paragraph 7 supplies a deemed date. -/
def paragraphSeven (e : Entry) : Result :=
  if e.inSchedule && e.use == .toSecurity then
    match e.paidByConsentingPerson with
    | some true => .credited e.agreement
    | some false => .noDate
    | none => .unresolved
  else .noDate

/-- Apply the fiction for the purposes of HA 2004 s 213, and retain the
    independent ordinary case. No conclusion about alternative routes. -/
def before (e : Entry) : Result :=
  if e.coveredBy213 then
    match paragraphSeven e with
    | .noDate => if e.use == .freshSecurity then .credited e.received else .noDate
    | other => other
  else .outside

/-- HOU-D1 cl 1, hypothetical s 213(6A). Start at s 213 and consult
    paragraph 6(b) only in the conversion branch. -/
def proposed (e : Entry) : Result :=
  if !e.coveredBy213 then .outside
  else match e.use with
    | .freshSecurity => .credited e.received
    | .firstRent | .unallocated => .noDate
    | .toSecurity =>
      match e.inSchedule, e.paidByConsentingPerson with
      | false, _ | true, some false => .noDate
      | true, none => .unresolved
      | true, some true => .credited e.agreement

/-- HOU-D1 cl 4. A payment can be earlier than the switch while the
    agreement itself falls on the first day of the new rule. -/
def useInsertion (start : Nat) (e : Entry) : Bool := decide (start ≤ e.agreement)

def after (start : Nat) (e : Entry) : Result :=
  if useInsertion start e then proposed e else before e

/-- Keep only established dates for the following numerical question.
    Results outside scope or unresolved remain visible in before/after. -/
def ledger (route : Entry → Result) (es : List Entry) : List (Nat × Nat) :=
  es.filterMap fun e =>
    match route e with
    | .credited day => some (day, e.pence)
    | _ => none

/-- The amount whose thirtieth day has arrived, by a given cut-off inclusive.
    This statistic does not describe a balance owing or a breach. -/
def reached : List (Nat × Nat) → Nat → Nat
  | [], _ => 0
  | (day, amount) :: tail, cutoff =>
    (if day + 29 ≤ cutoff then amount else 0) + reached tail cutoff

def onDay : List (Nat × Nat) → Nat → Nat
  | [], _ => 0
  | (day, amount) :: tail, target =>
    (if day = target then amount else 0) + onDay tail target

/-- TFA Sch 2 para 2. Exclude competing triggers when using para 4(c). -/
def agreementDay (received : Nat) (written : Option Nat) : Nat :=
  written.getD (received + 14)

def repaymentEnd (received : Nat) (written : Option Nat) : Nat :=
  agreementDay received written + 6

end Deposit

namespace Record

/-- Commission denotes the statutory English Commission. Royal is the
    old label. The third value covers no match, including no evidence. -/
inductive Body where
  | royal | commission | unmatched
  deriving DecidableEq

inductive Officer where
  | secretary | authorised | other
  deriving DecidableEq

inductive Message where
  | completed | declined | other
  deriving DecidableEq

/-- Ordinary English demolition starting within the 2001 Order window.
    The chronological tests refer to the same recording opportunity, and
    to the same notice. `month` certifies duration under the applicable
    calendar rule. `access` identifies the body whose members or officers
    have reasonable access for recording. `consent` includes valid written
    permission for execution, and `terms` includes attached conditions.
    The question uses evidence available immediately before works. Only
    the access limb of s 8(2)(c) expressly mentions the grant. Give separately
    ordered events separate indices, even when on the same date. An access
    interval has a first and a last instant, both within the opportunity. -/
structure File where
  inScope : Bool
  begun : Nat
  consent : Bool
  terms : Bool
  granted : Nat
  notified : Nat
  priorNotice : Body
  access : Body
  first : Nat
  last : Nat
  month : Bool
  respondent : Body
  officer : Officer
  replied : Nat
  written : Bool
  message : Message

/-- A selective replacement can accidentally give different bodies the
    notice, access and response functions. -/
structure Names where
  notice : Body
  access : Body
  reply : Body

def substitute (writtenName : Body) : Body :=
  if writtenName == .royal then .commission else writtenName

/-- SI 2001/24 art 2, applied to all three occurrences in s 8(2). -/
def order : Names :=
  ⟨substitute .royal, substitute .royal, substitute .royal⟩

/-- 1990 Act s 8(2)(a)–(d), in source order. None means routed away. -/
def section8 (n : Names) (f : File) : Option Bool :=
  if f.inScope then
    some (f.consent && decide (f.granted < f.begun) &&
      f.priorNotice == n.notice && decide (f.notified < f.begun) &&
      ((decide (f.notified < f.first) && f.month && decide (f.granted < f.first) &&
        decide (f.first < f.last) && decide (f.last < f.begun) && f.access == n.access) ||
       (decide (f.notified < f.replied) && decide (f.replied < f.begun) && f.respondent == n.reply &&
        (f.officer == .secretary || f.officer == .authorised) && f.written &&
        (f.message == .completed || f.message == .declined))) &&
      f.terms)
  else none

/-- PLN-D1 cl 1. Test the unchanged terms first, then independently test
    the written route before asking about an interval of access. -/
def proposed (f : File) : Option Bool :=
  if !f.inScope then none
  else if !f.terms || !f.consent || f.priorNotice != .commission ||
          decide (f.begun ≤ max f.granted f.notified) then some false
  else if f.written && f.message != .other && f.officer != .other &&
          f.respondent == .commission && decide (f.replied > f.notified ∧ f.replied < f.begun)
       then some true
  else some (f.access == .commission && f.month &&
             decide (max f.granted f.notified < f.first ∧ f.first < f.last ∧ f.last < f.begun))

/-- PLN-D1 cls 2–3. Earlier events retain exactly their evidential effect.
    There is no new lower bound on dates of notice, access or reply. -/
def useSubstitution (start : Nat) (f : File) : Bool := decide (f.begun ≥ start)

def after (start : Nat) (f : File) : Option Bool :=
  if useSubstitution start f then proposed f else section8 order f

/-- Negative control. Discard notices from before the switch. -/
def discard (start : Nat) (f : File) : File :=
  if f.notified < start then { f with priorNotice := .unmatched } else f

inductive Finding where
  | outside | fails | review | meets
  deriving DecidableEq

/-- A research safeguard motivated by Lord Hope's observation in Shimizu.
    A notice no later than grant cannot yield an unqualified positive here.
    This does not turn the observation into a holding on validity. -/
def cautious (read : File → Option Bool) (f : File) : Finding :=
  match read f with
  | none => .outside
  | some false => .fails
  | some true => if f.granted < f.notified then .meets else .review

/-- Diagnostic experiment. True denotes the Commission and false the old
    label. A probe fixes one notice label and presents at most one body for
    each optional route, with all non-identity requirements met. -/
abbrev Probe := Option Bool × Option Bool

def body (b : Bool) : Body := if b then .commission else .royal

def evidence (b : Option Bool) : Body :=
  match b with
  | none => .unmatched
  | some present => body present

def file (notice : Bool) (p : Probe) : File :=
  ⟨true, 6, true, true, 0, 1, body notice, evidence p.1, 2, 4, true,
    evidence p.2, .secretary, 5, true, .completed⟩

def labels (notice access reply : Bool) : Names :=
  ⟨body notice, body access, body reply⟩

/-- Within a single notice group only the two alternative routes can
    distinguish competing substitutions. -/
def passes (p : Probe) (access reply : Bool) : Bool :=
  p.1 == some access || p.2 == some reply

def code (xs : List Probe) (a r : Bool) : List Bool :=
  xs.map fun p => passes p a r

def blank (xs : List Probe) : List Bool := xs.map fun _ => false

/-- Group files by their notice label. This only permutes result columns. -/
def report (new old : List Probe) (n a r : Bool) : List Bool × List Bool :=
  if n then (code new a r, blank old) else (blank new, code old a r)

def confirms (new old : List Probe) : Prop :=
  ∀ n a r : Bool, report new old n a r = report new old true true true →
    n = true ∧ a = true ∧ r = true

def diagnoses (new old : List Probe) : Prop :=
  ∀ n a r m b s : Bool, report new old n a r = report new old m b s →
    n = m ∧ a = b ∧ r = s

def separate (xs : List Probe) : Prop :=
  ∀ a r b s : Bool, code xs a r = code xs b s → a = b ∧ r = s

def accessOnly : Probe := (some true, none)
def replyOnly : Probe := (none, some true)
def priorOnly : Probe := (some false, none)
def pair : List Probe := [accessOnly, replyOnly]
def triple : List Probe := [accessOnly, replyOnly, priorOnly]

/-- With adaptive questions the next file may depend on earlier answers.
    Any shorter test can be padded to three by ignoring later answers. -/
abbrev Variant := Bool × Bool × Bool
abbrev Query := Bool × Probe

def answer (v : Variant) (q : Query) : Bool :=
  if v.1 == q.1 then passes q.2 v.2.1 v.2.2 else false

def three (first : Query) (second : Bool → Query) (third : Bool → Bool → Query)
    (v : Variant) : Bool × Bool × Bool :=
  let x := answer v first
  let y := answer v (second x)
  (x, y, answer v (third x y))

/-- The notice name is recovered in two files. Choose the final two
    files with that notice name, one for each route. -/
def adaptive (v : Variant) : Bool × Bool × Bool × Bool :=
  let x := answer v (true, accessOnly)
  let y := answer v (true, priorOnly)
  let who := x || y
  (x, y, answer v (who, accessOnly), answer v (who, replyOnly))

end Record
end Place
