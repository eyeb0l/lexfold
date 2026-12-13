import Init

/-!
Twelve hypothetical date checks. One fixed list must separate every pair.
A day is a natural number. D is the appointed day and C, C+1 are the two
inclusive cut-offs. No other condition on an application is modelled.
-/

namespace Lexfold.Windows

structure Dates where
  applied : Nat
  granted : Nat
  enquiry : Nat
  full : Nat
  decision : Nat

/-- q requires the enquiry to precede the full application, r the full
application to precede the decision. A false flag allows the same day. -/
def ordered (D : Nat) (q r : Bool) (x : Dates) : Prop :=
  x.applied ≤ x.granted ∧ x.granted ≤ x.enquiry ∧ D ≤ x.enquiry ∧
  x.enquiry + q.toNat ≤ x.full ∧ x.full + r.toNat ≤ x.decision

inductive Ordinary where
  | application | grant
  deriving DecidableEq

inductive Event where
  | enquiry | full | decision
  deriving DecidableEq

inductive Limit where
  | first | second
  deriving DecidableEq

structure Rule where
  ordinary : Ordinary
  event : Event
  limit : Limit
  deriving DecidableEq

def answer (D C : Nat) (t : Rule) (x : Dates) : Bool :=
  let old := match t.ordinary with
    | .application => x.applied
    | .grant => x.granted
  let later := match t.event with
    | .enquiry => x.enquiry
    | .full => x.full
    | .decision => x.decision
  let last := match t.limit with
    | .first => C
    | .second => C + 1
  decide (old < D ∧ later ≤ last)

def separates {α : Type} (test : Rule → α → Bool) (xs : List α) : Prop :=
  ∀ s t : Rule, s ≠ t → ∃ x ∈ xs, test s x ≠ test t x

def works (D C : Nat) (q r : Bool) (xs : List Dates) : Prop :=
  (∀ x ∈ xs, ordered D q r x) ∧ separates (answer D C) xs

/-- The first digit records whether both ordinary dates, just the application
or neither precede D. Each other digit records which cut-offs the date meets. -/
structure Code where
  old : Nat
  enquiry : Nat
  full : Nat
  decision : Nat
  deriving DecidableEq

def band (C n : Nat) : Nat := if n ≤ C then 0 else if n = C + 1 then 1 else 2

def encode (D C : Nat) (x : Dates) : Code :=
  ⟨if x.granted < D then 0 else if x.applied < D then 1 else 2,
   band C x.enquiry, band C x.full, band C x.decision⟩

def readCode (t : Rule) (b : Code) : Bool :=
  let ordinary := match t.ordinary with
    | .application => 1
    | .grant => 0
  let event := match t.event with
    | .enquiry => b.enquiry
    | .full => b.full
    | .decision => b.decision
  let limit := match t.limit with
    | .first => 0
    | .second => 1
  decide (b.old ≤ ordinary ∧ event ≤ limit)

/-- The middle band is a single day. A strict step cannot stay there. -/
def allowed (q r : Bool) (b : Code) : Prop :=
  b.old ≤ 2 ∧ b.enquiry ≤ b.full ∧ b.full ≤ b.decision ∧ b.decision ≤ 2 ∧
  (b.enquiry = 1 → b.full = 1 → q = false) ∧
  (b.full = 1 → b.decision = 1 → r = false)

private theorem bands (C a b : Nat) (gap : Bool) (h : a + gap.toNat ≤ b) :
    band C a ≤ band C b ∧ (band C a = 1 → band C b = 1 → gap = false) := by
  cases gap <;> simp [band] at * <;> grind

theorem preserve_order (D C : Nat) (q r : Bool) (x : Dates) (h : ordered D q r x) :
    allowed q r (encode D C x) := by
  obtain ⟨_, _, _, he, hf⟩ := h
  obtain ⟨a, b⟩ := bands C _ _ q he
  obtain ⟨u, v⟩ := bands C _ _ r hf
  refine ⟨?_, a, u, ?_, b, v⟩
  · simp [encode]; grind
  · simp [encode, band]; grind

theorem preserve_answer (D C : Nat) (t : Rule) (x : Dates) (h : x.applied ≤ x.granted) :
    answer D C t x = readCode t (encode D C x) := by
  obtain ⟨a, b, c⟩ := t
  cases a <;> cases b <;> cases c <;> simp [answer, readCode, encode, band] <;> grind

