import Init

/-!
One entry for each judgment, with a fixed search decision and one of three
readings. A choice keeps the positive entries in their original order.
Each unresolved entry can be kept or dropped independently.
-/

namespace Lexfold.Fractions

structure Judgment where
  key : Nat
  reading : Option Bool  -- some true is in, some false is out, none is unresolved

abbrev Search := Judgment → Bool

/-- The second list contains exactly the judgments counted as positive. -/
inductive Choice : List Judgment → List Judgment → Prop where
  | nil : Choice [] []
  | drop {x xs ys} (ok : x.reading ≠ some true) (rest : Choice xs ys) :
      Choice (x :: xs) ys
  | keep {x xs ys} (ok : x.reading ≠ some false) (rest : Choice xs ys) :
      Choice (x :: xs) (x :: ys)

def Feasible (xs ys : List Judgment) : Prop := Choice xs ys ∧ 0 < ys.length

/-- Definite hits and misses, then unresolved hits and misses. -/
structure Cells where
  h : Nat
  m : Nat
  u : Nat
  v : Nat
  deriving DecidableEq

def cells (xs : List Judgment) (s : Search) : Cells :=
  ⟨xs.countP (fun x => x.reading == some true && s x),
   xs.countP (fun x => x.reading == some true && !s x),
   xs.countP (fun x => x.reading == none && s x),
   xs.countP (fun x => x.reading == none && !s x)⟩

def Within (c : Cells) (a b : Nat) : Prop :=
  c.h ≤ a ∧ a ≤ c.h + c.u ∧ c.m ≤ b ∧ b ≤ c.m + c.v

def Reached (xs : List Judgment) (s : Search) (a b : Nat) : Prop :=
  ∃ ys, Choice xs ys ∧ ys.countP s = a ∧ ys.length = a + b

private theorem step (x : Judgment) (xs : List Judgment) (s : Search) (a b : Nat) :
    Reached (x :: xs) s a b ↔
     (x.reading ≠ some true ∧ Reached xs s a b) ∨
     (x.reading ≠ some false ∧
        if s x then 0 < a ∧ Reached xs s (a - 1) b
        else 0 < b ∧ Reached xs s a (b - 1)) := by
  constructor
  · rintro ⟨ys, pick, hits, size⟩
    cases pick with
    | drop ok rest => exact .inl ⟨ok, _, rest, hits, size⟩
    | @keep _ _ tail ok rest =>
      have count := List.countP_le_length (p := s) (l := tail)
      refine .inr ⟨ok, ?_⟩
      cases hx : s x <;> simp [hx] at hits size ⊢
      · exact ⟨by omega, _, rest, hits, by omega⟩
      · exact ⟨by omega, _, rest, by omega, by omega⟩
  · rintro (⟨ok, ys, pick, hits, size⟩ | ⟨ok, h⟩)
    · exact ⟨ys, .drop ok pick, hits, size⟩
    · cases hx : s x <;> simp [hx] at h <;>
        obtain ⟨pos, ys, pick, hits, size⟩ := h <;>
        exact ⟨x :: ys, .keep ok pick, by simp [hx, hits] <;> omega, by simp; omega⟩

/-- The two count ranges form a full integer rectangle, including (0,0)
when that choice is allowed. No share is yet attached to that pair. -/
theorem rectangle (xs : List Judgment) (s : Search) (a b : Nat) :
    Reached xs s a b ↔ Within (cells xs s) a b := by
  induction xs generalizing a b with
  | nil =>
    constructor
    · rintro ⟨ys, pick, hits, size⟩
      cases pick
      simp [Within, cells] at *
      omega
    · intro h
      simp [Within, cells] at h
      exact ⟨[], .nil, by simp; omega, by simp; omega⟩
  | cons x xs ih =>
    rw [step]
    simp only [ih, Within, cells, List.countP_cons]
    cases x.reading with
    | none => cases s x <;> simp <;> omega
    | some val => cases val <;> cases s x <;> simp <;> omega

def Cells.possible (c : Cells) : Nat := c.h + c.m + c.u + c.v

private theorem coordinates (xs ys : List Judgment) (s : Search) (pick : Choice xs ys) :
    Within (cells xs s) (ys.countP s) (ys.length - ys.countP s) :=
  (rectangle xs s _ _).mp ⟨ys, pick, rfl, (Nat.add_sub_of_le List.countP_le_length).symm⟩

