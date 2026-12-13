import Place

namespace Place
namespace Deposit

theorem receipt (e : Entry) : before e = proposed e := by
  obtain ⟨use, covered, fees, consent, received, agreement, pence⟩ := e
  cases use <;> cases covered <;> cases fees <;> cases consent with
  | none => rfl
  | some b => cases b <;> rfl

theorem relocation (start : Nat) (es : List Entry) :
    ledger before es = ledger (after start) es := by
  have eq : before = after start := by
    funext e
    unfold after
    split
    · exact receipt e
    · rfl
  rw [eq]

theorem changeOfText (e : Entry) :
    useInsertion e.agreement e = true ∧ useInsertion (e.agreement + 1) e = false ∧
    after e.agreement e = after (e.agreement + 1) e := by
  simp [after, useInsertion, receipt]

theorem recover (xs : List (Nat × Nat)) (d : Nat) :
    reached xs (d + 29) = reached xs (d + 28) + onDay xs d := by
  induction xs with
  | nil => rfl
  | cons receipt xs ih =>
    obtain ⟨day, amount⟩ := receipt
    simp only [reached, onDay, ih]
    split <;> split <;> split <;> omega

private theorem early (xs : List (Nat × Nat)) (k : Nat) (h : k < 29) :
    reached xs k = 0 := by
  induction xs with
  | nil => rfl
  | cons receipt xs ih =>
    obtain ⟨day, amount⟩ := receipt
    simp only [reached, ih]
    split <;> omega

theorem sufficientAndNecessary (xs ys : List (Nat × Nat)) :
    (∀ k, reached xs k = reached ys k) ↔ (∀ d, onDay xs d = onDay ys d) := by
  constructor
  · intro h d
    have step := recover xs d
    rw [h, h, recover ys] at step
    exact (Nat.add_left_cancel step).symm
  · intro h k
    induction k with
    | zero => rw [early xs 0 (by decide), early ys 0 (by decide)]
    | succ k ih =>
      by_cases hk : k + 1 < 29
      · rw [early xs _ hk, early ys _ hk]
      · have start : k + 1 = (k - 28) + 29 := by omega
        have prev : k - 28 + 28 = k := by omega
        rw [start, recover, recover, prev, ih, h]

theorem cannotMerge (d e a b t : Nat) (order : d < e) (left : 0 < a) (right : 0 < b) :
    reached [(d, a), (e, b)] (d + 29) ≠ reached [(t, a + b)] (d + 29) := by
  simp only [reached]
  split <;> split <;> split <;> omega

theorem inclusiveCount (d other : Nat) :
    agreementDay d none + 1 = d + 15 ∧ repaymentEnd d none = d + 20 ∧
    agreementDay d (some other) = other ∧ repaymentEnd d (some other) = other + 6 := by
  simp [repaymentEnd, agreementDay]

end Deposit

namespace Record

theorem recording (f : File) : section8 order f = proposed f := by
  unfold proposed section8
  simp [order, substitute, Nat.max_lt]
  cases f.officer <;> cases f.message <;> simp <;> grind

theorem continuity (start : Nat) (f : File) :
    section8 order f = after start f := by
  unfold after
  split
  · exact recording f
  · rfl

theorem changeOfText (f : File) :
    useSubstitution f.begun f = true ∧ useSubstitution (f.begun + 1) f = false ∧
    after f.begun f = after (f.begun + 1) f := by
  simp [after, useSubstitution, recording]

theorem scopeOfCaution (start : Nat) (f : File) :
    cautious (section8 order) f = cautious (after start) f ∧
    (cautious (after start) f = .review ↔
      section8 order f = some true ∧ f.notified ≤ f.granted) := by
  simp only [cautious, ← continuity]
  cases section8 order f with
  | none => simp
  | some b => cases b <;> simp

theorem earlierNotice (start : Nat) (f : File)
    (prior : f.notified < start) (later : start ≤ f.begun)
    (accepted : cautious (section8 order) f = .meets) :
    useSubstitution start f = true ∧ cautious (after start) f = .meets ∧
    cautious (after start) (discard start f) = .fails := by
  have inside : f.inScope = true := by
    by_cases h : f.inScope = true
    · exact h
    · simp [cautious, section8, h] at accepted
  rw [← (scopeOfCaution start f).1, ← (scopeOfCaution start (discard start f)).1, accepted]
  have different : (Body.unmatched == Body.commission) = false := rfl
  simp [useSubstitution, later, cautious, discard, prior, section8, order, substitute, inside, different]