theorem preserve_lists (D C : Nat) (xs : List Dates)
    (h : ∀ x ∈ xs, x.applied ≤ x.granted) :
    separates (answer D C) xs ↔ separates readCode (xs.map (encode D C)) := by
  constructor
  · intro sep s t ne
    obtain ⟨x, hx, diff⟩ := sep s t ne
    rw [preserve_answer D C s x (h x hx), preserve_answer D C t x (h x hx)] at diff
    exact ⟨_, List.mem_map_of_mem hx, diff⟩
  · intro sep s t ne
    obtain ⟨b, hb, diff⟩ := sep s t ne
    obtain ⟨x, hx, rfl⟩ := List.mem_map.mp hb
    refine ⟨x, hx, ?_⟩
    rwa [preserve_answer D C s x (h x hx), preserve_answer D C t x (h x hx)]

/-- The two ordinary-date checks on the earliest decision cut-off can
disagree only on 1000. This also gives the least possible time available. -/
theorem ordinary_contrast (D C : Nat) (q r : Bool) (xs : List Dates)
    (h : works D C q r xs) :
    (⟨1,0,0,0⟩ : Code) ∈ xs.map (encode D C) ∧ 0 < D ∧ D + q.toNat + r.toNat ≤ C := by
  obtain ⟨x, hx, diff⟩ := h.2 ⟨.application, .decision, .first⟩
    ⟨.grant, .decision, .first⟩ (by decide)
  have order := h.1 x hx
  simp [answer] at diff
  unfold ordered at order
  refine ⟨List.mem_map.mpr ⟨x, hx, ?_⟩, by grind, by grind⟩
  simp [encode, band]
  grind

/-- Count occurrences of a group of codes, allowing repeated rows. -/
private def tally (xs group : List Code) : Nat :=
  (group.map (fun b => xs.count b)).sum

private theorem tally_bound (xs group : List Code) (nodup : group.Nodup) :
    tally xs group ≤ xs.length := by
  induction xs with
  | nil => simp [tally, List.sum_eq_zero_iff_forall_eq_nat]
  | cons x xs ih =>
    have add (ys : List Code) : tally (x :: xs) ys = tally xs ys + ys.count x := by
      induction ys with
      | nil => rfl
      | cons y ys inner =>
        simp only [tally, List.map_cons, List.sum_cons, List.count_cons, beq_iff_eq] at *
        by_cases eq : x = y
        · subst y; simp; omega
        · simp [eq, Ne.symm eq]; omega
    rw [add, nodup.count, List.length_cons]
    split <;> omega

/-- To lower-bound a tally it suffices to exhibit a pair of checks
that cannot disagree anywhere else on the allowed rows. -/
private theorem hit {q r : Bool} {xs : List Code} (ok : ∀ b ∈ xs, allowed q r b)
    (sep : separates readCode xs) (s t : Rule) (ne : s ≠ t) (group : List Code)
    (only : ∀ b, allowed q r b → readCode s b ≠ readCode t b → b ∈ group) :
    0 < tally xs group := by
  obtain ⟨b, hb, diff⟩ := sep s t ne
  exact List.sum_pos_iff_exists_pos_nat.mpr
    ⟨xs.count b, List.mem_map.mpr ⟨b, only b (ok b hb) diff, rfl⟩, List.count_pos_iff.mpr hb⟩

/-- The three disjoint groups among rows where the ordinary grant is early. -/
def left : List Code := [⟨0,0,0,1⟩, ⟨0,0,0,2⟩]
def centre : List Code := [⟨0,0,1,1⟩, ⟨0,0,1,2⟩, ⟨0,1,1,1⟩, ⟨0,1,1,2⟩]
def right : List Code := [⟨0,0,2,2⟩, ⟨0,1,2,2⟩]

private theorem three_groups (q r : Bool) (xs : List Code)
    (ok : ∀ b ∈ xs, allowed q r b) (sep : separates readCode xs) :
    0 < tally xs left ∧ 0 < tally xs centre ∧ 0 < tally xs right := by
  refine ⟨hit ok sep ⟨.grant, .full, .first⟩ ⟨.grant, .decision, .first⟩ (by decide) _ ?_,
          hit ok sep ⟨.grant, .full, .first⟩ ⟨.grant, .full, .second⟩ (by decide) _ ?_,
          hit ok sep ⟨.grant, .enquiry, .second⟩ ⟨.grant, .full, .second⟩ (by decide) _ ?_⟩
  all_goals
    rintro ⟨o, e, f, d⟩ h diff
    simp [allowed, readCode, left, centre, right] at h diff ⊢
    grind