theorem nonempty (xs : List Judgment) (s : Search) :
    (∃ ys, Feasible xs ys) ↔ 0 < (cells xs s).possible := by
  unfold Cells.possible
  constructor
  · rintro ⟨ys, pick, pos⟩
    have h := coordinates xs ys s pick
    unfold Within at h
    omega
  · intro h
    let c := cells xs s
    obtain ⟨ys, pick, _, size⟩ := (rectangle xs s (c.h + c.u) (c.m + c.v)).mpr
      (by change Within c _ _; unfold Within; omega)
    change 0 < c.h + c.m + c.u + c.v at h
    exact ⟨ys, pick, by omega⟩

/-- Numerator and denominator, left unreduced to record the actual counts. -/
abbrev Share := Nat × Nat

/-- When the usual minimiser is empty, every possible positive is a hit. -/
def Cells.lower (c : Cells) : Share :=
  if c.h + c.m + c.v = 0 then (c.u, c.u) else (c.h, c.h + (c.m + c.v))

/-- When the usual maximiser is empty, every possible positive is a miss. -/
def Cells.upper (c : Cells) : Share :=
  if c.h + c.u + c.m = 0 then (0, c.v) else (c.h + c.u, c.h + c.u + c.m)

/-- For a fixed choice the denominator is always the size of that choice.
Both ends must actually occur, with the indicated counts. -/
def Sharp (xs : List Judgment) (n : List Judgment → Nat) (lo hi : Share) : Prop :=
  (∀ ys, Feasible xs ys →
    lo.1 * ys.length ≤ n ys * lo.2 ∧ n ys * hi.2 ≤ hi.1 * ys.length) ∧
  (∃ ys, Feasible xs ys ∧ n ys = lo.1 ∧ ys.length = lo.2) ∧
  (∃ ys, Feasible xs ys ∧ n ys = hi.1 ∧ ys.length = hi.2)

private theorem compare (a b c d : Nat) (hits : a ≤ c) (misses : d ≤ b) :
    a * (c + d) ≤ c * (a + b) := by
  rw [Nat.mul_add, Nat.mul_add, Nat.mul_comm a c]
  exact Nat.add_le_add_left (Nat.mul_le_mul hits misses) _

private theorem bounds (c : Cells) (a b : Nat) (ok : Within c a b) :
    c.lower.1 * (a + b) ≤ a * c.lower.2 ∧ a * c.upper.2 ≤ c.upper.1 * (a + b) := by
  obtain ⟨ah, au, bm, bv⟩ := ok
  constructor
  · unfold Cells.lower
    split
    · have : b = 0 := by omega
      simp [this, Nat.mul_comm]
    · exact compare _ _ _ _ ah bv
  · unfold Cells.upper
    split
    · have : a = 0 := by omega
      simp [this]
    · exact compare _ _ _ _ au bm

private theorem attain (xs : List Judgment) (s : Search) (q : Share)
    (ok : Within (cells xs s) q.1 (q.2 - q.1) ∧ q.1 ≤ q.2 ∧ 0 < q.2) :
    ∃ ys, Feasible xs ys ∧ ys.countP s = q.1 ∧ ys.length = q.2 := by
  obtain ⟨inside, le, pos⟩ := ok
  obtain ⟨ys, pick, hits, size⟩ := (rectangle xs s _ _).mpr inside
  rw [Nat.add_sub_of_le le] at size
  exact ⟨ys, ⟨pick, by omega⟩, hits, size⟩

theorem sharp (xs : List Judgment) (s : Search) (possible : 0 < (cells xs s).possible) :
    Sharp xs (fun ys => ys.countP s) (cells xs s).lower (cells xs s).upper := by
  unfold Cells.possible at possible
  refine ⟨?_, attain xs s _ ?_, attain xs s _ ?_⟩
  · rintro ys ⟨pick, _⟩
    have h := bounds _ _ _ (coordinates xs ys s pick)
    rw [Nat.add_sub_of_le List.countP_le_length] at h
    exact h
  · unfold Cells.lower
    split <;> simp [Within] <;> omega
  · unfold Cells.upper
    split <;> simp [Within] <;> omega

def Nested (xs : List Judgment) (narrow wide : Search) : Prop :=
  ∀ x ∈ xs, narrow x = true → wide x = true

def extra (narrow wide : Search) (x : Judgment) : Bool := wide x && !narrow x

