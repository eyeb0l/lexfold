import Init

/-!
A decision is one row. A feature can forget anything about the row. A rule
must return the same Boolean for every row with the same feature. The target
is an editorial vote, supplied as data. There is no model of legal validity.
-/

namespace Lexfold.Language

variable {R K L : Type} [DecidableEq K] [DecidableEq L]

def values (rs : List R) (f : R → K) := (rs.map f).eraseDups

def cell (rs : List R) (f : R → K) (k : K) := rs.filter fun x => f x == k

def yes (rs : List R) (f : R → K) (vote : R → Bool) (k : K) :=
  (cell rs f k).countP vote

def no (rs : List R) (f : R → K) (vote : R → Bool) (k : K) :=
  (cell rs f k).countP fun x => !vote x

def errors (rs : List R) (f : R → K) (vote : R → Bool) (rule : K → Bool) :=
  rs.countP fun x => rule (f x) != vote x

def bound (rs : List R) (f : R → K) (vote : R → Bool) :=
  ((values rs f).map fun k => min (yes rs f vote k) (no rs f vote k)).sum

/-- Ties go to no. Either answer incurs the same number of differences. -/
def majority (rs : List R) (f : R → K) (vote : R → Bool) (k : K) :=
  decide (no rs f vote k < yes rs f vote k)

private theorem distinct (ks : List K) : ks.eraseDups.Nodup := by
  match ks with
  | [] => simp
  | k :: rest =>
    rw [List.eraseDups_cons, List.nodup_cons]
    exact ⟨by simp, distinct _⟩
termination_by ks.length
decreasing_by exact Nat.lt_succ_of_le (List.length_filter_le _ _)

/-- Splitting an arbitrary count across observed values counts each row once.
Rows need not be distinct, and the data need not be sorted by feature. -/
private theorem partition (rs : List R) (f : R → K) (p : R → Bool)
    (ks : List K) (uniq : ks.Nodup) (cover : ∀ x ∈ rs, f x ∈ ks) :
    rs.countP p = (ks.map fun k => (cell rs f k).countP p).sum := by
  induction ks generalizing rs with
  | nil => cases rs <;> simp_all
  | cons k ks ih =>
    obtain ⟨fresh, unique⟩ := List.nodup_cons.mp uniq
    let rest := rs.filter fun x => !(f x == k)
    have covered : ∀ x ∈ rest, f x ∈ ks := by
      intro x hx
      have ⟨mem, ne⟩ := List.mem_filter.mp hx
      exact (List.mem_cons.mp (cover x mem)).resolve_left (by simpa using ne)
    have same (v : K) (hv : v ∈ ks) : cell rest f v = cell rs f v := by
      have ne : v ≠ k := fun h => fresh (h ▸ hv)
      unfold cell rest
      rw [List.filter_filter]
      apply List.filter_congr
      intro x _
      by_cases h : f x = v <;> simp [h, ne]
    rw [List.countP_eq_countP_filter_add rs p (fun x => f x == k), List.map_cons,
        List.sum_cons, ih rest unique covered]
    apply congrArg (Nat.add ((cell rs f k).countP p))
    apply congrArg List.sum
    exact List.map_congr_left fun v hv => by rw [same v hv]

theorem by_value (rs : List R) (f : R → K) (vote : R → Bool) (rule : K → Bool) :
    errors rs f vote rule =
      ((values rs f).map fun k => if rule k then no rs f vote k else yes rs f vote k).sum := by
  unfold errors
  rw [partition rs f _ (values rs f) (distinct _) (fun x hx => by
    simp only [values, List.mem_eraseDups]
    exact List.mem_map.mpr ⟨x, hx, rfl⟩)]
  apply congrArg List.sum
  apply List.map_congr_left
  intro k _
  cases h : rule k <;> simp only [Bool.false_eq_true, ↓reduceIte, no, yes] <;>
    apply List.countP_congr <;> intro x hx <;>
    have e := beq_iff_eq.mp (List.mem_filter.mp hx).2 <;> simp [e, h]

theorem lower_bound (rs : List R) (f : R → K) (vote : R → Bool) (rule : K → Bool) :
    bound rs f vote ≤ errors rs f vote rule := by
  rw [by_value]
  unfold bound
  induction values rs f with
  | nil => exact Nat.le_refl _
  | cons k ks ih =>
    rw [List.map_cons, List.sum_cons, List.map_cons, List.sum_cons]
    exact Nat.add_le_add (by split <;> omega) ih