-- For example, the first and last cut-offs on the decision differ only
-- on 0001, 0011 or 0111. A strict last step leaves just 0001.
private theorem extra_pairs (q r : Bool) (xs : List Code)
    (ok : ∀ b ∈ xs, allowed q r b) (sep : separates readCode xs) :
    0 < tally xs [⟨0,0,0,1⟩, ⟨0,0,1,1⟩, ⟨0,1,1,1⟩] ∧
    0 < tally xs [⟨0,0,0,2⟩, ⟨0,0,1,1⟩, ⟨0,1,1,1⟩] ∧
    0 < tally xs [⟨0,0,0,2⟩, ⟨0,0,1,2⟩, ⟨0,1,1,2⟩] ∧
    0 < tally xs [⟨0,0,2,2⟩, ⟨0,0,1,1⟩, ⟨0,0,1,2⟩] ∧
    0 < tally xs [⟨0,0,2,2⟩, ⟨0,1,1,1⟩, ⟨0,1,1,2⟩] ∧
    0 < tally xs [⟨0,1,2,2⟩, ⟨0,1,1,1⟩, ⟨0,1,1,2⟩] := by
  refine ⟨hit ok sep ⟨.grant, .decision, .first⟩ ⟨.grant, .decision, .second⟩ (by decide) _ ?_,
          hit ok sep ⟨.grant, .full, .first⟩ ⟨.grant, .decision, .second⟩ (by decide) _ ?_,
          hit ok sep ⟨.grant, .full, .second⟩ ⟨.grant, .decision, .second⟩ (by decide) _ ?_,
          hit ok sep ⟨.grant, .enquiry, .first⟩ ⟨.grant, .full, .first⟩ (by decide) _ ?_,
          hit ok sep ⟨.grant, .enquiry, .first⟩ ⟨.grant, .full, .second⟩ (by decide) _ ?_,
          hit ok sep ⟨.grant, .enquiry, .first⟩ ⟨.grant, .enquiry, .second⟩ (by decide) _ ?_⟩
  all_goals
    rintro ⟨o, e, f, d⟩ h diff
    simp [allowed, readCode] at h diff ⊢
    grind

/-- One ordinary-date contrast, two changes of event and one row with
the full application on the middle day, plus one more per strict step. -/
def basis (q r : Bool) : List Code :=
  [⟨1,0,0,0⟩, ⟨0,0,0,2⟩, ⟨0,0,2,2⟩, ⟨0, if q then 0 else 1, 1, if r then 2 else 1⟩] ++
  (if q then [⟨0,1,2,2⟩] else []) ++ (if r then [⟨0,0,0,1⟩] else [])

/-- These rows are forced even if there is no limit on list length. -/
def essential (q r : Bool) : List Code :=
  [⟨1,0,0,0⟩] ++ (if r then left else []) ++ (if q then right else []) ++
  (if q && r then [⟨0,0,1,2⟩] else [])

private theorem count_groups (q r : Bool) (xs : List Code)
    (ok : ∀ b ∈ xs, allowed q r b) (sep : separates readCode xs)
    (old : (⟨1,0,0,0⟩ : Code) ∈ xs) :
    4 + q.toNat + r.toNat ≤ xs.length ∧
    (xs.length = 4 + q.toNat + r.toNat → basis q r ⊆ xs) ∧ essential q r ⊆ xs := by
  -- These nine codes are distinct. Extra rows, even duplicates, use budget.
  have total := tally_bound xs (⟨1,0,0,0⟩ :: (left ++ centre ++ right)) (by decide)
  have main := three_groups q r xs ok sep
  have extra := extra_pairs q r xs ok sep
  have blocked (b : Code) (bad : ¬allowed q r b) : xs.count b = 0 :=
    List.count_eq_zero_of_not_mem (fun hb => bad (ok b hb))
  have noQ : q = true → xs.count ⟨0,1,1,1⟩ = 0 ∧ xs.count ⟨0,1,1,2⟩ = 0 := by
    intro eq
    exact ⟨blocked _ (by simp [allowed, eq]), blocked _ (by simp [allowed, eq])⟩
  have noR : r = true → xs.count ⟨0,0,1,1⟩ = 0 ∧ xs.count ⟨0,1,1,1⟩ = 0 := by
    intro eq
    exact ⟨blocked _ (by simp [allowed, eq]), blocked _ (by simp [allowed, eq])⟩
  -- At equality there is one centre row. Without 0002 the second and third
  -- extra pairs would need two different centre rows. The fourth and fifth
  -- do the same for 0022. The first and sixth then fix the centre row.
  simp [tally, left, centre, right] at total main extra
  have pos := List.count_pos_iff.mpr old
  cases q <;> cases r <;>
    simp [basis, essential, left, right, ← List.count_pos_iff] at noQ noR ⊢ <;> omega

