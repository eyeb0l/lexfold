import Init

/-!
Brown v Ridley [2025] UKSC 7, [2–3], [20], [37–41].
Land Registration Act 2002, Schedule 6, paragraph 5(4)(c), England and Wales.

A file supplies the admissible spans of reasonable belief within *one*
qualifying period of adverse possession and identifies its last ten years.
No calendar, possession, attribution, proof standard or entitlement is inferred.
Each label in a span denotes a required fact. Repeated uses of a label always
refer to the same fact. Any combination of unreported facts is initially open.
-/

namespace Lexfold.Boundary

abbrev Span (T : Type) := T → Prop

structure Windows (T : Type) where
  last : Span T
  eligible : Span T → Prop
  last_ok : eligible last

structure Record (T : Type) where
  yes : Span T
  no : Span T
  consistent : ∀ i, yes i → ¬ no i

variable {T : Type}

def Covers (history s : Span T) := ∀ i, s i → history i

def Fits (r : Record T) (h : Span T) :=
  Covers h r.yes ∧ ∀ i, r.no i → ¬ h i

def Possible (r : Record T) (p : Span T → Prop) := ∃ h, Fits r h ∧ p h

def Forced (r : Record T) (p : Span T → Prop) := ∀ h, Fits r h → p h

def A (w : Windows T) (h : Span T) := Covers h w.last

def B (w : Windows T) (h : Span T) := ∃ s, w.eligible s ∧ Covers h s

def Neither (w : Windows T) (h : Span T) := ¬ A w h ∧ ¬ B w h

def Split (w : Windows T) (h : Span T) := ¬ A w h ∧ B w h

def Both (w : Windows T) (h : Span T) := A w h ∧ B w h

def OpenFor (r : Record T) (s : Span T) := ∀ i, s i → ¬ r.no i

def Within (r q : Record T) := Covers q.yes r.yes ∧ Covers q.no r.no

/-- Remove any known facts, asking whether the file can still force B alone. -/
def Minimal (w : Windows T) (r : Record T) :=
  Forced r (Split w) ∧
  ∀ q, Within q r → Forced q (Split w) → Within r q

/-- The file consisting of one whole eligible span and one failure outside it. -/
def isolate (s : Span T) (t : T) (away : ¬ s t) : Record T :=
  ⟨s, (· = t), fun _ hi eq => away (eq ▸ hi)⟩

/-- There is no other eligible span strictly contained in s. -/
def Irreducible (w : Windows T) (s : Span T) :=
  ∀ u, w.eligible u → Covers s u → Covers u s

/-- A finite presentation, with labels for repeated references to the same facts. -/
def finiteWindows (last : List Nat) (others : List (List Nat)) : Windows Nat where
  last i := i ∈ last
  eligible s := ∃ xs ∈ last :: others, s = fun i => i ∈ xs
  last_ok := ⟨last, List.mem_cons_self, rfl⟩

inductive Mark where
  | yes | no | unknown
  deriving DecidableEq

def notes (m : Nat → Mark) : Record Nat where
  yes i := m i = .yes
  no i := m i = .no
  consistent _ y n := by cases y.symm.trans n

structure Answers where
  neither : Bool
  split : Bool
  both : Bool
  deriving DecidableEq, Repr

/-- Use explicit inequality. This keeps the proof independent of the ordering
    machinery behind the library's default executable membership instance. -/
def outside (i : Nat) (s : List Nat) := s.all fun j => decide (i ≠ j)

/-- Return *all* compatible pairs, without enumerating completions. -/
def outcomes (last : List Nat) (others : List (List Nat)) (m : Nat → Mark) : Answers :=
  let allSpans := last :: others
  { neither := !(allSpans.any fun s => s.all fun i => decide (m i = .yes))
    split := allSpans.any fun s =>
      (s.all fun i => decide (m i ≠ .no)) &&
      (last.any fun i => decide (m i ≠ .yes) && outside i s)
    both := last.all fun i => decide (m i ≠ .no) }

/-- Ranks order events. A cut c includes exactly those facts at or before c.
    The assignment of events to ranks is external, including every endpoint. -/
def through (c : Nat) : Span Nat := fun i => i ≤ c

/-- B first becomes available at the early landmark. A needs the final one.
    Here the file supplies those two landmarks and their supporting spans. -/
structure Landmarks (w : Windows Nat) (early final : Nat) : Prop where
  first : B w (through early)
  necessary : ∀ s, w.eligible s → ∃ i, s i ∧ early ≤ i
  terminal : w.last final
  bound : A w (through final)

/-- The lossy representation that retains only the final ten years. -/
def suffixOnly (w : Windows T) : Windows T :=
  ⟨w.last, fun s => s = w.last, rfl⟩