theorem attained (rs : List R) (f : R → K) (vote : R → Bool) :
    errors rs f vote (majority rs f vote) = bound rs f vote := by
  rw [by_value]
  apply congrArg List.sum
  apply List.map_congr_left
  intro k _
  simp only [majority, decide_eq_true_eq]
  split <;> omega

theorem refinement (rs : List R) (f : R → K) (coarsen : K → L) (vote : R → Bool) :
    bound rs f vote ≤ bound rs (coarsen ∘ f) vote := by
  rw [← attained rs (coarsen ∘ f) vote]
  exact lower_bound rs f vote (majority rs (coarsen ∘ f) vote ∘ coarsen)

/-- Select the whole group whenever it contains at least one positive. -/
def review (rs : List R) (f : R → K) (vote : R → Bool) (k : K) :=
  rs.any fun r => f r == k && vote r

def Covers (rs : List R) (f : R → K) (vote : R → Bool) (rule : K → Bool) :=
  ∀ x ∈ rs, vote x = true → rule (f x) = true

def opened (rs : List R) (f : R → K) (rule : K → Bool) :=
  rs.countP fun x => rule (f x)

theorem covers_all (rs : List R) (f : R → K) (vote : R → Bool) :
    Covers rs f vote (review rs f vote) := by
  intro x hx positive
  exact List.any_eq_true.mpr ⟨x, hx, by simp [positive]⟩

theorem least_reading (rs : List R) (f : R → K) (vote : R → Bool) (rule : K → Bool)
    (covers : Covers rs f vote rule) :
    opened rs f (review rs f vote) ≤ opened rs f rule := by
  apply List.countP_mono_left
  intro x _ selected
  obtain ⟨y, hy, same⟩ := List.any_eq_true.mp selected
  simp only [Bool.and_eq_true, beq_iff_eq] at same
  rw [← same.1]
  exact covers y hy same.2

/-!
Projection of the 67 matching neutral citations in the UK Supreme Court
study. The two contested readings are separate switches. Each integer is
one matched expression in document order. Its tens digit gives the family.
No page number, position, citation, year or vote is a feature.
-/

inductive Vote where
  | both | neither | cobalt | foodrise
  deriving DecidableEq

structure Reading where
  year : Nat
  number : Nat
  decision : Vote
  hits : List Nat

def resolve (cobalt foodrise : Bool) (r : Reading) : Bool :=
  match r.decision with
  | .both => true
  | .neither => false
  | .cobalt => cobalt
  | .foodrise => foodrise

def lexicon : List (Nat × String) := [
  (10, "overrule"), (11, "overruled"), (12, "overruling"),
  (20, "depart from"), (21, "departing from"), (22, "departed from"),
  (23, "departs from"), (24, "departs fundamentally from"),
  (25, "departed in skf from"), (26, "depart further from"),
  (30, "disapprove"), (31, "disapproved"), (32, "disapproving"),
  (40, "wrongly decided"), (50, "should not be followed"),
  (51, "should no longer be followed")]

