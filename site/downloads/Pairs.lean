import Init

namespace Lexfold.Reports

-- One row is one printed junction. No field identifies a legally binding proposition.
structure Fact where
  site : String
  owner : String
  number : String
  series : String
  report : String
  deriving DecidableEq, Repr

abbrev Key := String × String
abbrev Rule := Key → String
abbrev Book := Bool → Rule

def key (back : Bool) (x : Fact) : Key :=
  if back then (x.number, x.series) else (x.report, "")

def answer (back : Bool) (x : Fact) : String :=
  if back then x.report else x.number

def opposite (back : Bool) (x y : Fact) : Bool :=
  key back x == key back y && answer back x != answer back y

def flag (back : Bool) (xs : List Fact) : Bool :=
  xs.any fun x => xs.any fun y => opposite back x y

theorem flag_iff (back : Bool) (xs : List Fact) :
    flag back xs = true ↔ ∃ x ∈ xs, ∃ y ∈ xs,
      key back x = key back y ∧ answer back x ≠ answer back y := by
  simp only [flag, List.any_eq_true, opposite, Bool.and_eq_true, beq_iff_eq, bne_iff_ne]

-- Select a representative by first occurrence. Outside the observed keys its
-- value is immaterial. On each observed key, agreement determines the answer.
def lookup (back : Bool) (xs : List Fact) (k : Key) : String :=
  match xs.find? (fun x => key back x == k) with
  | none => ""
  | some x => answer back x

theorem possible (back : Bool) (xs : List Fact) :
    (∃ rule : Rule, ∀ x ∈ xs, rule (key back x) = answer back x) ↔ flag back xs = false := by
  rw [Bool.eq_false_iff, ne_eq, flag_iff]
  constructor
  · rintro ⟨rule, applies⟩ ⟨x, hx, y, hy, eq, ne⟩
    exact ne (by rw [← applies x hx, eq, applies y hy])
  · intro consistent
    refine ⟨lookup back xs, ?_⟩
    intro x hx
    unfold lookup
    split
    next failure =>
      exact False.elim (List.find?_eq_none.mp failure x hx (by simp))
    next y success =>
      have hy := List.mem_of_find?_eq_some success
      have same := List.find?_some success
      simp only [beq_iff_eq] at same
      apply Classical.byContradiction
      intro unequal
      exact consistent ⟨y, hy, x, hx, same, unequal⟩

-- Change only the answer in the direction being tested.
def edit (back : Bool) (pick : Fact → Bool) (fresh : String) (x : Fact) : Fact :=
  if pick x then
    if back then { x with report := fresh } else { x with number := fresh }
  else x

private theorem fixed (back : Bool) (pick : Fact → Bool) (fresh : String) (x : Fact) :
    key back (edit back pick fresh x) = key back x := by
  cases back <;> cases h : pick x <;> simp [edit, key, h]

private theorem updated (back : Bool) (pick : Fact → Bool) (fresh : String) (x : Fact) :
    answer back (edit back pick fresh x) = if pick x then fresh else answer back x := by
  cases back <;> cases h : pick x <;> simp [edit, answer, h]

theorem detection (back : Bool) (group : List Fact) (k : Key) (old fresh : String)
    (same : ∀ x ∈ group, key back x = k ∧ answer back x = old) (different : old ≠ fresh)
    (pick : Fact → Bool) :
    flag back (group.map (edit back pick fresh)) = true ↔
      (∃ x ∈ group, pick x = true) ∧ (∃ y ∈ group, pick y = false) := by
  rw [flag_iff]
  constructor
  · rintro ⟨u, hu, v, hv, _, ne⟩
    obtain ⟨x, hx, rfl⟩ := List.mem_map.mp hu
    obtain ⟨y, hy, rfl⟩ := List.mem_map.mp hv
    rw [updated, updated, (same x hx).2, (same y hy).2] at ne
    cases px : pick x <;> cases py : pick y
    · simp [px, py] at ne
    · exact ⟨⟨y,hy,py⟩, ⟨x,hx,px⟩⟩
    · exact ⟨⟨x,hx,px⟩, ⟨y,hy,py⟩⟩
    · simp [px, py] at ne
  · rintro ⟨⟨x, hx, px⟩, ⟨y, hy, py⟩⟩
    refine ⟨_, List.mem_map.mpr ⟨x,hx,rfl⟩, _, List.mem_map.mpr ⟨y,hy,rfl⟩, ?_, ?_⟩
    · rw [fixed, fixed, (same x hx).1, (same y hy).1]
    · simp [updated, px, py, (same y hy).2, Ne.symm different]

