import Init

/-!
Deleting arrows into one vertex. Walks may revisit vertices. Length counts
arrows, so the walk from a vertex to itself can have length zero. No
finiteness, acyclicity or decidable equality assumption is needed.
-/

namespace Lexfold.Detours

universe u

abbrev Graph (V : Type u) := V → V → Prop
variable {V : Type u}

inductive Walk (G : Graph V) : V → V → Nat → Prop where
  | stay (x : V) : Walk G x x 0
  | step {x y z n} : G x y → Walk G y z n → Walk G x z (n + 1)

def Within (G : Graph V) (x y : V) (n : Nat) : Prop :=
  ∃ m, Walk G x y m ∧ m ≤ n

def Reach (G : Graph V) (x y : V) : Prop := ∃ n, Walk G x y n

def Shortest (G : Graph V) (x y : V) (n : Nat) : Prop :=
  Walk G x y n ∧ ∀ m, Walk G x y m → n ≤ m

def Subgraph (H G : Graph V) : Prop := ∀ x y, H x y → G x y

def Into (G H : Graph V) (t : V) : Prop := ∀ x y, G x y → ¬H x y → y = t

def Bound (G H : Graph V) (b : Nat) : Prop :=
  ∀ x y, (Reach G x y ↔ Reach H x y) ∧
    ∀ d, Shortest G x y d → ∃ e, Shortest H x y e ∧ d ≤ e ∧ e ≤ d + b

private theorem liftWalk {G H : Graph V} {x y : V} {n : Nat}
    (sub : Subgraph H G) (w : Walk H x y n) : Walk G x y n := by
  induction w with
  | stay => exact .stay _
  | step edge _ ih => exact .step (sub _ _ edge) ih

private theorem join {G : Graph V} {x y z : V} {m n : Nat}
    (first : Walk G x y m) (last : Walk G y z n) : Walk G x z (m + n) := by
  induction first with
  | stay => simpa using last
  | @step x a y m edge _ ih =>
    rw [Nat.succ_add]
    exact .step edge (ih last)

private theorem minimum {G : Graph V} {x y : V} {n : Nat} (w : Walk G x y n) :
    ∃ d, Shortest G x y d := by
  induction n using Nat.strongRecOn with
  | ind n ih =>
    by_cases shorter : ∃ m, m < n ∧ Walk G x y m
    · obtain ⟨m, lt, path⟩ := shorter
      exact ih m lt path
    · exact ⟨n, w, fun m path => Nat.le_of_not_gt (fun lt => shorter ⟨m, lt, path⟩)⟩

/-- A route using just one missing arrow, with both parts in H. -/
def Via (G H : Graph V) (t x y : V) (n : Nat) : Prop :=
  ∃ a p q, Walk H x a p ∧ G a t ∧ ¬H a t ∧ Walk H t y q ∧ p + 1 + q ≤ n

private theorem factor {G H : Graph V} {t x y : V} {n : Nat}
    (into : Into G H t) (w : Walk G x y n) : Within H x y n ∨ Via G H t x y n := by
  induction w with
  | stay => exact .inl ⟨0, .stay _, Nat.le_refl _⟩
  | @step x z y n edge _ ih =>
    by_cases kept : H x z
    · rcases ih with ⟨m, rest, le⟩ | ⟨a, p, q, before, lost, missing, after, le⟩
      · exact .inl ⟨m + 1, .step kept rest, Nat.succ_le_succ le⟩
      · exact .inr ⟨a, p + 1, q, .step kept before, lost, missing, after, by omega⟩
    · have same := into x z edge kept
      subst z
      -- The first missing arrow and any later missing arrow both end at t.
      -- Skip everything between those visits to t.
      rcases ih with ⟨m, rest, le⟩ | ⟨_, _, q, _, _, _, after, le⟩
      · exact .inr ⟨x, 0, m, .stay _, edge, kept, rest, by omega⟩
      · exact .inr ⟨x, 0, q, .stay _, edge, kept, after, by omega⟩

/-- An exact test for an original distance at most n, even when some lost
arrows cannot be replaced at all. -/
theorem distance_formula (G H : Graph V) (t : V) (sub : Subgraph H G)
    (into : Into G H t) (x y : V) (n : Nat) :
    Within G x y n ↔ Within H x y n ∨ Via G H t x y n := by
  constructor
  · rintro ⟨m, w, le⟩
    rcases factor into w with ⟨k, path, small⟩ | ⟨a, p, q, first, edge, lost, last, small⟩
    · exact .inl ⟨k, path, Nat.le_trans small le⟩
    · exact .inr ⟨a, p, q, first, edge, lost, last, Nat.le_trans small le⟩
  · rintro (⟨m, w, le⟩ | ⟨a, p, q, first, edge, _, last, le⟩)
    · exact ⟨m, liftWalk sub w, le⟩
    · exact ⟨_, join (liftWalk sub first) (.step edge (liftWalk sub last)), by omega⟩