-- Proofs

theorem a_implies_b (w : Windows T) (h : Span T) : A w h → B w h :=
  fun a => ⟨w.last, w.last_ok, a⟩

theorem extreme_files (r : Record T) : Fits r r.yes ∧ Fits r (fun i => ¬ r.no i) :=
  ⟨⟨fun _ y => y, fun i n y => r.consistent i y n⟩,
   ⟨r.consistent, fun _ n k => k n⟩⟩

theorem neither_possible (w : Windows T) (r : Record T) :
    Possible r (Neither w) ↔ ¬ B w r.yes := by
  constructor
  · rintro ⟨_, ⟨yes, _⟩, _, noB⟩ ⟨s, good, allYes⟩
    exact noB ⟨s, good, fun i hi => yes i (allYes i hi)⟩
  · intro noB
    exact ⟨r.yes, (extreme_files r).1, fun a => noB (a_implies_b w _ a), noB⟩

theorem both_possible (w : Windows T) (r : Record T) :
    Possible r (Both w) ↔ OpenFor r w.last := by
  constructor
  · rintro ⟨_, ⟨_, no⟩, a, _⟩ i hi n
    exact no i n (a i hi)
  · intro available
    exact ⟨_, (extreme_files r).2, available, a_implies_b w _ available⟩

theorem split_possible (w : Windows T) (r : Record T) :
    Possible r (Split w) ↔
      ∃ s, w.eligible s ∧ OpenFor r s ∧ ∃ t, w.last t ∧ ¬ r.yes t ∧ ¬ s t := by
  classical
  constructor
  · rintro ⟨h, ⟨yes, no⟩, na, s, good, hs⟩
    refine ⟨s, good, fun i hi n => no i n (hs i hi), ?_⟩
    apply Classical.byContradiction
    intro none
    apply na
    intro i hi
    exact Classical.byContradiction fun missing =>
      none ⟨i, hi, fun y => missing (yes i y), fun inside => missing (hs i inside)⟩
  · rintro ⟨s, good, available, t, last, free, away⟩
    refine ⟨fun i => r.yes i ∨ s i, ⟨fun _ y => .inl y, ?_⟩, ?_,
            s, good, fun _ member => .inr member⟩
    · intro i n active
      exact active.elim (fun y => r.consistent i y n) (fun hi => available i hi n)
    · intro a
      exact (a t last).elim free away

theorem split_forced (w : Windows T) (r : Record T) :
    Forced r (Split w) ↔ B w r.yes ∧ ∃ t, w.last t ∧ r.no t := by
  classical
  constructor
  · intro force
    refine ⟨(force _ (extreme_files r).1).2, ?_⟩
    exact Classical.byContradiction fun none =>
      (force _ (extreme_files r).2).1 (fun i hi n => none ⟨i, hi, n⟩)
  · rintro ⟨⟨s, good, supported⟩, t, last, negative⟩ h ⟨yes, no⟩
    exact ⟨fun a => no t negative (a t last), s, good, fun i hi => yes i (supported i hi)⟩

theorem minimal_evidence (w : Windows T) (r : Record T) :
    Minimal w r ↔ w.eligible r.yes ∧ Irreducible w r.yes ∧
      ∃ t, w.last t ∧ ∀ i, r.no i ↔ i = t := by
  constructor
  · rintro ⟨force, minimal⟩
    obtain ⟨⟨s, good, supported⟩, t, last, negative⟩ := (split_forced w r).mp force
    have strip (u : Span T) (ok : w.eligible u) (inside : Covers r.yes u) :
        Covers u r.yes ∧ ∀ i, r.no i → i = t := by
      let q := isolate u t (fun hi => r.consistent t (inside t hi) negative)
      exact minimal q ⟨inside, fun i eq => (show i = t from eq).symm ▸ negative⟩
        ((split_forced w q).mpr ⟨⟨u, ok, fun _ y => y⟩, t, last, rfl⟩)
    obtain ⟨back, only⟩ := strip s good supported
    have eq : r.yes = s := funext fun i => propext ⟨back i, supported i⟩
    exact ⟨eq.symm ▸ good, fun u ok inside => (strip u ok inside).1,
           t, last, fun i => ⟨only i, fun e => e.symm ▸ negative⟩⟩
  · rintro ⟨good, irreducible, t, last, only⟩
    constructor
    · exact (split_forced w r).mpr
        ⟨⟨r.yes, good, fun _ y => y⟩, t, last, (only t).mpr rfl⟩
    · rintro q ⟨ys, ns⟩ force
      obtain ⟨⟨s, ok, allYes⟩, j, _, nj⟩ := (split_forced w q).mp force
      have back := irreducible s ok (fun i hi => ys i (allYes i hi))
      refine ⟨fun i hi => allYes i (back i hi), ?_⟩
      intro i ni
      have eq := ((only i).mp ni).trans ((only j).mp (ns j nj)).symm
      exact eq.symm ▸ nj