/-- The two searches use the very same positive list. -/
theorem split_hits (xs ys : List Judgment) (narrow wide : Search)
    (nested : Nested xs narrow wide) (pick : Choice xs ys) :
    ys.countP wide = ys.countP narrow + ys.countP (extra narrow wide) := by
  induction pick with
  | nil => simp
  | @drop x xs ys _ _ ih => exact ih (fun y hy => nested y (by simp [hy]))
  | @keep x xs ys _ _ ih =>
    have tail := ih (fun y hy => nested y (by simp [hy]))
    have head := nested x (by simp)
    cases n : narrow x <;> cases w : wide x <;>
      simp [extra, n, w] at head ⊢ <;> omega

theorem gain (xs : List Judgment) (narrow wide : Search) (nested : Nested xs narrow wide)
    (possible : 0 < (cells xs (extra narrow wide)).possible) :
    Sharp xs (fun ys => ys.countP wide - ys.countP narrow)
      (cells xs (extra narrow wide)).lower (cells xs (extra narrow wide)).upper := by
  have difference (ys : List Judgment) (ok : Feasible xs ys) :
      ys.countP wide - ys.countP narrow = ys.countP (extra narrow wide) := by
    rw [split_hits xs ys narrow wide nested ok.1, Nat.add_sub_cancel_left]
  obtain ⟨bound, ⟨lo, low, a, b⟩, ⟨hi, high, c, d⟩⟩ := sharp xs (extra narrow wide) possible
  refine ⟨?_, ⟨lo, low, (difference lo low).trans a, b⟩,
    ⟨hi, high, (difference hi high).trans c, d⟩⟩
  intro ys ok
  simpa only [difference ys ok] using bound ys ok

/-- Change the decision on a single unresolved judgment missed by both searches.
The number of positives changes by one, with both hit counts unchanged. -/
private theorem toggle (xs ys : List Judgment) (s t : Search) (pick : Choice xs ys)
    (shared : ∃ x ∈ xs, x.reading = none ∧ s x = false ∧ t x = false) :
    ∃ zs, Choice xs zs ∧ zs.countP s = ys.countP s ∧ zs.countP t = ys.countP t ∧
      (ys.length + 1 = zs.length ∨ zs.length + 1 = ys.length) := by
  induction pick with
  | nil => simp at shared
  | @drop x xs ys ok rest ih =>
    obtain ⟨z, hz, h, a, b⟩ := shared
    rcases List.mem_cons.mp hz with rfl | tail
    · exact ⟨z :: ys, .keep (by simp [h]) rest, by simp [a], by simp [b], .inl rfl⟩
    · obtain ⟨zs, pick, p, q, size⟩ := ih ⟨z, tail, h, a, b⟩
      exact ⟨zs, .drop ok pick, p, q, size⟩
  | @keep x xs ys ok rest ih =>
    obtain ⟨z, hz, h, a, b⟩ := shared
    rcases List.mem_cons.mp hz with rfl | tail
    · exact ⟨ys, .drop (by simp [h]) rest, by simp [a], by simp [b], .inr rfl⟩
    · obtain ⟨zs, pick, p, q, size⟩ := ih ⟨z, tail, h, a, b⟩
      exact ⟨x :: zs, .keep ok pick, by simp only [List.countP_cons, p],
        by simp only [List.countP_cons, q], by simp only [List.length_cons]; omega⟩

/-- No choice attains both opposite endpoints, even up to equality of ratios.
The two searches need not be nested, and their roles can be exchanged. -/
theorem incompatible (xs : List Judgment) (s t : Search)
    (hs : 0 < (cells xs s).h) (ht : 0 < (cells xs t).h)
    (shared : ∃ x ∈ xs, x.reading = none ∧ s x = false ∧ t x = false)
    (ys : List Judgment) (ok : Feasible xs ys) :
    (cells xs s).lower.1 * ys.length < ys.countP s * (cells xs s).lower.2 ∨
    ys.countP t * (cells xs t).upper.2 < (cells xs t).upper.1 * ys.length := by
  obtain ⟨zs, pick, p, q, size⟩ := toggle xs ys s t ok.1 shared
  have pos : 0 < zs.length := by
    have inside := coordinates xs zs s pick
    have le := List.countP_le_length (p := s) (l := zs)
    exact Nat.lt_of_lt_of_le hs (Nat.le_trans inside.1 le)
  have lower := ((sharp xs s ((nonempty xs s).mp ⟨zs, pick, pos⟩)).1 zs ⟨pick, pos⟩).1
  have upper := ((sharp xs t ((nonempty xs t).mp ⟨zs, pick, pos⟩)).1 zs ⟨pick, pos⟩).2
  simp only [p] at lower
  simp only [q] at upper
  rcases size with more | less
  · have a : 0 < (cells xs s).lower.1 := by
      unfold Cells.lower
      split <;> simp <;> omega
    exact .inl (Nat.lt_of_lt_of_le (Nat.mul_lt_mul_of_pos_left (by omega) a) lower)
  · have b : 0 < (cells xs t).upper.1 := by
      unfold Cells.upper
      split <;> simp <;> omega
    exact .inr (Nat.lt_of_le_of_lt upper (Nat.mul_lt_mul_of_pos_left (by omega) b))