private theorem fromWalks {G H : Graph V} {b : Nat} (sub : Subgraph H G)
    (repair : ∀ x y n, Walk G x y n → Within H x y (n + b)) : Bound G H b := by
  intro x y
  constructor
  · constructor
    · rintro ⟨n, w⟩
      obtain ⟨m, path, _⟩ := repair x y n w
      exact ⟨m, path⟩
    · rintro ⟨n, w⟩
      exact ⟨n, liftWalk sub w⟩
  · intro d best
    obtain ⟨m, path, le⟩ := repair x y d best.1
    obtain ⟨e, next⟩ := minimum path
    exact ⟨e, next, best.2 e (liftWalk sub next.1), Nat.le_trans (next.2 m path) le⟩

/-- The local test is both necessary and sufficient. The reverse implication
only needs the global distance bound, even for a deleted loop. -/
theorem one_target (G H : Graph V) (t : V) (b : Nat)
    (sub : Subgraph H G) (into : Into G H t) :
    (∀ x y, G x y → ¬H x y → Within H x y (b + 1)) ↔ Bound G H b := by
  constructor
  · intro localTest
    apply fromWalks sub
    intro x y n w
    rcases factor into w with ⟨m, path, le⟩ | ⟨a, p, q, first, edge, lost, last, le⟩
    · exact ⟨m, path, by omega⟩
    · obtain ⟨k, detour, short⟩ := localTest a t edge lost
      exact ⟨_, join (join first detour) last, by omega⟩
  · intro bound x y edge _
    have direct : Walk G x y 1 := .step edge (.stay _)
    obtain ⟨d, best⟩ := minimum direct
    obtain ⟨e, next, _, le⟩ := (bound x y).2 d best
    have := best.2 1 direct
    exact ⟨e, next.1, by omega⟩

private theorem combine {G M H : Graph V} {a b : Nat}
    (first : Bound G M a) (last : Bound M H b) : Bound G H (a + b) := by
  intro x y
  refine ⟨(first x y).1.trans (last x y).1, ?_⟩
  intro d best
  obtain ⟨m, middle, lo, hi⟩ := (first x y).2 d best
  obtain ⟨e, next, low, high⟩ := (last x y).2 m middle
  exact ⟨e, next, by omega, by omega⟩

/-- Charge each target once. The replacement walks must already be available
in the final graph H. The list may repeat targets, giving a looser bound. -/
theorem many_targets (G H : Graph V) (targets : List V) (cost : V → Nat)
    (sub : Subgraph H G)
    (cover : ∀ x y, G x y → ¬H x y → y ∈ targets ∧ Within H x y (cost y + 1)) :
    Bound G H (targets.map cost).sum := by
  induction targets generalizing G with
  | nil =>
    have same : Subgraph G H := by
      intro x y edge
      by_cases kept : H x y
      · exact kept
      · exact False.elim (List.not_mem_nil (cover x y edge kept).1)
    apply fromWalks sub
    intro x y n w
    exact ⟨n, liftWalk same w, Nat.le_add_right _ _⟩
  | cons t rest ih =>
    let M : Graph V := fun x y => G x y ∧ (y = t → H x y)
    have first : Subgraph M G := fun _ _ edge => edge.1
    have last : Subgraph H M := fun x y edge => ⟨sub x y edge, fun _ => edge⟩
    have into : Into G M t := by
      intro x y edge lost
      by_cases h : y = t
      · exact h
      · exact False.elim (lost ⟨edge, fun eq => False.elim (h eq)⟩)
    rw [List.map_cons, List.sum_cons]
    apply combine ((one_target G M t (cost t) first into).mp ?_) (ih M last ?_)
    · intro x y edge lost
      have eq := into x y edge lost
      subst y
      obtain ⟨m, path, le⟩ := (cover x t edge (fun h => lost (last x t h))).2
      exact ⟨m, liftWalk last path, le⟩
    · intro x y edge lost
      obtain ⟨mem, path⟩ := cover x y edge.1 lost
      exact ⟨(List.mem_cons.mp mem).resolve_left (fun eq => lost (edge.2 eq)), path⟩

