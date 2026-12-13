import Init

/-!
These inputs are readings of Rukhadze [2025] UKSC 10. The proofs concern
information and counting, conditional on the recorded attributions. No legal
conclusion, correctness of an attribution or rule of precedent is proved.
-/

namespace Lexfold.Assent

inductive Answer where
  | yes | no | qualified | inferred | reserved | silent
  deriving DecidableEq, Repr

structure Opinions where
  briggs : Answer
  leggatt : Answer
  burrows : Answer
  rose : Answer

def writers (r : Opinions) : List Answer := [r.briggs, r.leggatt, r.burrows, r.rose]

-- Use these joins only for this case. After the four authors come Reed, Hodge,
-- and Richards, all named in the first byline and none writing separately.
def panel (r : Opinions) : List Answer := writers r ++ [r.briggs, r.briggs, r.briggs]

-- BEGIN READINGS
def dismissal : Opinions := ⟨.yes, .yes, .yes, .yes⟩
def departure : Opinions := ⟨.yes, .yes, .yes, .yes⟩
def duty : Opinions := ⟨.yes, .no, .no, .reserved⟩
def remedialEffect : Opinions := ⟨.yes, .yes, .yes, .reserved⟩
def connection : Opinions := ⟨.yes, .yes, .yes, .yes⟩
def causalRole : Opinions := ⟨.yes, .yes, .yes, .qualified⟩
def butFor : Opinions := ⟨.no, .yes, .qualified, .qualified⟩
def consent : Opinions := ⟨.yes, .yes, .yes, .yes⟩
def profitShare : Opinions := ⟨.inferred, .yes, .yes, .inferred⟩
def murad : Opinions := ⟨.silent, .yes, .silent, .silent⟩
def allowance : Opinions := ⟨.yes, .yes, .yes, .silent⟩
def rate : Opinions := ⟨.no, .no, .no, .silent⟩
def directors : Opinions := ⟨.silent, .no, .silent, .no⟩
-- END READINGS

def issues : List Opinions :=
  [dismissal, departure, duty, remedialEffect, connection, causalRole, butFor,
   consent, profitShare, murad, allowance, rate, directors]

def strict (xs : List Answer) : Prop := xs.length < 2 * xs.count .yes

-- The following two bounds apply to any partial list. Usable even if some
-- known seats are opposed, unassigned or expressly reserved.
theorem guaranteed (known : List Answer) (n : Nat) :
    (∀ rest : List Answer, rest.length = n → strict (known ++ rest)) ↔
      known.length + n < 2 * known.count .yes := by
  constructor
  · intro h
    have fixed := h (List.replicate n .no) (by simp)
    simpa [strict, List.count_append, List.count_replicate] using fixed
  · intro h rest hrest
    simp only [strict, List.length_append, List.count_append, hrest]
    omega

theorem possible (known : List Answer) (n : Nat) :
    (∃ rest : List Answer, rest.length = n ∧ strict (known ++ rest)) ↔
      known.length + n < 2 * (known.count .yes + n) := by
  constructor
  · rintro ⟨rest, hrest, h⟩
    have bound := List.count_le_length (a := Answer.yes) (l := rest)
    simp only [strict, List.length_append, List.count_append] at h
    omega
  · intro h
    exact ⟨List.replicate n .yes, by simp, by
      simpa [strict, List.count_append, List.count_replicate] using h⟩

-- In this exercise the unknown seats can prefer either explanation or
-- withhold a preference. The four writers' positions and the order stay fixed.
inductive Preference where
  | enforcement | remedy | withheld
  deriving DecidableEq, Repr

def toAnswer : Preference → Answer
  | .enforcement => .yes
  | .remedy => .no
  | .withheld => .reserved

structure Joins where
  reed : Preference
  hodge : Preference
  richards : Preference
  deriving DecidableEq, Repr

def alternatives : List Preference := [.enforcement, .remedy, .withheld]

def worlds : List Joins :=
  alternatives.flatMap fun r => alternatives.flatMap fun h =>
    alternatives.map fun j => ⟨r, h, j⟩