end Lexfold.Fractions


/-!
Each row stands for one neutral citation. The two answers come from separate
AI reading assignments. The families were recorded before those assignments.
A match opens the whole judgment. It need not be the passage that prompted
either answer.
-/

namespace Lexfold.Opening

open Lexfold.Fractions

inductive Answer where
  | yes | unresolved | noneFound

inductive Family where
  | overrule | disapprove | wrong | follow | depart
  deriving BEq

structure Row where
  year : Nat
  number : Nat
  web : Answer
  paper : Answer
  families : List Family

def consensus : Answer → Answer → Option Bool
  | .yes, .yes => some true
  | .noneFound, .noneFound => some false
  | _, _ => none

/-- Keep the year and two-digit neutral citation number. The units digit denotes
both searches (2), only the wider search (1) or neither (0). -/
def entry (r : Row) : Judgment :=
  let found := if r.families.contains .overrule then 2 else if r.families.isEmpty then 0 else 1
  ⟨(r.year * 100 + r.number) * 10 + found, consensus r.web r.paper⟩

def narrow (x : Judgment) : Bool := x.key % 10 == 2
def wide (x : Judgment) : Bool := x.key % 10 != 0

private theorem included (xs : List Judgment) : Nested xs narrow wide := by
  intro x _ h
  simp [narrow] at h
  simp [wide, h]

private theorem counts (xs ys : List Judgment) (s : Search) (pick : Choice xs ys) :
    Within (cells xs s) (ys.countP s) (ys.length - ys.countP s) :=
  (rectangle xs s _ _).mp ⟨ys, pick, rfl, (Nat.add_sub_of_le List.countP_le_length).symm⟩

/-- Include every unresolved wider-only hit and no other unresolved entry. -/
private def favour (xs : List Judgment) (s t : Search) : List Judgment :=
  xs.filter fun x => x.reading.getD (extra s t x)

private theorem extreme (xs : List Judgment) (s t : Search) :
    Choice xs (favour xs s t) ∧
    (favour xs s t).countP s = (cells xs s).h ∧
    (favour xs s t).countP (extra s t) =
      (cells xs (extra s t)).h + (cells xs (extra s t)).u := by
  induction xs with
  | nil => exact ⟨.nil, rfl, rfl⟩
  | cons x xs ih =>
    obtain ⟨chosen, a, b⟩ := ih
    unfold favour at *
    constructor
    · cases e : x.reading with
      | some v =>
        cases v
        · simpa [e] using Choice.drop (x := x) (by simp [e]) chosen
        · simpa [e] using Choice.keep (x := x) (by simp [e]) chosen
      | none =>
        cases h : extra s t x
        · simpa [e, h] using Choice.drop (x := x) (by simp [e]) chosen
        · simpa [e, h] using Choice.keep (x := x) (by simp [e]) chosen
    · unfold cells at a b ⊢
      unfold extra at *
      cases e : x.reading with
      | some v =>
        cases v <;> simp [e, List.countP_cons, a, b] <;> omega
      | none =>
        cases p : s x <;> cases q : t x <;>
          simp [e, p, q, a, b] <;> omega

/-- The yield denominators count all judgments opened. The margin is in
units of 1 / (number opened by s × number opened by t). -/
def Margin (xs : List Judgment) (s t : Search) (d : Nat) : Prop :=
  (∀ ys, Choice xs ys →
    ys.countP t * xs.countP s + d ≤ ys.countP s * xs.countP t) ∧
  (∃ ys, Choice xs ys ∧
    ys.countP t * xs.countP s + d = ys.countP s * xs.countP t)