/-!
A sharp family. Start with the forward line of natural numbers. Give each
of the first k consecutive blocks of b + 1 steps its own direct arrow.
-/

def line : Graph Nat := fun x y => y = x + 1

def express (k b : Nat) : Graph Nat := fun x y =>
  line x y ∨ ∃ i, i < k ∧ x = i * (b + 1) ∧ y = (i + 1) * (b + 1)

def stops (k b : Nat) : List Nat := (List.range k).map (fun i => (i + 1) * (b + 1))

private theorem along (x n : Nat) : Walk line x (x + n) n := by
  induction n with
  | zero => exact .stay _
  | succ n ih => exact join ih (.step rfl (.stay _))

private theorem progress {x y n : Nat} (w : Walk line x y n) : y = x + n := by
  induction w with
  | stay => rfl
  | step edge _ ih =>
    unfold line at edge
    omega

private theorem ride (k b n : Nat) (le : n ≤ k) : Walk (express k b) 0 (n * (b + 1)) n := by
  induction n with
  | zero =>
    rw [Nat.zero_mul]
    exact .stay _
  | succ n ih => exact join (ih (by omega)) (.step (.inr ⟨n, le, rfl, rfl⟩) (.stay _))

private theorem speed {k b x y n : Nat} (w : Walk (express k b) x y n) :
    y ≤ x + n * (b + 1) := by
  induction w with
  | stay => simp
  | @step x z y n edge _ ih =>
    have limit : z ≤ x + (b + 1) := by
      rcases edge with moved | ⟨i, _, rfl, rfl⟩
      · unfold line at moved
        omega
      · rw [Nat.succ_mul]
        exact Nat.le_refl _
    rw [Nat.succ_mul]
    omega

/-- For positive b each listed stop loses an incoming arrow. At b = 0
the direct arrows already belong to the line and the distances agree. -/
theorem chain (k b : Nat) :
    (stops k b).Nodup ∧ (stops k b).length = k ∧ Subgraph line (express k b) ∧
    (∀ x y, express k b x y → ¬line x y → y ∈ stops k b ∧ Within line x y (b + 1)) ∧
    (0 < b → ∀ y ∈ stops k b, ∃ x, express k b x y ∧ ¬line x y) ∧
    Shortest (express k b) 0 (k * (b + 1)) k ∧
    Shortest line 0 (k * (b + 1)) (k + k * b) := by
  refine ⟨?_, by simp [stops], fun _ _ edge => .inl edge, ?_, ?_, ?_, ?_⟩
  · unfold stops List.Nodup
    apply List.pairwise_map.mpr
    exact List.Pairwise.imp (fun ne eq =>
      ne (Nat.succ.inj (Nat.eq_of_mul_eq_mul_right (Nat.succ_pos b) eq))) List.nodup_range
  · intro x y edge lost
    obtain ⟨i, lt, rfl, rfl⟩ := edge.resolve_left lost
    refine ⟨List.mem_map.mpr ⟨i, List.mem_range.mpr lt, rfl⟩, b + 1, ?_, Nat.le_refl _⟩
    rw [Nat.succ_mul]
    exact along _ _
  · intro pos y mem
    obtain ⟨i, hi, rfl⟩ := List.mem_map.mp mem
    refine ⟨i * (b + 1), .inr ⟨i, List.mem_range.mp hi, rfl, rfl⟩, ?_⟩
    unfold line
    rw [Nat.succ_mul]
    omega
  · refine ⟨ride k b k (Nat.le_refl _), ?_⟩
    intro n path
    have le := speed path
    rw [Nat.zero_add] at le
    exact Nat.le_of_mul_le_mul_right le (Nat.succ_pos b)
  · have size : k * (b + 1) = k + k * b := by rw [Nat.mul_succ, Nat.add_comm]
    rw [size]
    refine ⟨?_, fun n path => ?_⟩
    · simpa using along 0 (k + k * b)
    · have := progress path
      omega

private theorem total (xs : List Nat) (b : Nat) :
    (xs.map (fun _ => b)).sum = xs.length * b := by
  induction xs with
  | nil => simp
  | cons _ _ ih =>
    rw [List.map_cons, List.sum_cons, ih, List.length_cons, Nat.succ_mul, Nat.add_comm]