private theorem exact_cover (xs ys : List Code) (unique : xs.Nodup)
    (sub : xs ⊆ ys) (size : xs.length = ys.length) : xs.Perm ys := by
  induction xs generalizing ys with
  | nil => cases ys <;> simp_all
  | cons x xs ih =>
    obtain ⟨fresh, rest⟩ := List.nodup_cons.mp unique
    obtain ⟨hx, tail⟩ := List.cons_subset.mp sub
    apply List.cons_perm_iff_perm_erase.mpr
    refine ⟨hx, ih _ rest ?_ ?_⟩
    · intro y hy
      have ne : y ≠ x := fun eq => fresh (eq ▸ hy)
      exact (List.mem_erase_of_ne ne).mpr (tail hy)
    · simp [hx, ← size]

private theorem necessary (D C : Nat) (q r : Bool) (xs : List Dates)
    (h : works D C q r xs) :
    4 + q.toNat + r.toNat ≤ xs.length ∧
    (xs.length = 4 + q.toNat + r.toNat → basis q r ⊆ xs.map (encode D C)) ∧
    essential q r ⊆ xs.map (encode D C) := by
  have ok : ∀ b ∈ xs.map (encode D C), allowed q r b := by
    intro b hb
    obtain ⟨x, hx, rfl⟩ := List.mem_map.mp hb
    exact preserve_order D C q r x (h.1 x hx)
  have sep := (preserve_lists D C xs (fun x hx => (h.1 x hx).1)).mp h.2
  simpa only [List.length_map] using
    count_groups q r _ ok sep (ordinary_contrast D C q r xs h).1

/-- All lists, any order and repetitions. Equality fixes every code,
including multiplicity, even though the dates themselves need not be unique. -/
theorem minimum_shape (D C : Nat) (q r : Bool) (xs : List Dates)
    (h : works D C q r xs) :
    4 + q.toNat + r.toNat ≤ xs.length ∧
    (xs.length = 4 + q.toNat + r.toNat → (xs.map (encode D C)).Perm (basis q r)) := by
  have bounds := necessary D C q r xs h
  refine ⟨bounds.1, fun size => (exact_cover _ _ ?_ (bounds.2.1 size) ?_).symm⟩
  · cases q <;> cases r <;> decide
  · rw [List.length_map, size]
    cases q <;> cases r <;> rfl

def rules : List Rule :=
  [.application, .grant].flatMap fun a =>
    [.full, .enquiry, .decision].flatMap fun b =>
      [⟨a,b,.first⟩, ⟨a,b,.second⟩]

private theorem complete (t : Rule) : t ∈ rules := by
  obtain ⟨a,b,c⟩ := t
  cases a <;> cases b <;> cases c <;> decide

private theorem check_all (xs : List Code)
    (h : ∀ s ∈ rules, ∀ t ∈ rules, s ≠ t → ∃ x ∈ xs, readCode s x ≠ readCode t x) :
    separates readCode xs :=
  fun s t => h s (complete s) t (complete t)

theorem sufficient (q r : Bool) (xs : List Code) (sub : basis q r ⊆ xs) :
    separates readCode xs := by
  have sep : separates readCode (basis q r) := by
    apply check_all
    cases q <;> cases r <;> decide
  intro s t ne
  obtain ⟨x, hx, diff⟩ := sep s t ne
  exact ⟨x, sub hx, diff⟩

/-- Place each event in its band. In the two wide bands the offset i
counts the strict steps already taken. The middle band has no slack. -/
def place (D C i digit : Nat) : Nat :=
  if digit = 0 then D + i else if digit = 1 then C + 1 else C + 2 + i

def realise (D C : Nat) (q r : Bool) (b : Code) : Dates :=
  ⟨if b.old = 2 then D else D - 1,
   if b.old = 0 then D - 1 else D,
   place D C 0 b.enquiry,
   place D C q.toNat b.full,
   place D C (q.toNat + r.toNat) b.decision⟩

private theorem place_band (D C i a : Nat) (space : D + i ≤ C) (digit : a ≤ 2) :
    band C (place D C i a) = a := by
  unfold band place
  grind