theorem least_margin (xs : List Judgment) (s t : Search) (d : Nat)
    (nested : Nested xs s t) (positive : 0 < xs.countP s)
    (sizes : xs.countP s ≤ xs.countP t)
    (diff : ((cells xs (extra s t)).h + (cells xs (extra s t)).u) * xs.countP s + d =
      (cells xs s).h * (xs.countP t - xs.countP s)) :
    0 < xs.countP t ∧ Margin xs s t d := by
  have expand (a : Nat) :
      a * xs.countP t = a * xs.countP s + a * (xs.countP t - xs.countP s) := by
    rw [← Nat.mul_add, Nat.add_sub_of_le sizes]
  refine ⟨Nat.lt_of_lt_of_le positive sizes, ?_, ?_⟩
  · intro ys pick
    have left := (counts xs ys s pick).1
    have right := (counts xs ys (extra s t) pick).2.1
    rw [split_hits xs ys s t nested pick, Nat.add_mul, expand, Nat.add_assoc]
    exact Nat.add_le_add_left
      (Nat.le_trans (Nat.add_le_add_right (Nat.mul_le_mul_right _ right) d)
        (Nat.le_trans (Nat.le_of_eq diff) (Nat.mul_le_mul_right _ left))) _
  · obtain ⟨pick, a, b⟩ := extreme xs s t
    refine ⟨favour xs s t, pick, ?_⟩
    rw [split_hits xs _ s t nested pick, Nat.add_mul, expand, Nat.add_assoc, a, b, diff]

private theorem hits (xs ys : List Judgment) (s : Search) (c : Cells)
    (pick : Choice xs ys) (e : cells xs s = c) (pos : 0 < c.h) :
    c.lower.1 ≤ ys.countP s ∧ ys.countP s ≤ c.upper.1 := by
  have h := counts xs ys s pick
  rw [e] at h
  have a : c.h + c.m + c.v ≠ 0 := by omega
  have b : c.h + c.u + c.m ≠ 0 := by omega
  simpa only [Cells.lower, Cells.upper, ite_eq_right a, ite_eq_right b] using And.intro h.1 h.2.1

/-- Each of the six coverage endpoints is attainable with the displayed
numerator and denominator. The gain always uses the same choice for both
searches. The minimum counts and yield advantage hold for every choice. -/
def Report (xs : List Judgment) (size n w : Nat)
    (nlo nhi wlo whi glo ghi : Share) (missed d : Nat) : Prop :=
  xs.length = size ∧ xs.countP narrow = n ∧ xs.countP wide = w ∧
  Sharp xs (fun ys => ys.countP narrow) nlo nhi ∧
  Sharp xs (fun ys => ys.countP wide) wlo whi ∧
  Sharp xs (fun ys => ys.countP wide - ys.countP narrow) glo ghi ∧
  (∀ ys, Choice xs ys →
    (nlo.1 ≤ ys.countP narrow ∧ ys.countP narrow ≤ nhi.1) ∧
    (wlo.1 ≤ ys.countP wide ∧ ys.countP wide ≤ whi.1) ∧
    (ys.countP narrow + glo.1 ≤ ys.countP wide ∧
      ys.countP wide ≤ ys.countP narrow + ghi.1) ∧
    ys.countP wide + missed ≤ ys.length) ∧
  Margin xs narrow wide d