theorem refine_record (w : Windows T) (r q : Record T) (inc : Within r q) :
    Possible q (Split w) → Possible r (Split w) := by
  rintro ⟨h, ⟨yes, no⟩, split⟩
  exact ⟨h, ⟨fun i y => yes i (inc.1 i y), fun i n => no i (inc.2 i n)⟩, split⟩

theorem finite_spans (last : List Nat) (others : List (List Nat)) (P : Span Nat → Prop) :
    (∃ s, (finiteWindows last others).eligible s ∧ P s) ↔
    ∃ xs ∈ last :: others, P (fun i => i ∈ xs) := by
  constructor
  · rintro ⟨_, ⟨xs, ok, rfl⟩, hp⟩
    exact ⟨xs, ok, hp⟩
  · rintro ⟨xs, ok, hp⟩
    exact ⟨_, ⟨xs, ok, rfl⟩, hp⟩

theorem outside_exact (i : Nat) (s : List Nat) : outside i s = true ↔ i ∉ s := by
  simp only [outside, List.all_eq_true, decide_eq_true_eq]
  constructor
  · intro all inc
    exact all i inc rfl
  · intro no j hj eq
    exact no (eq.symm ▸ hj)

theorem finite_exact (last : List Nat) (others : List (List Nat)) (m : Nat → Mark) :
    let w := finiteWindows last others
    let r := notes m
    let a := outcomes last others m
    (a.neither = true ↔ Possible r (Neither w)) ∧
    (a.split = true ↔ Possible r (Split w)) ∧
    (a.both = true ↔ Possible r (Both w)) := by
  dsimp only
  rw [neither_possible, split_possible, both_possible]
  unfold B
  rw [finite_spans, finite_spans]
  simp [outcomes, OpenFor, Covers, notes, finiteWindows, outside_exact]

/-- For the three constant blocks (one, nine, one years), an interior span
    requires at least the middle block and one end. This subsumption argument
    needs no alignment of candidate spans to year boundaries. The geometry is
    supplied as assumptions, not inferred from civil dates. -/
theorem three_blocks (w : Windows Nat) (h : Span Nat)
    (terminal : ∀ i, w.last i ↔ i = 1 ∨ i = 2)
    (early : w.eligible (fun i => i = 0 ∨ i = 1))
    (geometry : ∀ s, w.eligible s → s 1 ∧ (s 0 ∨ s 2)) :
    (A w h ↔ h 1 ∧ h 2) ∧ (B w h ↔ h 1 ∧ (h 0 ∨ h 2)) := by
  have last : A w h ↔ h 1 ∧ h 2 := by
    constructor
    · intro a
      exact ⟨a 1 ((terminal 1).mpr (.inl rfl)), a 2 ((terminal 2).mpr (.inr rfl))⟩
    · rintro ⟨hm, he⟩ i hi
      rcases (terminal i).mp hi with rfl | rfl
      · exact hm
      · exact he
  refine ⟨last, ?_⟩
  constructor
  · rintro ⟨s, good, allYes⟩
    obtain ⟨mid, edge⟩ := geometry s good
    exact ⟨allYes 1 mid, edge.imp (allYes 0) (allYes 2)⟩
  · rintro ⟨mid, first | final⟩
    · refine ⟨_, early, ?_⟩
      rintro i (rfl | rfl)
      · exact first
      · exact mid
    · exact a_implies_b w h (last.mpr ⟨mid, final⟩)

/-- A possible failure of A and possible success of B need not coexist. -/
theorem shared_unknown :
    let w := finiteWindows [1, 2] [[0, 1]]
    let r := notes fun i => if i = 1 then .unknown else .yes
    Possible r (Neither w) ∧ Possible r (Both w) ∧ ¬ Possible r (Split w) := by
  dsimp only
  have e := finite_exact [1, 2] [[0, 1]] (fun i => if i = 1 then .unknown else .yes)
  exact ⟨e.1.mp (by decide), e.2.2.mp (by decide), fun split =>
    (by decide : ¬ (outcomes [1, 2] [[0, 1]]
      (fun i => if i = 1 then .unknown else .yes)).split = true) (e.2.1.mpr split)⟩

/-- A separate model for a single, permanent loss of reasonable belief.
    One cut now controls every label. Most independent completions are forbidden. -/