def actual : Joins := ⟨.enforcement, .enforcement, .enforcement⟩

def complete (w : Joins) : List Answer :=
  writers duty ++ [toAnswer w.reed, toAnswer w.hodge, toAnswer w.richards]

inductive Result where
  | enforcement | remedy | neither
  deriving DecidableEq, Repr

def majority (xs : List Answer) : Result :=
  if xs.length < 2 * xs.count .yes then .enforcement
  else if xs.length < 2 * xs.count .no then .remedy
  else .neither

theorem exhaustive : worlds.Nodup ∧ ∀ w : Joins, w ∈ worlds := by
  constructor
  · decide
  · rintro ⟨r,h,j⟩
    cases r <;> cases h <;> cases j <;> decide

def wins (p : Result) : Nat :=
  worlds.countP (fun w => decide (majority (complete w) = p))

theorem distribution :
    worlds.length = 27 ∧ wins .enforcement = 1 ∧ wins .remedy = 7 ∧ wins .neither = 19 := by
  decide

theorem identification (w : Joins) :
    majority (complete w) = .enforcement ↔ w = actual := by
  rcases w with ⟨r,h,j⟩
  cases r <;> cases h <;> cases j <;> decide

-- Every completion presents the same dismissals and the same four signed
-- analyses. Those two observations cannot identify the panel's preference.
theorem insufficient :
    ¬ ∃ f : List Answer → List Answer → Result,
      ∀ w : Joins, f (panel dismissal) (writers duty) = majority (complete w) := by
  rintro ⟨f,h⟩
  have impossible := (h actual).symm.trans (h ⟨.remedy, .remedy, .remedy⟩)
  exact (by decide : majority (complete actual) ≠
    majority (complete ⟨.remedy, .remedy, .remedy⟩)) impossible

theorem each_join_matters (k : Nat) (bound : k ≤ 3) :
    (∀ rest : List Answer, rest.length = 3 - k →
      strict (writers duty ++ List.replicate k .yes ++ rest)) ↔ k = 3 := by
  rw [guaranteed]
  simp only [List.length_append, List.length_replicate, List.count_append, List.count_replicate]
  have a : (writers duty).length = 4 := rfl
  have b : (writers duty).count .yes = 1 := by decide
  simp [a, b]
  omega

theorem reported :
    complete actual = panel duty ∧ (panel dismissal).count .yes = 7 ∧
    (panel duty).count .yes = 4 ∧ (panel duty).count .no = 2 ∧
    (panel duty).count .reserved = 1 ∧ (panel remedialEffect).count .yes = 6 ∧
    (panel butFor).count .yes = 1 ∧ (panel consent).count .yes = 7 ∧
    (panel murad).count .yes = 1 ∧ (panel rate).count .yes = 0 := by
  decide

-- Deliberate misreading of [48]. Change Briggs's *preference* merely because
-- he says that even the other analysis would leave the appeal unsuccessful.
def lostCondition : Opinions := { duty with briggs := .no }

theorem reversal :
    majority (panel duty) = .enforcement ∧ majority (panel lostCondition) = .remedy ∧
    (panel lostCondition).count .no = 6 := by
  decide

def includeInference : Answer → Answer
  | .inferred => .yes
  | a => a

theorem profit_share :
    (panel profitShare).count .yes = 2 ∧
    ((panel profitShare).map includeInference).count .yes = 7 := by
  decide

-- Allow a reader to infer application separately for each writer. An
-- attribution to Briggs carries his three named agreements with it.
def applications (b r : Bool) : List Answer :=
  panel { profitShare with
    briggs := if b then includeInference profitShare.briggs else profitShare.briggs
    rose := if r then includeInference profitShare.rose else profitShare.rose }

theorem decisive_application (b r : Bool) :
    (applications b r).count .yes = 2 + 4 * b.toNat + r.toNat ∧
    (strict (applications b r) ↔ b = true) := by
  unfold strict
  cases b <;> cases r <;> decide

end Lexfold.Assent