/-- In this family the least uniform allowance is exactly k times b. -/
theorem sharp (k b r : Nat) : Bound (express k b) line r ↔ k * b ≤ r := by
  obtain ⟨_, length, sub, cover, _, before, after⟩ := chain k b
  constructor
  · intro bound
    obtain ⟨e, now, _, le⟩ := (bound 0 _).2 k before
    have := after.2 e now.1
    omega
  · intro le
    have bound := many_targets (express k b) line (stops k b) (fun _ => b) sub cover
    rw [total, length] at bound
    intro x y
    refine ⟨(bound x y).1, ?_⟩
    intro d best
    obtain ⟨e, next, lo, hi⟩ := (bound x y).2 d best
    exact ⟨e, next, lo, by omega⟩

/-!
The 61 instruments in the 1 January 2025 sample, numbered from zero in
lexicographic order by identifier. Row i lists all targets of i in the
original graph. The external replay checks each row against the evidence.
-/

abbrev Instrument := Fin 61

def rows : List (List Nat) := [
  [22, 25],  -- 0 anaw/2016/1
  [17, 20, 24, 25, 30],  -- 1 anaw/2016/3
  [14, 17],  -- 2 anaw/2019/4
  [17, 30, 40, 45],  -- 3 asp/2002/13
  [20, 23, 24, 29],  -- 4 asp/2003/1
  [3, 23, 35],  -- 5 asp/2016/1
  [26, 42],  -- 6 asp/2016/19
  [8],  -- 7 nia/2011/25
  [7, 11, 36],  -- 8 nia/2014/8
  [],  -- 9 nia/2022/20
  [56],  -- 10 nisi/1995/2994
  [27, 56],  -- 11 nisi/1996/1919
  [3, 45],  -- 12 ssi/2004/520
  [3, 12, 40, 45, 60],  -- 13 ssi/2015/446
  [],  -- 14 ukpga/1965/22
  [11, 18, 23, 27, 33, 35, 46],  -- 15 ukpga/1971/77
  [15, 25, 27, 31, 36],  -- 16 ukpga/1972/70
  [2],  -- 17 ukpga/1978/30
  [15, 17, 33],  -- 18 ukpga/1981/61
  [17, 36, 45],  -- 19 ukpga/1983/54
  [16, 17, 23, 24, 25, 29],  -- 20 ukpga/1984/27
  [0, 22, 36, 45],  -- 21 ukpga/1985/70
  [0, 17, 21, 25, 26, 27, 36],  -- 22 ukpga/1988/50
  [17, 20, 31],  -- 23 ukpga/1988/52
  [16, 17, 20, 25, 27, 35, 36],  -- 24 ukpga/1990/43
  [16, 17, 22, 24, 48],  -- 25 ukpga/1990/8
  [16, 17, 27, 34, 38, 42],  -- 26 ukpga/1992/4
  [16, 17, 24, 26, 36, 40, 45, 54, 56],  -- 27 ukpga/1996/18
  [17],  -- 28 ukpga/1997/12
  [6, 16, 17, 24, 25, 40],  -- 29 ukpga/1997/8
  [3, 16, 17, 25, 45],  -- 30 ukpga/2000/36
  [11, 16, 17, 27, 32, 36, 41, 45, 48, 50],  -- 31 ukpga/2000/8
  [16, 17, 18, 27, 31, 36, 44, 45, 58],  -- 32 ukpga/2002/40
  [15, 18, 31, 37],  -- 33 ukpga/2002/41
  [3, 10, 11, 17, 18, 19, 21, 23, 26, 27, 30, 31, 36, 40, 42],  -- 34 ukpga/2003/1
  [10, 15, 17, 18, 23, 24, 25, 31, 33, 37, 45, 46],  -- 35 ukpga/2003/44
  [16, 17, 30, 31, 32, 35, 41, 44, 45, 50, 53, 58],  -- 36 ukpga/2006/46
  [14, 17, 22, 25, 27, 30, 31, 32, 33, 35, 38, 45],  -- 37 ukpga/2007/15
  [17, 18, 21, 26, 31, 34, 36, 37, 39],  -- 38 ukpga/2007/3
  [11, 17, 23, 24, 25, 26, 27, 29, 31, 34, 36, 38, 50],  -- 39 ukpga/2009/4
  [0, 3, 13, 15, 17, 18, 26, 27, 31, 33, 34, 37, 60],  -- 40 ukpga/2010/15
  [17, 23, 30, 31, 32, 33, 34, 36, 40, 50],  -- 41 ukpga/2012/21
  [26, 30, 34, 39],  -- 42 ukpga/2012/5
  [],  -- 43 ukpga/2013/2
  [0, 10, 17, 22, 23, 31, 32, 36, 41, 58],  -- 44 ukpga/2015/15
  [3, 11, 12, 16, 17, 19, 26, 27, 30, 31, 32, 33, 34, 35, 36, 37, 40, 41, 42, 56, 57],  -- 45 ukpga/2018/12
  [15, 17, 22, 23, 24, 25, 31, 35, 36, 37, 41, 42, 45, 47],  -- 46 ukpga/2020/17
  [35],  -- 47 ukpga/2020/9
  [1, 12, 24, 25, 30, 35, 36, 40, 45, 57],  -- 48 ukpga/2021/30
  [45],  -- 49 ukpga/2022/20
  [31, 36, 41, 45, 48],  -- 50 ukpga/2023/29
  [15, 17, 31, 32, 35, 36, 40, 41, 45, 46],  -- 51 ukpga/2023/50
  [11, 13, 17, 23, 26, 27, 31, 32, 36, 45, 60],  -- 52 ukpga/2023/54
  [17, 31, 36, 41, 45],  -- 53 ukpga/2023/56
  [27],  -- 54 uksi/1998/1833
  [0, 16, 18, 21, 22, 23, 25, 28, 36, 37, 48, 60],  -- 55 uksi/1998/3132
  [17, 27, 30, 36],  -- 56 uksi/2002/253
  [3, 30, 45],  -- 57 uksi/2004/3391
  [36],  -- 58 uksi/2013/3134
  [15, 26, 27, 31, 34, 35, 36, 39, 42],  -- 59 uksi/2013/376
  [30, 40, 55]]  -- 60 uksi/2015/102