private theorem place_step (D C i a b : Nat) (gap : Bool) (space : D + i + gap.toNat ≤ C)
    (le : a ≤ b) (single : a = 1 → b = 1 → gap = false) :
    place D C i a + gap.toNat ≤ place D C (i + gap.toNat) b := by
  unfold place
  cases gap <;> simp at * <;> grind

/-- The code restrictions are exact throughout the stated range of dates. -/
theorem realise_code (D C : Nat) (q r : Bool) (day : 0 < D)
    (space : D + q.toNat + r.toNat ≤ C) (b : Code) (ok : allowed q r b) :
    ordered D q r (realise D C q r b) ∧ encode D C (realise D C q r b) = b := by
  obtain ⟨o,e,f,d⟩ := b
  obtain ⟨ho, he, hf, hd, one, two⟩ := ok
  change o ≤ 2 at ho
  change e ≤ f at he
  change f ≤ d at hf
  change d ≤ 2 at hd
  have early := place_step D C 0 e f q (by omega) he one
  have late := place_step D C q.toNat f d r space hf two
  constructor
  · simp only [ordered, realise]
    simp only [Nat.zero_add] at early
    refine ⟨?_, ?_, ?_, early, late⟩ <;> grind [place]
  · simp only [encode, realise, Code.mk.injEq]
    exact ⟨by grind, place_band D C 0 e (by omega) (by omega),
           place_band D C q.toNat f (by omega) (by omega),
           place_band D C _ d (by omega) hd⟩

private theorem realise_list (D C : Nat) (q r : Bool) (day : 0 < D)
    (space : D + q.toNat + r.toNat ≤ C) (bs : List Code)
    (ok : ∀ b ∈ bs, allowed q r b) (sep : separates readCode bs) :
    let xs := bs.map (realise D C q r)
    works D C q r xs ∧ xs.map (encode D C) = bs := by
  have placed (b) (hb : b ∈ bs) := realise_code D C q r day space b (ok b hb)
  have order : ∀ x ∈ bs.map (realise D C q r), ordered D q r x := by
    intro x hx
    obtain ⟨b, hb, rfl⟩ := List.mem_map.mp hx
    exact (placed b hb).1
  have codes : (bs.map (realise D C q r)).map (encode D C) = bs := by
    rw [List.map_map]
    exact List.map_congr_left (g := id) (fun b hb => (placed b hb).2) |>.trans (List.map_id _)
  refine ⟨⟨order, (preserve_lists D C _ (fun x hx => (order x hx).1)).mpr ?_⟩, codes⟩
  rwa [codes]

def battery (D C : Nat) (q r : Bool) : List Dates :=
  (basis q r).map (realise D C q r)

theorem witness (D C : Nat) (q r : Bool) (day : 0 < D)
    (space : D + q.toNat + r.toNat ≤ C) :
    works D C q r (battery D C q r) ∧
    (battery D C q r).map (encode D C) = basis q r ∧
    (battery D C q r).length = 4 + q.toNat + r.toNat := by
  have ok : ∀ b ∈ basis q r, allowed q r b := by
    cases q <;> cases r <;> unfold allowed <;> decide
  have w := realise_list D C q r day space _ ok (sufficient q r _ (fun _ h => h))
  refine ⟨w.1, w.2, ?_⟩
  unfold battery
  rw [List.length_map]
  cases q <;> cases r <;> rfl

/-- A budget n suffices exactly under these three inequalities. -/
theorem feasible (D C : Nat) (q r : Bool) (n : Nat) :
    (∃ xs : List Dates, works D C q r xs ∧ xs.length ≤ n) ↔
    0 < D ∧ D + q.toNat + r.toNat ≤ C ∧ 4 + q.toNat + r.toNat ≤ n := by
  constructor
  · rintro ⟨xs, h, size⟩
    obtain ⟨_, day, space⟩ := ordinary_contrast D C q r xs h
    exact ⟨day, space, Nat.le_trans (minimum_shape D C q r xs h).1 size⟩
  · rintro ⟨day, space, budget⟩
    obtain ⟨ok, _, size⟩ := witness D C q r day space
    exact ⟨_, ok, size ▸ budget⟩

/-- D is 30 October 2024. The cut-offs are 29 and 30 April 2025. -/
theorem april (n : Nat) :
    ((∃ xs, works 739189 739370 false false xs ∧ xs.length ≤ n) ↔ 4 ≤ n) ∧
    ((∃ xs, works 739189 739370 false true xs ∧ xs.length ≤ n) ↔ 5 ≤ n) ∧
    ((∃ xs, works 739189 739370 true false xs ∧ xs.length ≤ n) ↔ 5 ≤ n) ∧
    ((∃ xs, works 739189 739370 true true xs ∧ xs.length ≤ n) ↔ 6 ≤ n) := by
  simp [feasible]

