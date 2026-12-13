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