theorem single_loss (w : Windows Nat) (early final : Nat)
    (marks : Landmarks w early final) (c : Nat) :
    Split w (through c) ↔ early ≤ c ∧ c < final := by
  constructor
  · rintro ⟨noA, s, good, covered⟩
    obtain ⟨i, hi, required⟩ := marks.necessary s good
    exact ⟨Nat.le_trans required (covered i hi),
      Nat.lt_of_not_ge (fun le => noA (fun j hj => Nat.le_trans (marks.bound j hj) le))⟩
  · rintro ⟨le, lt⟩
    obtain ⟨s, good, covered⟩ := marks.first
    exact ⟨fun a => Nat.not_le_of_gt lt (a final marks.terminal),
           s, good, fun i hi => Nat.le_trans (covered i hi) le⟩

/-- If any cut between two reported bounds is admissible, test both
    possibility and certainty. An exactly ten-year file may have early = final. -/
theorem uncertain_loss (w : Windows Nat) (early final : Nat)
    (marks : Landmarks w early final) (lo hi : Nat) (ordered : lo ≤ hi) :
    ((∃ c, lo ≤ c ∧ c ≤ hi ∧ Split w (through c)) ↔
       early < final ∧ early ≤ hi ∧ lo < final) ∧
    ((∀ c, lo ≤ c → c ≤ hi → Split w (through c)) ↔ early ≤ lo ∧ hi < final) := by
  have cut := single_loss w early final marks
  constructor
  · constructor
    · rintro ⟨c, left, right, split⟩
      obtain ⟨enough, short⟩ := (cut c).mp split
      exact ⟨Nat.lt_of_le_of_lt enough short, Nat.le_trans enough right,
             Nat.lt_of_le_of_lt left short⟩
    · rintro ⟨space, enough, short⟩
      cases Nat.le_total early lo with
      | inl le => exact ⟨lo, Nat.le_refl _, ordered, (cut lo).mpr ⟨le, short⟩⟩
      | inr le => exact ⟨early, le, enough, (cut early).mpr ⟨Nat.le_refl _, space⟩⟩
  · constructor
    · intro all
      exact ⟨((cut lo).mp (all lo (Nat.le_refl _) ordered)).1,
             ((cut hi).mp (all hi ordered (Nat.le_refl _))).2⟩
    · rintro ⟨enough, short⟩ c left right
      exact (cut c).mpr ⟨Nat.le_trans enough left, Nat.lt_of_le_of_lt right short⟩

/-- A catalogue can discard spans without changing B on any completion
    precisely when each feasible original span, together with the already
    supported facts, suffices for a retained span. All facts live on the
    same labels. No new spans may be introduced. -/
theorem compression_exact (w v : Windows T) (r : Record T)
    (kept : ∀ s, v.eligible s → w.eligible s) :
    (∀ h, Fits r h → (B w h ↔ B v h)) ↔
      ∀ s, w.eligible s → OpenFor r s →
        ∃ u, v.eligible u ∧ ∀ i, u i → r.yes i ∨ s i := by
  constructor
  · intro safe s good available
    let least : Span T := fun i => r.yes i ∨ s i
    have fits : Fits r least := by
      refine ⟨fun _ y => .inl y, ?_⟩
      intro i n active
      exact active.elim (fun y => r.consistent i y n) (fun hi => available i hi n)
    exact (safe least fits).mp ⟨s, good, fun _ hi => .inr hi⟩
  · rintro contains h ⟨yes, no⟩
    constructor
    · rintro ⟨s, good, hs⟩
      obtain ⟨u, retained, cover⟩ := contains s good (fun i hi n => no i n (hs i hi))
      exact ⟨u, retained, fun i hi => (cover i hi).elim (yes i) (hs i)⟩
    · rintro ⟨s, retained, hs⟩
      exact ⟨s, kept s retained, hs⟩

/-- Keeping only the final span implements A. It preserves B on the whole
    file just when there is no possible history separating the readings. -/
theorem truncation (w : Windows T) (r : Record T) :
    (∀ h, B (suffixOnly w) h ↔ A w h) ∧
    ((∀ h, Fits r h → (B w h ↔ B (suffixOnly w) h)) ↔ ¬ Possible r (Split w)) := by
  have same (h : Span T) : B (suffixOnly w) h ↔ A w h := by
    constructor
    · rintro ⟨s, good, hs⟩
      have eq : s = w.last := good
      unfold A
      exact eq ▸ hs
    · intro a
      exact ⟨w.last, rfl, a⟩
  refine ⟨same, ?_⟩
  constructor
  · rintro safe ⟨h, fits, na, b⟩
    exact na ((same h).mp ((safe h fits).mp b))
  · intro exclude h fits
    constructor
    · intro b
      exact (same h).mpr (Classical.byContradiction (fun na => exclude ⟨h, fits, na, b⟩))
    · exact fun bv => a_implies_b w h ((same h).mp bv)

end Lexfold.Boundary