private theorem certify (xs : List Judgment) (size n w d : Nat) (a b c : Cells)
    (input : xs.length = size ∧ xs.countP narrow = n ∧ xs.countP wide = w ∧
      cells xs narrow = a ∧ cells xs wide = b ∧ cells xs (extra narrow wide) = c)
    (check : 0 < n ∧ n ≤ w ∧ 0 < a.h ∧ 0 < b.h ∧ 0 < b.m ∧ 0 < c.h ∧
      (c.h + c.u) * n + d = a.h * (w - n)) :
    Report xs size n w a.lower a.upper b.lower b.upper c.lower c.upper b.m d := by
  obtain ⟨total, small, big, na, wb, gc⟩ := input
  obtain ⟨positive, sizes, h, t, m, g, cost⟩ := check
  have hn := sharp xs narrow (by rw [na]; unfold Cells.possible; omega)
  have hw := sharp xs wide (by rw [wb]; unfold Cells.possible; omega)
  have hg := gain xs narrow wide (included xs) (by rw [gc]; unfold Cells.possible; omega)
  rw [na] at hn
  rw [wb] at hw
  rw [gc] at hg
  refine ⟨total, small, big, hn, hw, hg, ?_, ?_⟩
  · intro ys pick
    refine ⟨hits xs ys narrow a pick na h, hits xs ys wide b pick wb t, ?_⟩
    have more := hits xs ys (extra narrow wide) c pick gc g
    have fewer := (counts xs ys wide pick).2.2.1
    rw [wb] at fewer
    have parts := split_hits xs ys narrow wide (included xs) pick
    have bound := List.countP_le_length (p := wide) (l := ys)
    omega
  · exact (least_margin xs narrow wide d (included xs) (by rw [small]; exact positive)
      (by rw [small, big]; exact sizes) (by rw [gc, na, small, big]; exact cost)).2

-- The families are distinct within each row. A repeated phrase opens the judgment once.
def rows2024 : List Row := [
  ⟨2024, 1, .yes, .yes, [.depart, .follow, .overrule, .wrong]⟩,
  ⟨2024, 2, .yes, .yes, [.follow]⟩,
  ⟨2024, 3, .yes, .yes, []⟩,
  ⟨2024, 4, .yes, .yes, []⟩,
  ⟨2024, 5, .noneFound, .noneFound, [.depart]⟩,
  ⟨2024, 6, .yes, .yes, []⟩,
  ⟨2024, 7, .yes, .yes, [.disapprove, .follow]⟩,
  ⟨2024, 8, .noneFound, .noneFound, []⟩,
  ⟨2024, 9, .yes, .yes, []⟩,
  ⟨2024, 10, .yes, .yes, []⟩,
  ⟨2024, 11, .noneFound, .noneFound, [.depart]⟩,
  ⟨2024, 12, .noneFound, .noneFound, [.depart]⟩,
  ⟨2024, 13, .yes, .yes, []⟩,
  ⟨2024, 14, .noneFound, .noneFound, []⟩,
  ⟨2024, 15, .noneFound, .noneFound, []⟩,
  ⟨2024, 16, .noneFound, .noneFound, [.depart]⟩,
  ⟨2024, 17, .yes, .yes, [.depart]⟩,
  ⟨2024, 18, .noneFound, .noneFound, [.depart, .overrule]⟩,
  ⟨2024, 19, .yes, .yes, [.depart]⟩,
  ⟨2024, 20, .yes, .yes, [.depart]⟩,
  ⟨2024, 21, .noneFound, .noneFound, [.depart]⟩,
  ⟨2024, 22, .yes, .yes, [.depart, .overrule]⟩,
  ⟨2024, 23, .yes, .yes, [.overrule]⟩,
  ⟨2024, 24, .yes, .yes, [.depart, .disapprove, .overrule]⟩,
  ⟨2024, 25, .noneFound, .noneFound, []⟩,
  ⟨2024, 26, .yes, .yes, [.depart]⟩,
  ⟨2024, 27, .yes, .yes, [.disapprove, .overrule]⟩,
  ⟨2024, 28, .unresolved, .noneFound, [.depart]⟩,
  ⟨2024, 29, .noneFound, .noneFound, []⟩,
  ⟨2024, 30, .yes, .yes, []⟩,
  ⟨2024, 31, .yes, .yes, []⟩,
  ⟨2024, 32, .yes, .yes, [.depart]⟩,
  ⟨2024, 33, .yes, .yes, [.depart, .wrong]⟩,
  ⟨2024, 34, .noneFound, .noneFound, []⟩,
  ⟨2024, 35, .noneFound, .noneFound, []⟩,
  ⟨2024, 36, .noneFound, .noneFound, [.depart]⟩,
  ⟨2024, 37, .yes, .yes, [.depart]⟩,
  ⟨2024, 38, .yes, .yes, []⟩,
  ⟨2024, 39, .yes, .yes, [.depart, .overrule, .wrong]⟩,
  ⟨2024, 40, .yes, .noneFound, [.depart, .overrule]⟩,
  ⟨2024, 41, .noneFound, .noneFound, [.depart]⟩,
  ⟨2024, 42, .noneFound, .noneFound, []⟩,
  ⟨2024, 43, .unresolved, .unresolved, [.depart, .wrong]⟩
]

