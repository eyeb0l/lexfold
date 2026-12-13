/- Lexfold • Selected relationships between internal links in the 2025 as-enacted
   UK Public General, Scottish, Northern Ireland and Senedd Acts. The final
   statement is at the end. The event projection and the legal reading are
   external to the proof. Source files were observed on 13 December 2026.

   Contains public sector information licensed under the Open Government
   Licence v3.0. https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/
-/
import Init

namespace Lexfold.Certificate

/-- The endpoints use one local event clock per document. Anchors and labels
    are natural numbers encoding UTF-8 bytes, most significant byte first. -/
structure Row where
  doc : Nat
  enter : Nat
  leave : Nat
  targetEnter : Nat
  targetLeave : Nat
  ref : Nat
  anchor : Nat
  label : Nat
  quoted : Bool
  schedule : Bool

def selfWord (s : Nat) : Bool :=
  s == 0x746869732073656374696f6e ||                -- this section
  s == 0x746869732073756273656374696f6e ||          -- this subsection
  s == 0x7468697320706172616772617068 ||            -- this paragraph
  s == 0x74686973207375622d706172616772617068 ||    -- this sub-paragraph
  s == 0x74686973207363686564756c65 ||              -- this schedule
  s == 0x746869732070617274 ||                      -- this part
  s == 0x746869732063686170746572                   -- this chapter

def encloses (a b c d : Nat) : Bool := Nat.blt a c && Nat.blt d b

structure Counts where
  nonempty : Nat
  links : Nat
  schedules : Nat
  quoted : Nat
  pairs : Nat
  split : Nat
  selves : Nat
  outside : Nat
  quotedPairs : Nat
  quotedSplit : Nat
  quotedSelves : Nat
  quotedOutside : Nat
  valid : Bool

structure State where
  doc : Nat
  limit : Nat
  leave : Nat
  targetEnter : Nat
  targetLeave : Nat
  counts : Counts

def start : State := ⟨0, 0, 0, 0, 0, ⟨0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, true⟩⟩

def beginDoc (s : State) (doc limit : Nat) : State :=
  ⟨doc, limit, 0, 0, 0,
    { s.counts with valid := s.counts.valid && s.doc + 1 == doc && limit != 0 }⟩

def plusIf (n : Nat) (b : Bool) : Nat := if b then n+1 else n

def step (s : State) (r : Row) : State :=
  let c := s.counts
  let nextTo := s.leave != 0 && s.leave + 1 == r.enter
  let apart := nextTo && !encloses s.targetEnter s.targetLeave r.targetEnter r.targetLeave
  let self := selfWord r.label
  let away := self && !encloses r.targetEnter r.targetLeave r.enter r.leave
  let valid := c.valid && r.ref == r.anchor && r.ref != 0 &&
    s.doc == r.doc && r.doc != 0 && Nat.blt s.leave r.enter &&
    Nat.blt r.enter r.leave && Nat.ble r.leave s.limit &&
    r.targetEnter != 0 && Nat.blt r.targetEnter r.targetLeave && Nat.ble r.targetLeave s.limit
  ⟨s.doc, s.limit, r.leave, r.targetEnter, r.targetLeave, ⟨
    plusIf c.nonempty (s.leave == 0), c.links + 1, plusIf c.schedules r.schedule, plusIf c.quoted r.quoted,
    plusIf c.pairs nextTo, plusIf c.split apart, plusIf c.selves self, plusIf c.outside away,
    plusIf c.quotedPairs (r.quoted && nextTo), plusIf c.quotedSplit (r.quoted && apart),
    plusIf c.quotedSelves (r.quoted && self), plusIf c.quotedOutside (r.quoted && away), valid⟩⟩

inductive Batch where
  | document (doc limit : Nat)
  | chunk (rows : List Row)
  | join (left right : Batch)

def scan : Batch → State → State
  | .document n limit, s => beginDoc s n limit
  | .chunk rows, s => rows.foldl step s
  | .join left right, s => scan right (scan left s)

/-- A cut for proof size may fall between the two halves of a citation. -/
theorem stitch {left right : Batch} {first middle last : State}
    (a : scan left first = middle) (b : scan right middle = last) :
    scan (.join left right) first = last :=
  (congrArg (scan right) a).trans b

end Lexfold.Certificate
