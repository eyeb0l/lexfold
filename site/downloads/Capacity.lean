import Init

/-!
The rows are flats. An empty row never counts. A nonempty row lists all
the facts that must hold to credit that flat, including admission of each
person and any disputed coverage of a particular interest. Reusing a
number means asking the same question. Distinct unknowns vary freely.
The model takes the selection of the questions as given.
-/
namespace Lexfold.Capacity

abbrev Answers := Nat → Bool
abbrev Block := List (List Nat)

def point (a : Answers) (row : List Nat) : Nat :=
  if row ≠ [] ∧ row.all a then 1 else 0

def score (b : Block) (a : Answers) : Nat := (b.map (point a)).sum
def reach (b : Block) (i : Nat) : Nat := (b.filter fun row => row.contains i).length

def fill (a : Answers) (holes : List Nat) (v : Bool) : Answers :=
  fun i => if i ∈ holes then v else a i

abbrev Fits (base : Answers) (holes : List Nat) (a : Answers) : Prop :=
  ∀ i, i ∉ holes → a i = base i

abbrev Possible (b : Block) (base : Answers) (holes : List Nat) (n : Nat) : Prop :=
  ∃ a, Fits base holes a ∧ score b a = n

abbrev Apart (x y : Answers) (i : Nat) : Prop := ∀ j, j ≠ i → x j = y j

/-- Set the selected missing answers one way and the remainder the other. -/
def trial (a : Answers) (holes selected : List Nat) (v : Bool) : Answers :=
  fun i => if i ∈ holes then if i ∈ selected then v else !v else a i

abbrev Agree (holes selected : List Nat) (v : Bool) (x : Answers) : Prop :=
  ∀ i, i ∈ holes → i ∈ selected → x i = v

theorem completion (base : Answers) (holes : List Nat) (v : Bool) :
    Fits base holes (fill base holes v) := by
  intro i hi
  simp [fill, hi]

theorem increasing (b : Block) (x y : Answers) (more : ∀ i, x i = true → y i = true) :
    score b x ≤ score b y := by
  induction b with
  | nil => exact Nat.le_refl _
  | cons r rs ih =>
    have h : point x r ≤ point y r := by
      unfold point
      split
      · next given =>
        have hy : r.all y = true := List.all_eq_true.mpr fun i hi =>
          more i (List.all_eq_true.mp given.2 i hi)
        simp [given.1, hy]
      · exact Nat.zero_le _
    simp only [score, List.map_cons, List.sum_cons] at ih ⊢
    exact Nat.add_le_add h ih

theorem extremes (b : Block) (base : Answers) (holes : List Nat) (n : Nat)
    (h : Possible b base holes n) :
    score b (fill base holes false) ≤ n ∧ n ≤ score b (fill base holes true) := by
  obtain ⟨a, fit, rfl⟩ := h
  constructor
  · apply increasing
    intro i
    by_cases hi : i ∈ holes
    · simp [fill, hi]
    · simp [fill, hi, fit i hi]
  · apply increasing
    intro i
    by_cases hi : i ∈ holes
    · simp [fill, hi]
    · simp [fill, hi, fit i hi]

theorem one_answer (b : Block) (base : Answers) (i n : Nat) :
    Possible b base [i] n ↔
      n = score b (fill base [i] false) ∨ n = score b (fill base [i] true) := by
  constructor
  · rintro ⟨a, h, rfl⟩
    have ha : a = fill base [i] (a i) := by
      funext j
      by_cases same : j = i
      · simp [fill, same]
      · simp [fill, same, h j (by simpa)]
    have eq := congrArg (score b) ha
    cases ht : a i with
    | false => left; rwa [ht] at eq
    | true => right; rwa [ht] at eq
  · rintro (rfl | rfl) <;> exact ⟨_, completion _ _ _, rfl⟩

theorem one_step (b : Block) (x y : Answers) (i : Nat) (h : Apart x y i) :
    score b y ≤ score b x + reach b i := by
  induction b with
  | nil => simp [score, reach]
  | cons r rs ih =>
    by_cases hi : i ∈ r
    · have hz : point y r ≤ 1 := by unfold point; split <;> decide
      simp only [score, reach, List.map_cons, List.sum_cons, List.filter_cons,
                 List.contains_eq_mem, decide_eq_true_eq, ite_eq_left hi, List.length_cons] at ih ⊢
      omega
    · have he : point x r = point y r := by
        have ha : r.all x = r.all y := by
          apply Bool.eq_iff_iff.mpr
          simp only [List.all_eq_true]
          have hor (j : Nat) (hj : j ∈ r) : x j = y j :=
            h j (fun eq => hi (eq ▸ hj))
          exact ⟨fun g j hj => (hor j hj) ▸ g j hj, fun g j hj => (hor j hj).symm ▸ g j hj⟩
        simp only [point, ha]
      simp only [score, reach, List.map_cons, List.sum_cons, List.filter_cons,
                 List.contains_eq_mem, decide_eq_true_eq, ite_eq_right hi] at ih ⊢
      omega