theorem one_place (back : Bool) (group : List Fact) (k : Key) (old fresh : String)
    (same : ∀ x ∈ group, key back x = k ∧ answer back x = old) (different : old ≠ fresh)
    (label : Fact → String) (a : Fact) (ha : a ∈ group) :
    flag back (group.map (edit back (fun x => label x == label a) fresh)) = true ↔
      ∃ y ∈ group, label y ≠ label a := by
  rw [detection back group k old fresh same different]
  have hit : ∃ x ∈ group, (label x == label a) = true := ⟨a, ha, by simp⟩
  rw [and_iff_right hit]
  simp only [Bool.eq_false_iff, ne_eq, beq_iff_eq]

theorem uniform (back : Bool) (xs : List Fact) (fresh : String) :
    flag back (xs.map (edit back (fun _ => true) fresh)) = false := by
  rw [Bool.eq_false_iff, ne_eq, flag_iff]
  rintro ⟨u, hu, v, hv, _, ne⟩
  obtain ⟨x, _, rfl⟩ := List.mem_map.mp hu
  obtain ⟨y, _, rfl⟩ := List.mem_map.mp hv
  simp [updated] at ne

def incompatible (x y : Fact) : Bool := opposite false x y || opposite true x y

def missed (book : Book) (x : Fact) : Bool :=
  book false (key false x) != answer false x || book true (key true x) != answer true x

theorem one_loss (book : Book) (x y : Fact) (h : incompatible x y = true) :
    missed book x = true ∨ missed book y = true := by
  apply Classical.byContradiction
  intro fail
  have hx : missed book x ≠ true := fun m => fail (Or.inl m)
  have hy : missed book y ≠ true := fun m => fail (Or.inr m)
  simp only [missed, ne_eq, Bool.or_eq_true, not_or, Bool.not_eq_true, bne_eq_false_iff_eq] at hx hy
  simp only [incompatible, Bool.or_eq_true, opposite, Bool.and_eq_true, beq_iff_eq, bne_iff_ne] at h
  rcases h with ⟨eq, ne⟩ | ⟨eq, ne⟩
  · exact ne (by rw [← hx.1, eq, hy.1])
  · exact ne (by rw [← hx.2, eq, hy.2])

abbrev Packing := List (Fact × Fact)

def ends (pairs : Packing) : List Fact := pairs.flatMap fun p => [p.1, p.2]

-- A permutation includes multiplicity. The same printed site cannot be used
-- twice unless it occurs twice in the supplied list.
theorem lower (xs : List Fact) (pairs : Packing) (rest : List Fact)
    (trace : xs.Perm (ends pairs ++ rest))
    (bad : ∀ p ∈ pairs, incompatible p.1 p.2 = true) (book : Book) :
    pairs.length ≤ xs.countP (missed book) := by
  rw [List.Perm.countP_eq _ trace]
  clear trace
  induction pairs with
  | nil => simp
  | cons a tail ih =>
    have one := one_loss book a.1 a.2 (bad a (by simp))
    have others := ih (fun p hp => bad p (by simp [hp]))
    simp only [ends, List.flatMap_cons, List.cons_append, List.nil_append,
      List.length_cons, List.countP_cons] at others ⊢
    rcases one with hit | hit <;> rw [ite_eq_left hit] <;> omega

theorem forced (xs : List Fact) (pairs : Packing) (rest : List Fact)
    (trace : xs.Perm (ends pairs ++ rest))
    (bad : ∀ p ∈ pairs, incompatible p.1 p.2 = true) (book : Book)
    (optimal : xs.countP (missed book) = pairs.length)
    (x y : Fact) (outside : y ∈ rest) (edge : incompatible x y = true) :
    missed book x = true := by
  have bound := lower (ends pairs ++ []) pairs [] (List.Perm.refl _) bad book
  rw [List.append_nil] at bound
  rw [List.Perm.countP_eq _ trace, List.countP_append] at optimal
  have zero : rest.countP (missed book) = 0 := by omega
  exact (one_loss book x y edge).resolve_right (List.countP_eq_zero.mp zero y outside)