def rows2025 : List Row := [
  ⟨2025, 1, .yes, .yes, []⟩,
  ⟨2025, 2, .noneFound, .noneFound, []⟩,
  ⟨2025, 3, .yes, .yes, [.wrong]⟩,
  ⟨2025, 4, .noneFound, .noneFound, []⟩,
  ⟨2025, 5, .noneFound, .noneFound, []⟩,
  ⟨2025, 6, .noneFound, .noneFound, []⟩,
  ⟨2025, 7, .yes, .yes, []⟩,
  ⟨2025, 8, .noneFound, .noneFound, []⟩,
  ⟨2025, 9, .noneFound, .noneFound, [.depart, .disapprove]⟩,
  ⟨2025, 10, .yes, .yes, [.depart, .overrule, .wrong]⟩,
  ⟨2025, 11, .unresolved, .unresolved, []⟩,
  ⟨2025, 12, .yes, .yes, [.overrule]⟩,
  ⟨2025, 13, .noneFound, .noneFound, []⟩,
  ⟨2025, 14, .yes, .yes, []⟩,
  ⟨2025, 15, .unresolved, .unresolved, [.depart, .disapprove]⟩,
  ⟨2025, 16, .noneFound, .noneFound, []⟩,
  ⟨2025, 17, .noneFound, .noneFound, [.depart]⟩,
  ⟨2025, 18, .noneFound, .noneFound, []⟩,
  ⟨2025, 19, .noneFound, .noneFound, []⟩,
  ⟨2025, 20, .noneFound, .noneFound, []⟩,
  ⟨2025, 21, .yes, .yes, [.depart, .overrule]⟩,
  ⟨2025, 22, .noneFound, .noneFound, [.depart]⟩,
  ⟨2025, 23, .yes, .yes, []⟩,
  ⟨2025, 24, .noneFound, .noneFound, []⟩,
  ⟨2025, 25, .noneFound, .noneFound, []⟩,
  ⟨2025, 26, .yes, .yes, [.depart]⟩,
  ⟨2025, 27, .noneFound, .noneFound, []⟩,
  ⟨2025, 28, .noneFound, .noneFound, []⟩,
  ⟨2025, 29, .yes, .yes, [.depart]⟩,
  ⟨2025, 30, .unresolved, .unresolved, [.depart]⟩,
  ⟨2025, 31, .noneFound, .noneFound, []⟩,
  ⟨2025, 32, .noneFound, .noneFound, [.depart]⟩,
  ⟨2025, 33, .yes, .yes, [.depart, .disapprove, .overrule, .wrong]⟩,
  ⟨2025, 34, .yes, .yes, [.depart, .overrule, .wrong]⟩,
  ⟨2025, 35, .noneFound, .noneFound, []⟩,
  ⟨2025, 36, .yes, .yes, []⟩,
  ⟨2025, 37, .noneFound, .noneFound, [.depart]⟩,
  ⟨2025, 38, .yes, .yes, []⟩,
  ⟨2025, 39, .yes, .yes, []⟩,
  ⟨2025, 40, .noneFound, .noneFound, [.depart]⟩,
  ⟨2025, 41, .noneFound, .noneFound, []⟩,
  ⟨2025, 42, .yes, .yes, [.depart, .overrule]⟩,
  ⟨2025, 43, .noneFound, .yes, [.depart]⟩,
  ⟨2025, 44, .noneFound, .noneFound, [.depart]⟩,
  ⟨2025, 45, .noneFound, .noneFound, []⟩,
  ⟨2025, 46, .noneFound, .noneFound, [.depart]⟩,
  ⟨2025, 47, .yes, .yes, [.depart]⟩,
  ⟨2025, 48, .yes, .yes, []⟩,
  ⟨2025, 49, .noneFound, .yes, []⟩
]