/-- Turn the missing answers on one by one. If the outcome can change, a
single step reaches the threshold with the other answers held fixed. -/
theorem crossing (b : Block) (base : Answers) (holes : List Nat) (t : Nat)
    (lo : score b (fill base holes false) < t)
    (hi : t ≤ score b (fill base holes true)) :
    ∃ i ∈ holes, ∃ x y, Fits base holes x ∧ Fits base holes y ∧ Apart x y i ∧
      score b x < t ∧ t ≤ score b y := by
  induction holes generalizing base with
  | nil =>
    have same : fill base [] false = fill base [] true := by funext i; simp [fill]
    rw [same] at lo
    omega
  | cons i rest ih =>
    let off := fill base [i] false
    let on' := fill base [i] true
    have nested (v : Bool) : fill base (i :: rest) v = fill (fill base [i] v) rest v := by
      funext j
      by_cases hj : j ∈ rest <;> simp [fill, hj]
    have liftFit (v : Bool) (a : Answers) (h : Fits (fill base [i] v) rest a) :
        Fits base (i :: rest) a := by
      intro j hj
      simp only [List.mem_cons, not_or] at hj
      rw [h j hj.2]
      simp [fill, hj.1]
    rw [nested] at lo hi
    by_cases h : t ≤ score b (fill off rest true)
    · obtain ⟨j, hj, x, y, hx, hy, hxy, l, u⟩ := ih off lo h
      exact ⟨j, List.mem_cons_of_mem _ hj, x, y, liftFit _ _ hx, liftFit _ _ hy, hxy, l, u⟩
    · refine ⟨i, by simp, fill off rest true, fill on' rest true,
              liftFit _ _ (completion _ _ _), liftFit _ _ (completion _ _ _), ?_, Nat.lt_of_not_ge h, hi⟩
      intro j ne
      simp [off, on', fill, ne]

theorem gap (b : Block) (base : Answers) (holes : List Nat) (l u : Nat)
    (low : Possible b base holes l) (high : Possible b base holes u) (lt : l < u)
    (adjacent : ∀ n, l < n → n < u → ¬ Possible b base holes n) :
    ∃ i ∈ holes, u ≤ l + reach b i := by
  have l' := (extremes _ _ _ _ low).1
  have u' := (extremes _ _ _ _ high).2
  obtain ⟨i, hi, x, y, hx, _, diff, before, after⟩ :=
    crossing b base holes u (by omega) u'
  have prev : score b x ≤ l := by
    apply Nat.le_of_not_gt
    intro gt
    exact adjacent _ gt before ⟨x, hx, rfl⟩
  have step := one_step b x y i diff
  exact ⟨i, hi, by omega⟩

theorem no_holes (b : Block) (base : Answers) (holes : List Nat) (n : Nat)
    (locality : ∀ i ∈ holes, reach b i ≤ 1) :
    Possible b base holes n ↔
      score b (fill base holes false) ≤ n ∧ n ≤ score b (fill base holes true) := by
  refine ⟨extremes b base holes n, ?_⟩
  rintro ⟨lo, hi⟩
  rcases Nat.eq_or_lt_of_le lo with same | lt
  · exact ⟨_, completion _ _ false, same⟩
  obtain ⟨i, h, x, y, _, fit, apart, before, after⟩ := crossing b base holes n lt hi
  have step := one_step b x y i apart
  have bound := locality i h
  exact ⟨y, fit, by omega⟩

/-- A batch of positive findings settles the threshold exactly when it
still does so with every remaining uncertainty resolved against credit. -/
theorem sufficient (b : Block) (a : Answers) (us s : List Nat) (t : Nat) :
    (∀ x, Fits a us x → Agree us s true x → t ≤ score b x) ↔
      t ≤ score b (trial a us s true) := by
  constructor
  · intro h
    exact h _ (fun i hi => by simp [trial, hi]) (fun i hi hs => by simp [trial, hi, hs])
  · intro h x fit yes
    apply Nat.le_trans h
    apply increasing
    intro i
    by_cases hi : i ∈ us
    · by_cases hs : i ∈ s
      · exact fun _ => yes _ hi hs
      · simp [trial, hi, hs]
    · simp [trial, hi, fit i hi]

/-- For a batch of negative findings use the opposite extreme. -/
theorem blocking (b : Block) (a : Answers) (us s : List Nat) (t : Nat) :
    (∀ x, Fits a us x → Agree us s false x → score b x < t) ↔
      score b (trial a us s false) < t := by
  constructor
  · intro h
    exact h _ (fun i hi => by simp [trial, hi]) (fun i hi hs => by simp [trial, hi, hs])
  · intro h x fit no
    apply Nat.lt_of_le_of_lt _ h
    apply increasing
    intro i
    by_cases hi : i ∈ us
    · by_cases hs : i ∈ s
      · simp [no _ hi hs]
      · simp [trial, hi, hs]
    · simp [trial, hi, fit i hi]

/-- Two distinct tenant groups, more than two qualifying flats. The first
group participates in full. The second stays out. No partial credit. -/
theorem two_groups (a b empty : Nat) (more : 2 < a + b) :
    ((a + b = 2 ∧ a = 2) ∨ (a + b ≠ 2 ∧ a + b + empty ≤ 2 * a)) ↔
      b + empty ≤ a := by
  omega

end Lexfold.Capacity