private theorem labelMatch (b : Option Bool) (a : Bool) :
    (evidence b == body a) = (b == some a) := by
  cases b with
  | none => cases a <;> rfl
  | some x => cases x <;> cases a <;> rfl

theorem probe (p : Probe) (notice n a r : Bool) :
    section8 (labels n a r) (file notice p) =
    some (answer (n,a,r) (notice,p)) := by
  simp [section8, labels, file, labelMatch, passes, answer]
  cases n <;> cases notice <;> simp [body]

theorem grouped (new old : List Probe) (n a r : Bool) :
    ((new.map fun p => section8 (labels n a r) (file true p)),
     (old.map fun p => section8 (labels n a r) (file false p))) =
    ((report new old n a r).1.map some, (report new old n a r).2.map some) := by
  cases n <;> simp [probe, report, code, blank, answer, Function.comp_def]

private theorem single (p : Probe) :
    ¬ confirms [p] [] ∧ ¬ confirms [] [p] := by
  unfold confirms
  obtain ⟨x, y⟩ := p
  cases x with
  | none =>
    cases y with
    | none => decide
    | some b => cases b <;> decide
  | some a =>
    cases a <;> cases y with
    | none => decide
    | some b => cases b <;> decide

theorem twoToConfirm : confirms pair [] ∧
    ∀ new old, confirms new old → 2 ≤ new.length + old.length := by
  constructor
  · unfold confirms
    decide
  · intro new old h
    cases new with
    | nil =>
      cases old with
      | nil => exact absurd (h false false false rfl).1 (by decide)
      | cons x xs =>
        cases xs with
        | nil => exact absurd h (single x).2
        | cons y ys => simp
    | cons x xs =>
      cases xs with
      | nil =>
        cases old with
        | nil => exact absurd h (single x).1
        | cons y ys => simp only [List.length_cons, List.length_nil]; omega
      | cons y ys => simp only [List.length_cons]; omega

private theorem atLeastTwo (xs : List Probe) (h : separate xs) : 2 ≤ xs.length := by
  cases xs with
  | nil => exact absurd (h false false true true rfl).1 (by decide)
  | cons x xs =>
    cases xs with
    | nil =>
      have a := h false false false true
      have b := h false false true false
      have c := h false true true false
      simp [code] at a b c
      have onlyTwo : ∀ A B C : Bool, A ≠ B → A ≠ C → B ≠ C → False := by decide
      exact False.elim (onlyTwo _ _ _ a b c)
    | cons y ys => simp

set_option synthInstance.maxSize 8192 in
/-- In a two-bit alphabet any word must match one of four distinct words. -/
private theorem allWords :
    ∀ a b c d e f g h i j : Bool,
      (a,b) ≠ (c,d) → (a,b) ≠ (e,f) → (a,b) ≠ (g,h) →
      (c,d) ≠ (e,f) → (c,d) ≠ (g,h) → (e,f) ≠ (g,h) →
      (i,j) = (a,b) ∨ (i,j) = (c,d) ∨ (i,j) = (e,f) ∨ (i,j) = (g,h) := by
  simp only [ne_eq, Prod.mk.injEq]
  decide

/-- Four distinct two-bit words exhaust the alphabet, hence one is 00. -/
private theorem full :
    ∀ a b c d e f g h : Bool,
      [a,b] ≠ [c,d] → [a,b] ≠ [e,f] → [a,b] ≠ [g,h] →
      [c,d] ≠ [e,f] → [c,d] ≠ [g,h] → [e,f] ≠ [g,h] →
      [a,b] = [false,false] ∨ [c,d] = [false,false] ∨
      [e,f] = [false,false] ∨ [g,h] = [false,false] := by
  intro a b c d e f g h
  simpa [eq_comm] using allWords a b c d e f g h false false