def rows2026 : List Row := [
  ⟨2026, 1, .noneFound, .noneFound, [.depart]⟩,
  ⟨2026, 2, .yes, .yes, [.depart, .disapprove, .overrule]⟩,
  ⟨2026, 3, .yes, .yes, [.depart, .follow, .overrule]⟩,
  ⟨2026, 4, .noneFound, .noneFound, []⟩,
  ⟨2026, 5, .yes, .yes, [.depart, .overrule]⟩,
  ⟨2026, 6, .yes, .yes, [.depart, .disapprove, .overrule, .wrong]⟩,
  ⟨2026, 7, .noneFound, .noneFound, []⟩,
  ⟨2026, 8, .noneFound, .noneFound, [.depart]⟩,
  ⟨2026, 9, .yes, .yes, []⟩,
  ⟨2026, 10, .noneFound, .noneFound, []⟩,
  ⟨2026, 11, .yes, .noneFound, []⟩,
  ⟨2026, 12, .noneFound, .noneFound, []⟩,
  ⟨2026, 13, .yes, .yes, []⟩,
  ⟨2026, 14, .unresolved, .unresolved, []⟩,
  ⟨2026, 15, .noneFound, .noneFound, [.depart, .overrule]⟩,
  ⟨2026, 16, .yes, .yes, [.depart, .follow, .overrule, .wrong]⟩,
  ⟨2026, 17, .noneFound, .noneFound, [.disapprove, .overrule]⟩,
  ⟨2026, 18, .noneFound, .noneFound, [.depart]⟩,
  ⟨2026, 19, .noneFound, .noneFound, [.overrule]⟩,
  ⟨2026, 20, .noneFound, .noneFound, []⟩,
  ⟨2026, 21, .noneFound, .noneFound, [.depart]⟩,
  ⟨2026, 22, .yes, .yes, []⟩,
  ⟨2026, 23, .yes, .yes, [.depart, .overrule]⟩,
  ⟨2026, 24, .noneFound, .noneFound, [.depart, .overrule, .wrong]⟩,
  ⟨2026, 25, .noneFound, .noneFound, [.depart]⟩,
  ⟨2026, 26, .noneFound, .noneFound, []⟩,
  ⟨2026, 27, .noneFound, .noneFound, []⟩,
  ⟨2026, 28, .noneFound, .noneFound, [.depart, .disapprove]⟩,
  ⟨2026, 29, .noneFound, .noneFound, []⟩,
  ⟨2026, 30, .yes, .yes, [.depart, .disapprove]⟩,
  ⟨2026, 31, .yes, .yes, []⟩,
  ⟨2026, 32, .noneFound, .noneFound, [.depart]⟩,
  ⟨2026, 33, .yes, .yes, []⟩,
  ⟨2026, 34, .noneFound, .noneFound, []⟩,
  ⟨2026, 35, .noneFound, .noneFound, []⟩,
  ⟨2026, 36, .yes, .yes, []⟩,
  ⟨2026, 37, .yes, .yes, [.depart, .disapprove, .overrule, .wrong]⟩,
  ⟨2026, 38, .yes, .yes, [.overrule]⟩
]

def rowsAll : List Row := rows2024 ++ rows2025 ++ rows2026

theorem primary :
    Report (rows2025.map entry) 49 6 21 (6, 23) (6, 18) (10, 20) (13, 21) (4, 20) (7, 21)
      8 48 := by
  exact certify (rows2025.map entry) 49 6 21 48
    ⟨6, 12, 0, 5⟩ ⟨10, 8, 3, 2⟩ ⟨4, 14, 3, 2⟩ (by decide +kernel) (by decide)

theorem previous :
    Report (rows2024.map entry) 43 8 26 (6, 26) (7, 25) (15, 24) (18, 27) (9, 25) (11, 26)
      9 20 := by
  exact certify (rows2024.map entry) 43 8 26 20
    ⟨6, 18, 1, 2⟩ ⟨15, 9, 3, 0⟩ ⟨9, 15, 2, 1⟩ (by decide +kernel) (by decide)

theorem through_december_first :
    Report (rows2026.map entry) 38 12 20 (8, 17) (8, 15) (9, 17) (9, 15) (1, 17) (1, 15)
      6 52 := by
  exact certify (rows2026.map entry) 38 12 20 52
    ⟨8, 7, 0, 2⟩ ⟨9, 6, 0, 2⟩ ⟨1, 14, 0, 2⟩ (by decide +kernel) (by decide)

theorem combined :
    Report (rowsAll.map entry) 130 26 67 (20, 66) (21, 58) (34, 61) (40, 63) (14, 62) (19, 62)
      23 326 := by
  exact certify (rowsAll.map entry) 130 26 67 326
    ⟨20, 37, 1, 9⟩ ⟨34, 23, 6, 4⟩ ⟨14, 43, 5, 5⟩ (by decide +kernel) (by decide)

end Lexfold.Opening