def sample : List Reading := [
  ⟨2024, 1, .both, [20, 20, 10, 40, 40, 10, 40, 50, 40, 20, 22, 11, 11, 40, 11, 12]⟩,
  ⟨2024, 2, .neither, [50]⟩,
  ⟨2024, 5, .neither, [20]⟩,
  ⟨2024, 7, .both, [31, 51]⟩,
  ⟨2024, 11, .neither, [20, 21, 21]⟩,
  ⟨2024, 12, .neither, [20, 20, 20]⟩,
  ⟨2024, 16, .neither, [22, 20]⟩,
  ⟨2024, 17, .neither, [20]⟩,
  ⟨2024, 18, .neither, [11, 21, 11, 11, 11]⟩,
  ⟨2024, 19, .neither, [20]⟩,
  ⟨2024, 20, .neither, [21]⟩,
  ⟨2024, 21, .neither, [20]⟩,
  ⟨2024, 22, .neither, [11, 20, 20, 20]⟩,
  ⟨2024, 23, .both, [11, 12]⟩,
  ⟨2024, 24, .neither, [20, 20, 20, 20, 20, 21, 20, 20, 20, 20, 20, 20, 20, 20, 20, 20, 20, 20, 20, 11, 20, 20, 22, 20, 20, 20, 20, 20, 20, 20, 31, 20, 20, 20, 20, 20, 20, 20, 20, 20, 20, 20, 20, 20, 20, 12, 20, 23]⟩,
  ⟨2024, 26, .neither, [20]⟩,
  ⟨2024, 27, .neither, [30, 11, 31]⟩,
  ⟨2024, 28, .neither, [21, 21]⟩,
  ⟨2024, 32, .neither, [20]⟩,
  ⟨2024, 33, .both, [40, 21]⟩,
  ⟨2024, 36, .neither, [20, 22, 20, 23, 23]⟩,
  ⟨2024, 37, .neither, [21]⟩,
  ⟨2024, 39, .both, [11, 40, 40, 20]⟩,
  ⟨2024, 40, .cobalt, [11, 21, 24, 21]⟩,
  ⟨2024, 41, .neither, [23]⟩,
  ⟨2024, 43, .neither, [20, 40]⟩,
  ⟨2025, 3, .both, [40]⟩,
  ⟨2025, 9, .neither, [21, 31]⟩,
  ⟨2025, 10, .neither, [21, 20, 20, 20, 20, 40, 20, 20, 20, 40, 11, 11, 10, 10, 10, 11, 10, 12, 12, 10, 40, 12, 20, 20, 11]⟩,
  ⟨2025, 12, .both, [10]⟩,
  ⟨2025, 15, .neither, [30, 21]⟩,
  ⟨2025, 17, .neither, [22]⟩,
  ⟨2025, 21, .neither, [12, 20, 12, 10, 10, 12, 12]⟩,
  ⟨2025, 22, .neither, [22]⟩,
  ⟨2025, 26, .neither, [22]⟩,
  ⟨2025, 29, .neither, [20]⟩,
  ⟨2025, 30, .neither, [22, 23]⟩,
  ⟨2025, 32, .neither, [22]⟩,
  ⟨2025, 33, .neither, [20, 31, 20, 20, 40, 11]⟩,
  ⟨2025, 34, .neither, [20, 20, 20, 20, 11, 40, 11]⟩,
  ⟨2025, 37, .neither, [20, 20, 21, 22, 21]⟩,
  ⟨2025, 40, .neither, [21, 21]⟩,
  ⟨2025, 42, .neither, [20, 20, 21, 20, 22, 20, 20, 22, 20, 11, 11, 11, 20, 21, 22, 10, 21, 22, 22]⟩,
  ⟨2025, 43, .neither, [23, 22]⟩,
  ⟨2025, 44, .neither, [20]⟩,
  ⟨2025, 46, .neither, [22, 25, 21]⟩,
  ⟨2025, 47, .neither, [20, 20, 20, 20, 20, 20, 21, 21]⟩,
  ⟨2026, 1, .neither, [20]⟩,
  ⟨2026, 2, .neither, [11, 20, 10, 30, 22]⟩,
  ⟨2026, 3, .both, [50, 50, 50, 20, 10, 21, 12]⟩,
  ⟨2026, 5, .both, [11, 11, 11, 11, 11, 10, 11, 10, 20, 11, 11, 10, 11, 12, 10, 11, 11, 10, 11]⟩,
  ⟨2026, 6, .both, [10, 31, 40, 20, 12]⟩,
  ⟨2026, 8, .neither, [20]⟩,
  ⟨2026, 15, .neither, [20, 20, 21, 10]⟩,
  ⟨2026, 16, .both, [20, 20, 20, 20, 21, 40, 20, 20, 21, 20, 22, 11, 11, 20, 22, 11, 10, 50, 10]⟩,
  ⟨2026, 17, .neither, [10, 32]⟩,
  ⟨2026, 18, .neither, [20]⟩,
  ⟨2026, 19, .neither, [11, 10]⟩,
  ⟨2026, 21, .neither, [22]⟩,
  ⟨2026, 23, .neither, [20, 10, 21, 20]⟩,
  ⟨2026, 24, .neither, [11, 11, 11, 20, 11, 11, 40, 12, 40, 11, 22, 40]⟩,
  ⟨2026, 25, .neither, [22, 20, 20, 20, 21, 21, 21, 20, 20]⟩,
  ⟨2026, 28, .neither, [31, 32, 22]⟩,
  ⟨2026, 30, .neither, [31, 20]⟩,
  ⟨2026, 32, .neither, [26]⟩,
  ⟨2026, 37, .foodrise, [31, 20, 40, 20, 10]⟩,
  ⟨2026, 38, .neither, [11, 11]⟩]

inductive View where
  | anyHit | overrule | total | twoCounts | fiveCounts | order | wording
  deriving DecidableEq

def families (r : Reading) := r.hits.map (· / 10)

def project (v : View) (r : Reading) : List Nat :=
  match v with
  | .anyHit => [(!r.hits.isEmpty).toNat]
  | .overrule => [((families r).contains 1).toNat]
  | .total => [r.hits.length]
  | .twoCounts => [r.hits.length, (families r).count 1]
  | .fiveCounts => [1, 2, 3, 4, 5].map fun k => (families r).count k
  | .order => families r
  | .wording => r.hits