-- BEGIN WITNESSES
def witness : Packing := [
  (⟨"2024-1-003", "2024-1", "[2020] EWHC 1415 (QB)", "PIQR", "[2020] PIQR P19"⟩,
   ⟨"2024-1-012", "2024-1", "[2020] EWHC 1415 (QB)", "PIQR", "[2020] PIQR P398"⟩),
  (⟨"2024-17-010", "2024-17", "[2015] UKSC 10", "AC", "[2015] AC 1229"⟩,
   ⟨"2024-17-014", "2024-17", "[2015] UKHL 10", "AC", "[2015] AC 1229"⟩),
  (⟨"2024-20-010", "2024-20", "[2019] EWCA Civ 888", "Env LR", "[2019] Env LR 36"⟩,
   ⟨"2024-20-013", "2024-20", "[2019] EWCA Civ 888", "Env LR", "[2019] Env LR 835"⟩),
  (⟨"2024-26-013", "2024-26", "[2008] UKHL 61", "AC", "[2009] 1 AC 453"⟩,
   ⟨"2025-6-004", "2025-6", "[2008] UKHL 61", "AC", "[2009] AC 453"⟩),
  (⟨"2024-28-003", "2024-28", "[2009] UKHL 38", "AC", "[2009] 1 AC 1101"⟩,
   ⟨"2024-37-005", "2024-37", "[2009] UKHL 38", "AC", "[2009] AC 1101"⟩),
  (⟨"2024-3-001", "2024-3", "[2010] UKSC 13", "AC", "[2010] 1 AC 628"⟩,
   ⟨"2024-3-011", "2024-3", "[2009] EWCA Civ 1", "AC", "[2010] 1 AC 628"⟩),
  (⟨"2025-10-001", "2025-10", "[2018] EWHC 2018 (Comm)", "Bus LR", "[2019] Bus LR 1166"⟩,
   ⟨"2025-10-025", "2025-10", "[2018] EWHC 2918 (Comm)", "Bus LR", "[2019] Bus LR 1166"⟩),
  (⟨"2025-10-038", "2025-10", "[2018] EWHC 333 (Comm)", "CLC", "[2018] 1 CLC 21"⟩,
   ⟨"2025-33-009", "2025-33", "[2018] EWHC 333 (Comm)", "CLC", "[2018] 1 CLC 216"⟩)]

def pressure : Packing := [
  (⟨"2024-1-012", "2024-1", "[2020] EWHC 1415 (QB)", "PIQR", "[2020] PIQR P398"⟩,
   ⟨"2024-1-018", "2024-1", "[2020] EWHC 1415 (QB)", "PIQR", "[2020] PIQR P19"⟩),
  (⟨"2024-17-014", "2024-17", "[2015] UKHL 10", "AC", "[2015] AC 1229"⟩,
   ⟨"2025-7-003", "2025-7", "[2015] UKSC 10", "AC", "[2015] AC 1229"⟩),
  (⟨"2024-3-011", "2024-3", "[2009] EWCA Civ 1", "AC", "[2010] 1 AC 628"⟩,
   ⟨"2024-3-013", "2024-3", "[2010] UKSC 13", "AC", "[2010] 1 AC 628"⟩),
  (⟨"2025-10-001", "2025-10", "[2018] EWHC 2018 (Comm)", "Bus LR", "[2019] Bus LR 1166"⟩,
   ⟨"2025-10-030", "2025-10", "[2018] EWHC 2918 (Comm)", "Bus LR", "[2019] Bus LR 1166"⟩)]
-- END WITNESSES

theorem certificate :
    witness.length = 8 ∧ (∀ p ∈ witness, incompatible p.1 p.2 = true) ∧
    pressure.length = 4 ∧ (∀ p ∈ pressure, incompatible p.1 p.2 = true) := by
  decide

theorem eight (xs rest : List Fact) (trace : xs.Perm (ends witness ++ rest)) (book : Book) :
    8 ≤ xs.countP (missed book) := by
  rw [← certificate.1]
  exact lower xs witness rest trace certificate.2.1 book

theorem necessary (xs rest : List Fact) (trace : xs.Perm (ends witness ++ rest))
    (extra : ∀ p ∈ pressure, p.2 ∈ rest) (book : Book)
    (optimal : xs.countP (missed book) = 8) :
    ∀ p ∈ pressure, missed book p.1 = true := by
  intro p hp
  rw [← certificate.1] at optimal
  exact forced xs witness rest trace certificate.2.1 book optimal p.1 p.2
    (extra p hp) (certificate.2.2.2 p hp)

end Lexfold.Reports