private theorem includesBlank (xs : List Probe) (h : separate xs) (few : xs.length ≤ 2) :
    ∃ a r, code xs a r = blank xs := by
  have many := atLeastTwo xs h
  match xs with
  | [] | [_] => simp at many
  | [x, y] =>
    have all := full (passes x false false) (passes y false false)
                     (passes x false true) (passes y false true)
                     (passes x true false) (passes y true false)
                     (passes x true true) (passes y true true)
                     (fun e => Bool.false_ne_true (h false false false true e).2)
                     (fun e => Bool.false_ne_true (h false false true false e).1)
                     (fun e => Bool.false_ne_true (h false false true true e).1)
                     (fun e => Bool.false_ne_true (h false true true false e).1)
                     (fun e => Bool.false_ne_true (h false true true true e).1)
                     (fun e => Bool.false_ne_true (h true false true true e).2)
    rcases all with z | z | z | z
    · exact ⟨false, false, z⟩
    · exact ⟨false, true, z⟩
    · exact ⟨true, false, z⟩
    · exact ⟨true, true, z⟩
  | _ :: _ :: _ :: _ => simp at few

theorem fiveToDiagnose : diagnoses triple pair ∧
    ∀ new old, diagnoses new old → 5 ≤ new.length + old.length := by
  constructor
  · unfold diagnoses
    decide
  · intro new old h
    have cn : separate new := by
      intro a r b s eq
      exact (h true a r true b s (by simp [report, eq])).2
    have co : separate old := by
      intro a r b s eq
      exact (h false a r false b s (by simp [report, eq])).2
    have hn := atLeastTwo new cn
    have ho := atLeastTwo old co
    by_cases enough : 5 ≤ new.length + old.length
    · exact enough
    · obtain ⟨a, r, x⟩ := includesBlank new cn (by omega)
      obtain ⟨b, s, y⟩ := includesBlank old co (by omega)
      have clash := (h true a r false b s (by simp [report, x, y])).1
      contradiction

/-- Any single file misses at least one variant with the given notice.
    Choose the other name for each route where evidence was supplied. -/
private theorem miss (q : Query) : ∃ a r, answer (q.1, a, r) q = false := by
  let avoid (v : Option Bool) := !v.getD false
  have different (v : Option Bool) : (v == some (avoid v)) = false := by
    cases v with
    | none => rfl
    | some b => cases b <;> rfl
  exact ⟨avoid q.2.1, avoid q.2.2, by simp [answer, passes, different]⟩

theorem fourAdaptive :
    (∀ n a r m b s : Bool, adaptive (n,a,r) = adaptive (m,b,s) →
      n = m ∧ a = b ∧ r = s) ∧
    (∀ first second third, ¬ ∀ x y,
      three first second third x = three first second third y → x = y) := by
  constructor
  · decide
  · intro first second third injective
    let t := three first second third
    let n := first.1
    let tail (a r : Bool) := (t (!n, a, r)).2
    have zero (a r : Bool) : (t (!n, a, r)).1 = false := by
      simp [t, three, answer, n]
    have distinct (a r b s : Bool) (eq : tail a r = tail b s) : a = b ∧ r = s := by
      have z := injective (!n,a,r) (!n,b,s) (Prod.ext ((zero a r).trans (zero b s).symm) eq)
      simpa using z
    obtain ⟨a, r, missed⟩ := miss first
    let extra := (t (n,a,r)).2
    have overlaps := allWords (tail false false).1 (tail false false).2
       (tail false true).1 (tail false true).2 (tail true false).1 (tail true false).2
       (tail true true).1 (tail true true).2 extra.1 extra.2
       (fun e => Bool.false_ne_true (distinct false false false true e).2)
       (fun e => Bool.false_ne_true (distinct false false true false e).1)
       (fun e => Bool.false_ne_true (distinct false false true true e).1)
       (fun e => Bool.false_ne_true (distinct false true true false e).1)
       (fun e => Bool.false_ne_true (distinct false true true true e).1)
       (fun e => Bool.false_ne_true (distinct true false true true e).2)
    have impossible (b s : Bool) (eq : extra = tail b s) : False := by
      have firstBit : (t (n,a,r)).1 = false := missed
      have wrong := injective (n,a,r) (!n,b,s) (Prod.ext (firstBit.trans (zero b s).symm) eq)
      simp at wrong
    rcases overlaps with z | z | z | z
    · exact impossible false false z
    · exact impossible false true z
    · exact impossible true false z
    · exact impossible true true z

end Record
end Place