def views : List View := [.anyHit, .overrule, .total, .twoCounts, .fiveCounts, .order, .wording]

def scores (cobalt foodrise : Bool) := views.map fun v =>
  let vote := resolve cobalt foodrise
  (bound sample (project v) vote, opened sample (project v) (review sample (project v) vote))

-- Separate reductions keep the memory required by a checker per claim small.
private theorem agreed :
    scores false false = [(11,67), (11,67), (9,56), (7,49), (2,14), (1,13), (0,11)] := by
  decide +kernel

private theorem addFoodrise :
    scores false true = [(12,67), (12,67), (10,56), (7,50), (2,15), (1,14), (0,12)] := by
  decide +kernel

private theorem addCobalt :
    scores true false = [(12,67), (12,67), (10,56), (8,49), (3,18), (2,15), (0,12)] := by
  decide +kernel

private theorem allPositive :
    scores true true = [(13,67), (13,67), (11,56), (8,50), (3,19), (2,16), (0,13)] := by
  decide +kernel

/-- Both minima for all four resolutions, in the order of `views`. -/
theorem sharp_scores (cobalt foodrise : Bool) :
    let a := cobalt.toNat
    let b := foodrise.toNat
    scores cobalt foodrise = [
      (11+a+b, 67), (11+a+b, 67), (9+a+b, 56), (7+a, 49+b),
      (2+a, 14+4*a+b), (1+a, 13+2*a+b), (0, 11+a+b)] := by
  cases cobalt <;> cases foodrise
  · exact agreed
  · exact addFoodrise
  · exact addCobalt
  · exact allPositive

/-- Look for another positive with an identical feature outside this year. -/
def transfer (rs : List Reading) (f : Reading → K) (vote : Reading → Bool) (r : Reading) :=
  review (rs.filter fun x => x.year != r.year) f vote (f r)

/-- A certificate describing the observed positive totals only. -/
def yearOfTotal : Nat → Nat
  | 2 | 4 | 16 => 2024
  | 1 => 2025
  | 5 | 7 | 19 => 2026
  | _ => 0

theorem positive_year (cobalt foodrise : Bool) (r : Reading) (hr : r ∈ sample)
    (pos : resolve cobalt foodrise r = true) :
    yearOfTotal r.hits.length = r.year := by
  have checked : sample.all (fun x =>
      !resolve true true x || yearOfTotal x.hits.length == x.year) = true := by decide
  have accepted : resolve true true r = true := by
    cases h : r.decision <;> simp [resolve, h] at pos ⊢
  have ok := List.all_eq_true.mp checked r hr
  simpa only [accepted, Bool.not_true, Bool.false_or, beq_iff_eq] using ok

/-- Even a finer key fails to transfer positives if equality of the keys
implies equality of the total number of matches. -/
theorem no_reuse (cobalt foodrise : Bool) (f : Reading → K)
    (keeps : ∀ x ∈ sample, ∀ y ∈ sample, f x = f y → x.hits.length = y.hits.length) :
    sample.countP (fun x =>
      resolve cobalt foodrise x && transfer sample f (resolve cobalt foodrise) x) = 0 := by
  rw [List.countP_eq_zero]
  intro x hx h
  simp only [Bool.and_eq_true, transfer, review, List.any_eq_true,
             List.mem_filter, beq_iff_eq, bne_iff_ne] at h
  obtain ⟨px, y, ⟨hy, different⟩, same, py⟩ := h
  apply different
  rw [← positive_year cobalt foodrise y hy py, ← positive_year cobalt foodrise x hx px,
      keeps y hy x hx same]

/-- The five detailed views all retain the total on this sample. -/
theorem detailed_views (cobalt foodrise : Bool) (v : View)
    (h₁ : v ≠ .anyHit) (h₂ : v ≠ .overrule) :
    sample.countP (fun x => resolve cobalt foodrise x &&
      transfer sample (project v) (resolve cobalt foodrise) x) = 0 := by
  have counts : sample.all (fun x => (project .fiveCounts x).sum == x.hits.length) = true :=
    by decide
  apply no_reuse
  intro x hx y hy same
  cases v with
  | anyHit => contradiction
  | overrule => contradiction
  | total | twoCounts => exact (List.cons.inj same).1
  | fiveCounts =>
    have a := beq_iff_eq.mp (List.all_eq_true.mp counts x hx)
    have b := beq_iff_eq.mp (List.all_eq_true.mp counts y hy)
    exact a.symm.trans ((congrArg List.sum same).trans b)
  | order => simpa only [project, families, List.length_map] using congrArg List.length same
  | wording => exact congrArg List.length same

end Lexfold.Language