def original : Graph Instrument := fun x y => y.val ∈ (rows[x.val]?).getD []

/-- The Housing Act 1988 (22) and Environmental Protection Act 1990 (24)
lose their direct arrows to the Employment Rights Act 1996 (27). -/
def retained : Graph Instrument := fun x y =>
  original x y ∧ ¬((x = 22 ∨ x = 24) ∧ y = 27)

/-- Both arrows existed. The only two-step routes left go through the
Social Security Contributions and Benefits Act 1992 (26) and the
Local Government Act 1972 (16), respectively. -/
theorem certificate :
    (∀ x y, original x y ∧ ¬retained x y ↔ (x = 22 ∨ x = 24) ∧ y = 27) ∧
    (∀ z, retained 22 z ∧ retained z 27 ↔ z = 26) ∧
    (∀ z, retained 24 z ∧ retained z 27 ↔ z = 16) := by
  refine ⟨?_, ?_, ?_⟩
  · intro x y
    constructor
    · rintro ⟨edge, missing⟩
      by_cases gone : (x = 22 ∨ x = 24) ∧ y = 27
      · exact gone
      · exact False.elim (missing ⟨edge, gone⟩)
    · rintro ⟨rfl | rfl, rfl⟩ <;> unfold retained original <;> decide
  · unfold retained original
    decide
  · unfold retained original
    decide

private theorem two_or_more {G : Graph V} {x y : V} {n : Nat}
    (ne : x ≠ y) (missing : ¬G x y) (w : Walk G x y n) : 2 ≤ n := by
  cases w with
  | stay => exact False.elim (ne rfl)
  | step edge rest =>
    cases rest with
    | stay => exact False.elim (missing edge)
    | step => omega

/-- On these rows, one extra step is sufficient and sometimes necessary. -/
theorem dated (r : Nat) : Bound original retained r ↔ 1 ≤ r := by
  obtain ⟨deleted, housing, environment⟩ := certificate
  have sub : Subgraph retained original := fun _ _ h => h.1
  have into : Into original retained 27 := fun x y edge missing =>
    ((deleted x y).mp ⟨edge, missing⟩).2
  rw [← one_target original retained 27 r sub into]
  constructor
  · intro localTest
    have gone := (deleted 22 27).mpr ⟨.inl rfl, rfl⟩
    obtain ⟨m, w, le⟩ := localTest 22 27 gone.1 gone.2
    have := two_or_more (by decide : (22 : Instrument) ≠ 27) gone.2 w
    omega
  · intro pos x y edge missing
    rcases (deleted x y).mp ⟨edge, missing⟩ with ⟨rfl | rfl, rfl⟩
    · obtain ⟨one, two⟩ := (housing 26).mpr rfl
      exact ⟨2, .step one (.step two (.stay _)), by omega⟩
    · obtain ⟨one, two⟩ := (environment 16).mpr rfl
      exact ⟨2, .step one (.step two (.stay _)), by omega⟩

end Lexfold.Detours