/-- A longer list need not contain every code forced at the minimum. -/
theorem alternative (D C : Nat) (day : 0 < D) (space : D ≤ C) :
    ∃ xs, works D C false false xs ∧ xs.map (encode D C) =
      [⟨0,0,0,1⟩, ⟨0,0,1,1⟩, ⟨0,0,1,2⟩, ⟨0,1,1,2⟩, ⟨0,1,2,2⟩, ⟨1,0,0,0⟩] := by
  refine ⟨_, realise_list D C false false day space _ ?_ ?_⟩
  · unfold allowed
    decide
  · apply check_all
    decide

private instance (q r : Bool) (b : Code) : Decidable (allowed q r b) := by
  unfold allowed
  infer_instance

private def substitutes (q r : Bool) (b : Code) : List Code :=
  (⟨1,0,0,0⟩ :: (left ++ centre ++ right)).filter (fun x => decide (allowed q r x ∧ x ≠ b))

-- Any candidate that is absent from the basis is already optional.
-- For each remaining nonessential row, exhibit a list that omits it.
private theorem can_omit (q r : Bool) :
    ∀ b ∈ basis q r, b ∉ essential q r →
      ∀ s ∈ rules, ∀ t ∈ rules, s ≠ t →
        ∃ x ∈ substitutes q r b, readCode s x ≠ readCode t x := by
  cases q <;> cases r <;> decide

theorem indispensable (D C : Nat) (q r : Bool) (day : 0 < D)
    (space : D + q.toNat + r.toNat ≤ C) (b : Code) :
    (∀ xs, works D C q r xs → b ∈ xs.map (encode D C)) ↔ b ∈ essential q r := by
  constructor
  · intro every
    obtain ⟨ok, codes, _⟩ := witness D C q r day space
    have member : b ∈ basis q r := codes ▸ every _ ok
    apply Decidable.byContradiction
    intro absent
    have valid (x) (hx : x ∈ substitutes q r b) : allowed q r x ∧ x ≠ b :=
      of_decide_eq_true (List.mem_filter.mp hx).2
    have sep := check_all _ (can_omit q r b member absent)
    obtain ⟨other, shape⟩ := realise_list D C q r day space _ (fun x hx => (valid x hx).1) sep
    exact (valid b (shape ▸ every _ other)).2 rfl
  · intro hb xs h
    exact (necessary D C q r xs h).2.2 hb

/-- List every admissible code, including rows on which all checks agree. -/
def catalogue (q r : Bool) : List Code :=
  let digits := List.range 3
  let candidates := digits.flatMap fun o => digits.flatMap fun e =>
    digits.flatMap fun f => digits.map fun d => Code.mk o e f d
  candidates.filter (fun b => decide (allowed q r b))

theorem catalogue_exact (D C : Nat) (q r : Bool) (day : 0 < D)
    (space : D + q.toNat + r.toNat ≤ C) (b : Code) :
    b ∈ catalogue q r ↔ ∃ x, ordered D q r x ∧ encode D C x = b := by
  constructor
  · intro h
    exact ⟨_, realise_code D C q r day space b (of_decide_eq_true (List.mem_filter.mp h).2)⟩
  · rintro ⟨x, hx, rfl⟩
    have ok := preserve_order D C q r x hx
    apply List.mem_filter.mpr
    refine ⟨?_, decide_eq_true ok⟩
    generalize encode D C x = b at ok ⊢
    obtain ⟨o,e,f,d⟩ := b
    simp only [allowed] at ok
    simp only [List.mem_flatMap, List.mem_map, List.mem_range]
    exact ⟨o, by omega, e, by omega, f, by omega, d, by omega, rfl⟩

def informative (q r : Bool) : List (List Bool) :=
  let signatures := (catalogue q r).map fun b => rules.map fun t => readCode t b
  signatures.filter fun row => row.contains true && row.contains false

def counts (q r : Bool) (n m : Nat) : Prop :=
  (catalogue q r).Nodup ∧ (catalogue q r).length = n ∧
  (informative q r).Nodup ∧ (informative q r).length = m

theorem class_totals :
    counts false false 30 17 ∧ counts false true 24 13 ∧
    counts true false 24 13 ∧ counts true true 21 11 := by
  unfold counts
  decide

end Lexfold.Windows
