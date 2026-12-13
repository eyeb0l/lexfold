import Init

/-! An instruction addresses positions later in its own ordered list. The
    position map and the reading of the words are inputs to these results.
    Host numbers include the edition. Receiver zero means that the opening
    does not assign the amendments to one numbered section. -/
namespace Lexfold.Scope

inductive Connector where
  | one | pair | span
  deriving DecidableEq

structure Direction where
  host : Nat
  start : Nat
  lo : Nat
  hi : Nat
  how : Connector
  receiver : Nat

def valid (d : Direction) : Prop :=
  d.start < d.lo ∧ d.lo ≤ d.hi ∧ (d.how = .one ↔ d.lo = d.hi)

instance (d : Direction) : Decidable (valid d) := by unfold valid; infer_instance

def covers (d : Direction) (n : Nat) : Prop :=
  d.lo ≤ n ∧ n ≤ d.hi ∧ (d.how = .pair → n = d.lo ∨ n = d.hi)

instance (d : Direction) (n : Nat) : Decidable (covers d n) := by unfold covers; infer_instance

def positions (d : Direction) : List Nat :=
  match d.how with
  | .one => [d.lo]
  | .pair => [d.lo, d.hi]
  | .span => List.range' d.lo (d.hi + 1 - d.lo)

theorem membership (d : Direction) (n : Nat) (ok : valid d) :
    n ∈ positions d ↔ covers d n := by
  cases e : d.how <;> simp [valid, covers, positions, e, List.mem_range'] at *
  · omega
  · omega
  · constructor
    · rintro ⟨i, hi, e⟩
      omega
    · intro h
      exact ⟨n - d.lo, by omega, by omega⟩

theorem interval_exact (d : Direction) :
    (∀ n, (d.lo ≤ n ∧ n ≤ d.hi) ↔ covers d n) ↔
      (d.how ≠ .pair ∨ d.hi ≤ d.lo + 1) := by
  constructor
  · intro h
    by_cases e : d.how = .pair
    · right
      specialize h (d.lo + 1)
      simp [covers, e] at h
      omega
    · exact Or.inl e
  · intro ok n
    unfold covers
    constructor
    · rintro ⟨l, h⟩
      refine ⟨l, h, ?_⟩
      intro pair
      have short := ok.resolve_left (fun neq => neq pair)
      omega
    · exact fun h => ⟨h.1, h.2.1⟩

-- A sufficient, stronger-than-necessary check for unique membership.
def apart (a b : Direction) : Prop :=
  a.host ≠ b.host ∨ a.hi < b.lo ∨ b.hi < a.lo

instance (a b : Direction) : Decidable (apart a b) := by unfold apart; infer_instance

theorem unique_of_apart {xs : List Direction} {a b : Direction} {n : Nat}
    (checked : xs.Pairwise apart) (ha : a ∈ xs) (hb : b ∈ xs)
    (same : a.host = b.host) (ca : covers a n) (cb : covers b n) : a = b := by
  induction xs with
  | nil => simp at ha
  | cons d ds ih =>
    obtain ⟨first, rest⟩ := List.pairwise_cons.mp checked
    rcases List.mem_cons.mp ha with eq | laterA
    · subst d
      rcases List.mem_cons.mp hb with eq | laterB
      · exact eq.symm
      · have sep := first b laterB
        unfold apart at sep
        unfold covers at ca cb
        omega
    · rcases List.mem_cons.mp hb with eq | laterB
      · subst d
        have sep := first a laterA
        unfold apart at sep
        unfold covers at ca cb
        omega
      · exact ih rest laterA laterB

-- The displayed and assigned section numbers index the same table of
-- (enactment, section) pairs. Link ordinals are comments, not features.
structure Probe where
  host : Nat
  position : Nat
  linked : Nat
  assigned : Nat

-- BEGIN DATA
def s62 : Direction := ⟨60, 1, 2, 4, .pair, 0⟩  -- ukpga/2025/26 section-62-1
def s105 : Direction := ⟨56, 1, 2, 4, .span, 19⟩  -- ukpga/2025/26 section-105-1

def observations : List Direction := [
  ⟨1, 2, 3, 6, .span, 1⟩,  -- asc/2025/1 section-10-2
  ⟨2, 1, 2, 2, .one, 0⟩,  -- asp/2025/1 section-2-1
  ⟨2, 3, 4, 4, .one, 0⟩,  -- asp/2025/1 section-2-3
  ⟨3, 1, 2, 3, .pair, 0⟩,  -- asp/2025/10 section-16-1
  ⟨3, 4, 5, 5, .one, 0⟩,  -- asp/2025/10 section-16-4
  ⟨4, 1, 2, 6, .span, 0⟩,  -- asp/2025/10 section-17-1
  ⟨4, 7, 8, 8, .one, 0⟩,  -- asp/2025/10 section-17-7
  ⟨5, 1, 2, 4, .span, 0⟩,  -- asp/2025/12 section-35-1
  ⟨5, 5, 6, 9, .span, 0⟩,  -- asp/2025/12 section-35-5
  ⟨6, 2, 3, 4, .pair, 0⟩,  -- asp/2025/12 section-60-2
  ⟨7, 2, 3, 4, .pair, 0⟩,  -- asp/2025/12 section-61-2
  ⟨9, 1, 2, 3, .pair, 0⟩,  -- asp/2025/14 section-9-1
  ⟨8, 1, 2, 6, .span, 0⟩,  -- asp/2025/14 section-11-1
  ⟨8, 7, 8, 12, .span, 0⟩,  -- asp/2025/14 section-11-7
  ⟨13, 1, 2, 2, .one, 0⟩,  -- asp/2025/15 section-3-1
  ⟨13, 3, 4, 7, .span, 0⟩,  -- asp/2025/15 section-3-3
  ⟨13, 8, 9, 9, .one, 0⟩,  -- asp/2025/15 section-3-8
  ⟨10, 1, 2, 10, .span, 0⟩,  -- asp/2025/15 section-15-1
  ⟨10, 11, 12, 13, .pair, 0⟩,  -- asp/2025/15 section-15-11
  ⟨11, 1, 2, 2, .one, 0⟩,  -- asp/2025/15 section-22-1
  ⟨11, 3, 4, 4, .one, 0⟩,  -- asp/2025/15 section-22-3
  ⟨12, 1, 2, 11, .span, 0⟩,  -- asp/2025/15 section-25-1
  ⟨12, 12, 13, 17, .span, 0⟩,  -- asp/2025/15 section-25-12
  ⟨12, 18, 19, 19, .one, 0⟩,  -- asp/2025/15 section-25-18
  ⟨14, 1, 2, 2, .one, 0⟩,  -- asp/2025/15 section-39-1
  ⟨14, 3, 4, 4, .one, 0⟩,  -- asp/2025/15 section-39-3
  ⟨15, 1, 2, 9, .span, 0⟩,  -- asp/2025/2 section-8-1
  ⟨15, 11, 12, 12, .one, 0⟩,  -- asp/2025/2 section-8-11
  ⟨17, 1, 2, 3, .pair, 0⟩,  -- asp/2025/4 section-2-1
  ⟨16, 1, 2, 3, .pair, 0⟩,  -- asp/2025/4 section-18-1
  ⟨16, 4, 5, 5, .one, 0⟩,  -- asp/2025/4 section-18-4
  ⟨18, 1, 2, 3, .pair, 0⟩,  -- asp/2025/5 section-3-1
  ⟨20, 1, 2, 11, .span, 0⟩,  -- asp/2025/9 section-8-1
  ⟨20, 12, 13, 13, .one, 0⟩,  -- asp/2025/9 section-8-12
  ⟨20, 14, 15, 15, .one, 0⟩,  -- asp/2025/9 section-8-14
  ⟨19, 1, 2, 3, .pair, 0⟩,  -- asp/2025/9 section-11-1
  ⟨19, 4, 5, 5, .one, 0⟩,  -- asp/2025/9 section-11-4
  ⟨31, 1, 2, 6, .span, 0⟩,  -- ukpga/2025/18 section-57-1
  ⟨32, 1, 2, 4, .span, 0⟩,  -- ukpga/2025/18 section-58-1
  ⟨33, 1, 2, 5, .span, 0⟩,  -- ukpga/2025/18 section-59-1
  ⟨34, 1, 2, 5, .span, 0⟩,  -- ukpga/2025/18 section-70-1
  ⟨35, 1, 2, 5, .span, 0⟩,  -- ukpga/2025/18 section-71-1
  ⟨35, 7, 8, 10, .span, 0⟩,  -- ukpga/2025/18 section-71-7
  ⟨36, 1, 2, 5, .span, 0⟩,  -- ukpga/2025/18 section-72-1
  ⟨36, 6, 7, 8, .pair, 0⟩,  -- ukpga/2025/18 section-72-6
  ⟨37, 2, 3, 9, .span, 0⟩,  -- ukpga/2025/18 section-74-2
  ⟨37, 10, 11, 13, .span, 0⟩,  -- ukpga/2025/18 section-74-10
  ⟨38, 1, 2, 3, .pair, 0⟩,  -- ukpga/2025/18 section-76-1
  ⟨38, 4, 5, 7, .span, 0⟩,  -- ukpga/2025/18 section-76-4
  ⟨39, 2, 3, 4, .pair, 0⟩,  -- ukpga/2025/18 section-78-2
  ⟨40, 2, 3, 5, .span, 0⟩,  -- ukpga/2025/18 section-80-2
  ⟨41, 1, 2, 4, .span, 0⟩,  -- ukpga/2025/18 section-86-1
  ⟨41, 5, 6, 7, .pair, 0⟩,  -- ukpga/2025/18 section-86-5
  ⟨42, 1, 2, 10, .span, 0⟩,  -- ukpga/2025/18 section-88-1
  ⟨43, 1, 2, 9, .span, 0⟩,  -- ukpga/2025/18 section-90-1
  ⟨44, 1, 2, 4, .span, 0⟩,  -- ukpga/2025/18 section-91-1
  ⟨45, 1, 2, 6, .span, 0⟩,  -- ukpga/2025/18 section-92-1
  ⟨46, 1, 2, 3, .pair, 0⟩,  -- ukpga/2025/18 section-94-1
  ⟨47, 1, 2, 3, .pair, 0⟩,  -- ukpga/2025/18 section-96-1
  ⟨21, 1, 2, 3, .pair, 0⟩,  -- ukpga/2025/18 section-103-1
  ⟨21, 4, 5, 6, .pair, 0⟩,  -- ukpga/2025/18 section-103-4
  ⟨22, 1, 2, 5, .span, 0⟩,  -- ukpga/2025/18 section-106-1
  ⟨23, 1, 2, 3, .pair, 0⟩,  -- ukpga/2025/18 section-112-1
  ⟨24, 1, 2, 8, .span, 0⟩,  -- ukpga/2025/18 section-115-1
  ⟨25, 1, 2, 5, .span, 0⟩,  -- ukpga/2025/18 section-117-1
  ⟨26, 1, 2, 4, .span, 0⟩,  -- ukpga/2025/18 section-125-1
  ⟨27, 1, 2, 10, .span, 0⟩,  -- ukpga/2025/18 section-126-1
  ⟨27, 3, 4, 10, .span, 23⟩,  -- ukpga/2025/18 section-126-3
  ⟨28, 1, 2, 6, .span, 0⟩,  -- ukpga/2025/18 section-127-1
  ⟨28, 2, 3, 5, .span, 22⟩,  -- ukpga/2025/18 section-127-2
  ⟨29, 1, 2, 4, .span, 0⟩,  -- ukpga/2025/18 section-128-1
  ⟨30, 1, 2, 3, .pair, 0⟩,  -- ukpga/2025/18 section-138-1
  ⟨53, 1, 2, 4, .span, 16⟩,  -- ukpga/2025/24 section-6-1
  ⟨54, 1, 2, 8, .span, 15⟩,  -- ukpga/2025/24 section-9-1
  ⟨48, 1, 2, 3, .pair, 0⟩,  -- ukpga/2025/24 section-14-1
  ⟨49, 1, 2, 6, .span, 0⟩,  -- ukpga/2025/24 section-19-1
  ⟨50, 1, 2, 3, .pair, 0⟩,  -- ukpga/2025/24 section-24-1
  ⟨51, 1, 2, 3, .pair, 4⟩,  -- ukpga/2025/24 section-27-1
  ⟨52, 8, 9, 10, .pair, 0⟩,  -- ukpga/2025/24 section-36-8
  ⟨59, 1, 2, 8, .span, 5⟩,  -- ukpga/2025/26 section-6-1
  ⟨61, 1, 2, 9, .span, 6⟩,  -- ukpga/2025/26 section-7-1
  ⟨62, 1, 2, 3, .pair, 0⟩,  -- ukpga/2025/26 section-9-1
  ⟨58, 1, 2, 4, .span, 0⟩,  -- ukpga/2025/26 section-50-1
  ⟨58, 5, 6, 6, .one, 0⟩,  -- ukpga/2025/26 section-50-5
  ⟨58, 7, 8, 8, .one, 0⟩,  -- ukpga/2025/26 section-50-7
  s62,  -- ukpga/2025/26 section-62-1
  s105,  -- ukpga/2025/26 section-105-1
  ⟨56, 5, 6, 8, .span, 20⟩,  -- ukpga/2025/26 section-105-5
  ⟨57, 1, 2, 3, .pair, 17⟩,  -- ukpga/2025/26 section-134-1
  ⟨57, 4, 5, 6, .pair, 18⟩,  -- ukpga/2025/26 section-134-4
  ⟨55, 1, 2, 5, .span, 0⟩,  -- ukpga/2025/26 schedule-3-paragraph-1
  ⟨55, 10, 11, 12, .pair, 0⟩,  -- ukpga/2025/26 schedule-3-paragraph-10
  ⟨63, 1, 2, 3, .pair, 0⟩,  -- ukpga/2025/27 section-1-1
  ⟨63, 4, 5, 6, .pair, 0⟩,  -- ukpga/2025/27 section-1-4
  ⟨65, 1, 2, 4, .span, 0⟩,  -- ukpga/2025/28 section-78-1
  ⟨66, 1, 2, 3, .pair, 0⟩,  -- ukpga/2025/28 section-96-1
  ⟨66, 4, 5, 7, .span, 0⟩,  -- ukpga/2025/28 section-96-4
  ⟨64, 1, 2, 6, .span, 10⟩,  -- ukpga/2025/28 section-102-1
  ⟨67, 5, 6, 7, .pair, 0⟩,  -- ukpga/2025/30 section-3-5
  ⟨68, 1, 2, 8, .span, 2⟩,  -- ukpga/2025/31 section-21-1
  ⟨69, 1, 2, 5, .span, 0⟩,  -- ukpga/2025/31 section-44-1
  ⟨69, 6, 7, 9, .span, 14⟩,  -- ukpga/2025/31 section-44-6
  ⟨69, 10, 11, 13, .span, 0⟩,  -- ukpga/2025/31 section-44-10
  ⟨69, 14, 15, 16, .pair, 29⟩,  -- ukpga/2025/31 section-44-14
  ⟨70, 1, 2, 3, .pair, 0⟩,  -- ukpga/2025/31 section-46-1
  ⟨71, 1, 2, 5, .span, 14⟩,  -- ukpga/2025/31 section-47-1
  ⟨73, 1, 2, 5, .span, 26⟩,  -- ukpga/2025/34 section-1-1
  ⟨85, 1, 2, 3, .pair, 0⟩,  -- ukpga/2025/34 section-2-1
  ⟨87, 1, 2, 4, .span, 0⟩,  -- ukpga/2025/34 section-3-1
  ⟨89, 1, 2, 4, .span, 0⟩,  -- ukpga/2025/34 section-4-1
  ⟨95, 1, 2, 9, .span, 0⟩,  -- ukpga/2025/34 section-6-1
  ⟨96, 1, 2, 8, .span, 0⟩,  -- ukpga/2025/34 section-7-1
  ⟨96, 2, 3, 7, .span, 25⟩,  -- ukpga/2025/34 section-7-2
  ⟨79, 1, 2, 7, .span, 24⟩,  -- ukpga/2025/34 section-11-1
  ⟨83, 1, 2, 4, .span, 0⟩,  -- ukpga/2025/34 section-12-1
  ⟨84, 2, 3, 5, .span, 0⟩,  -- ukpga/2025/34 section-18-2
  ⟨86, 1, 2, 4, .span, 7⟩,  -- ukpga/2025/34 section-21-1
  ⟨88, 1, 2, 6, .span, 3⟩,  -- ukpga/2025/34 section-32-1
  ⟨90, 1, 2, 4, .span, 0⟩,  -- ukpga/2025/34 section-48-1
  ⟨91, 1, 2, 5, .span, 9⟩,  -- ukpga/2025/34 section-49-1
  ⟨92, 1, 2, 5, .span, 8⟩,  -- ukpga/2025/34 section-51-1
  ⟨93, 1, 2, 3, .pair, 0⟩,  -- ukpga/2025/34 section-56-1
  ⟨94, 1, 2, 3, .pair, 0⟩,  -- ukpga/2025/34 section-57-1
  ⟨74, 1, 2, 3, .pair, 0⟩,  -- ukpga/2025/34 section-100-1
  ⟨74, 4, 5, 6, .pair, 0⟩,  -- ukpga/2025/34 section-100-4
  ⟨75, 1, 2, 5, .span, 0⟩,  -- ukpga/2025/34 section-101-1
  ⟨75, 6, 7, 9, .span, 0⟩,  -- ukpga/2025/34 section-101-6
  ⟨75, 10, 11, 13, .span, 0⟩,  -- ukpga/2025/34 section-101-10
  ⟨76, 1, 2, 5, .span, 0⟩,  -- ukpga/2025/34 section-103-1
  ⟨76, 6, 7, 9, .span, 0⟩,  -- ukpga/2025/34 section-103-6
  ⟨77, 1, 2, 3, .pair, 0⟩,  -- ukpga/2025/34 section-106-1
  ⟨77, 4, 5, 6, .pair, 0⟩,  -- ukpga/2025/34 section-106-4
  ⟨78, 1, 2, 6, .span, 0⟩,  -- ukpga/2025/34 section-109-1
  ⟨80, 1, 2, 4, .span, 0⟩,  -- ukpga/2025/34 section-110-1
  ⟨81, 1, 2, 5, .span, 0⟩,  -- ukpga/2025/34 section-111-1
  ⟨82, 1, 2, 4, .span, 0⟩,  -- ukpga/2025/34 section-113-1
  ⟨82, 5, 6, 9, .span, 0⟩,  -- ukpga/2025/34 section-113-5
  ⟨72, 2, 3, 5, .span, 0⟩,  -- ukpga/2025/34 schedule-2-paragraph-2
  ⟨72, 6, 7, 11, .span, 0⟩,  -- ukpga/2025/34 schedule-2-paragraph-6
  ⟨119, 1, 2, 6, .span, 0⟩,  -- ukpga/2025/36 section-9-1
  ⟨119, 2, 3, 5, .span, 13⟩,  -- ukpga/2025/36 section-9-2
  ⟨99, 1, 2, 11, .span, 0⟩,  -- ukpga/2025/36 section-18-1
  ⟨100, 1, 2, 3, .pair, 0⟩,  -- ukpga/2025/36 section-25-1
  ⟨101, 2, 3, 5, .span, 12⟩,  -- ukpga/2025/36 section-26-2
  ⟨102, 2, 3, 5, .span, 0⟩,  -- ukpga/2025/36 section-28-2
  ⟨103, 1, 2, 5, .span, 11⟩,  -- ukpga/2025/36 section-31-1
  ⟨104, 1, 2, 6, .span, 0⟩,  -- ukpga/2025/36 section-58-1
  ⟨105, 1, 2, 6, .span, 0⟩,  -- ukpga/2025/36 section-59-1
  ⟨106, 1, 2, 6, .span, 0⟩,  -- ukpga/2025/36 section-62-1
  ⟨107, 1, 2, 6, .span, 0⟩,  -- ukpga/2025/36 section-64-1
  ⟨108, 1, 2, 10, .span, 0⟩,  -- ukpga/2025/36 section-65-1
  ⟨109, 1, 2, 5, .span, 0⟩,  -- ukpga/2025/36 section-68-1
  ⟨110, 1, 2, 3, .pair, 0⟩,  -- ukpga/2025/36 section-69-1
  ⟨111, 1, 2, 3, .pair, 0⟩,  -- ukpga/2025/36 section-76-1
  ⟨112, 1, 2, 4, .span, 0⟩,  -- ukpga/2025/36 section-77-1
  ⟨113, 1, 2, 6, .span, 0⟩,  -- ukpga/2025/36 section-80-1
  ⟨114, 1, 2, 5, .span, 0⟩,  -- ukpga/2025/36 section-81-1
  ⟨115, 1, 2, 6, .span, 0⟩,  -- ukpga/2025/36 section-82-1
  ⟨116, 1, 2, 9, .span, 0⟩,  -- ukpga/2025/36 section-83-1
  ⟨117, 1, 2, 3, .pair, 0⟩,  -- ukpga/2025/36 section-84-1
  ⟨118, 1, 2, 3, .pair, 0⟩,  -- ukpga/2025/36 section-85-1
  ⟨97, 1, 2, 23, .span, 0⟩,  -- ukpga/2025/36 schedule-5-paragraph-1
  ⟨98, 1, 2, 5, .span, 0⟩,  -- ukpga/2025/36 schedule-6-paragraph-1
  ⟨120, 1, 2, 3, .pair, 0⟩,  -- ukpga/2025/5 section-13-1
  ⟨120, 4, 5, 6, .pair, 0⟩,  -- ukpga/2025/5 section-13-4
  ⟨125, 2, 3, 6, .span, 27⟩,  -- ukpga/2025/8 section-27-2
  ⟨125, 7, 8, 11, .span, 28⟩,  -- ukpga/2025/8 section-27-7
  ⟨126, 1, 2, 5, .span, 0⟩,  -- ukpga/2025/8 section-29-1
  ⟨124, 2, 3, 8, .span, 21⟩,  -- ukpga/2025/8 schedule-9-paragraph-5-2
  ⟨122, 1, 2, 3, .pair, 0⟩,  -- ukpga/2025/8 schedule-9-paragraph-20-1
  ⟨123, 3, 4, 5, .pair, 0⟩,  -- ukpga/2025/8 schedule-9-paragraph-26-3
  ⟨121, 37, 38, 43, .span, 0⟩   -- ukpga/2025/8 schedule-13-paragraph-37
]

def s27host : Nat := 125

def probes : List Probe := [
  ⟨53, 2, 16, 16⟩,  -- ukpga/2025/24/enacted #54
  ⟨53, 3, 16, 16⟩,  -- ukpga/2025/24/enacted #55
  ⟨53, 4, 16, 16⟩,  -- ukpga/2025/24/enacted #56
  ⟨54, 2, 15, 15⟩,  -- ukpga/2025/24/enacted #84
  ⟨54, 3, 15, 15⟩,  -- ukpga/2025/24/enacted #85
  ⟨54, 4, 15, 15⟩,  -- ukpga/2025/24/enacted #86
  ⟨54, 5, 15, 15⟩,  -- ukpga/2025/24/enacted #87
  ⟨54, 6, 15, 15⟩,  -- ukpga/2025/24/enacted #88
  ⟨54, 7, 15, 15⟩,  -- ukpga/2025/24/enacted #89
  ⟨54, 7, 15, 15⟩,  -- ukpga/2025/24/enacted #90
  ⟨51, 2, 4, 4⟩,  -- ukpga/2025/24/enacted #239
  ⟨51, 3, 4, 4⟩,  -- ukpga/2025/24/enacted #240
  ⟨59, 3, 5, 5⟩,  -- ukpga/2025/26/enacted #51
  ⟨59, 4, 5, 5⟩,  -- ukpga/2025/26/enacted #52
  ⟨59, 4, 5, 5⟩,  -- ukpga/2025/26/enacted #53
  ⟨59, 4, 5, 5⟩,  -- ukpga/2025/26/enacted #54
  ⟨59, 4, 5, 5⟩,  -- ukpga/2025/26/enacted #55
  ⟨59, 4, 5, 5⟩,  -- ukpga/2025/26/enacted #56
  ⟨59, 4, 5, 5⟩,  -- ukpga/2025/26/enacted #57
  ⟨59, 4, 5, 5⟩,  -- ukpga/2025/26/enacted #58
  ⟨59, 4, 5, 5⟩,  -- ukpga/2025/26/enacted #59
  ⟨59, 5, 5, 5⟩,  -- ukpga/2025/26/enacted #60
  ⟨59, 6, 5, 5⟩,  -- ukpga/2025/26/enacted #61
  ⟨59, 8, 5, 5⟩,  -- ukpga/2025/26/enacted #64
  ⟨61, 3, 6, 6⟩,  -- ukpga/2025/26/enacted #70
  ⟨61, 4, 6, 6⟩,  -- ukpga/2025/26/enacted #71
  ⟨61, 4, 6, 6⟩,  -- ukpga/2025/26/enacted #72
  ⟨61, 4, 6, 6⟩,  -- ukpga/2025/26/enacted #73
  ⟨61, 4, 6, 6⟩,  -- ukpga/2025/26/enacted #74
  ⟨61, 4, 6, 6⟩,  -- ukpga/2025/26/enacted #75
  ⟨61, 5, 6, 6⟩,  -- ukpga/2025/26/enacted #76
  ⟨61, 5, 6, 6⟩,  -- ukpga/2025/26/enacted #77
  ⟨61, 5, 6, 6⟩,  -- ukpga/2025/26/enacted #78
  ⟨61, 5, 6, 6⟩,  -- ukpga/2025/26/enacted #79
  ⟨61, 6, 6, 6⟩,  -- ukpga/2025/26/enacted #80
  ⟨61, 6, 6, 6⟩,  -- ukpga/2025/26/enacted #81
  ⟨61, 6, 6, 6⟩,  -- ukpga/2025/26/enacted #82
  ⟨61, 7, 6, 6⟩,  -- ukpga/2025/26/enacted #83
  ⟨61, 7, 6, 6⟩,  -- ukpga/2025/26/enacted #84
  ⟨61, 8, 6, 6⟩,  -- ukpga/2025/26/enacted #85
  ⟨61, 9, 6, 6⟩,  -- ukpga/2025/26/enacted #86
  ⟨56, 2, 19, 19⟩,  -- ukpga/2025/26/enacted #647
  ⟨56, 3, 19, 19⟩,  -- ukpga/2025/26/enacted #648
  ⟨56, 4, 19, 19⟩,  -- ukpga/2025/26/enacted #649
  ⟨56, 4, 19, 19⟩,  -- ukpga/2025/26/enacted #650
  ⟨56, 6, 20, 20⟩,  -- ukpga/2025/26/enacted #655
  ⟨56, 7, 20, 20⟩,  -- ukpga/2025/26/enacted #656
  ⟨56, 8, 20, 20⟩,  -- ukpga/2025/26/enacted #657
  ⟨57, 2, 17, 17⟩,  -- ukpga/2025/26/enacted #725
  ⟨57, 2, 17, 17⟩,  -- ukpga/2025/26/enacted #726
  ⟨57, 5, 18, 18⟩,  -- ukpga/2025/26/enacted #746
  ⟨57, 5, 18, 18⟩,  -- ukpga/2025/26/enacted #747
  ⟨57, 6, 18, 18⟩,  -- ukpga/2025/26/enacted #765
  ⟨57, 6, 18, 18⟩,  -- ukpga/2025/26/enacted #766
  ⟨91, 2, 9, 9⟩,  -- ukpga/2025/34/enacted #63
  ⟨91, 3, 9, 9⟩,  -- ukpga/2025/34/enacted #64
  ⟨91, 3, 9, 9⟩,  -- ukpga/2025/34/enacted #65
  ⟨91, 4, 9, 9⟩,  -- ukpga/2025/34/enacted #66
  ⟨91, 5, 9, 9⟩,  -- ukpga/2025/34/enacted #67
  ⟨92, 2, 8, 8⟩,  -- ukpga/2025/34/enacted #90
  ⟨92, 3, 8, 8⟩,  -- ukpga/2025/34/enacted #91
  ⟨92, 4, 8, 8⟩,  -- ukpga/2025/34/enacted #92
  ⟨92, 5, 8, 8⟩,  -- ukpga/2025/34/enacted #93
  ⟨125, 3, 28, 27⟩,  -- ukpga/2025/8/enacted #53
  ⟨125, 3, 28, 27⟩,  -- ukpga/2025/8/enacted #54
  ⟨125, 3, 28, 27⟩,  -- ukpga/2025/8/enacted #55
  ⟨125, 4, 28, 27⟩,  -- ukpga/2025/8/enacted #56
  ⟨125, 4, 28, 27⟩,  -- ukpga/2025/8/enacted #57
  ⟨125, 4, 28, 27⟩,  -- ukpga/2025/8/enacted #58
  ⟨125, 5, 28, 27⟩,  -- ukpga/2025/8/enacted #59
  ⟨125, 6, 28, 27⟩,  -- ukpga/2025/8/enacted #60
  ⟨125, 8, 28, 28⟩,  -- ukpga/2025/8/enacted #63
  ⟨125, 8, 28, 28⟩,  -- ukpga/2025/8/enacted #64
  ⟨125, 8, 28, 28⟩,  -- ukpga/2025/8/enacted #65
  ⟨125, 9, 28, 28⟩,  -- ukpga/2025/8/enacted #66
  ⟨125, 9, 28, 28⟩,  -- ukpga/2025/8/enacted #67
  ⟨125, 9, 28, 28⟩,  -- ukpga/2025/8/enacted #68
  ⟨125, 10, 28, 28⟩,  -- ukpga/2025/8/enacted #69
  ⟨125, 11, 28, 28⟩,  -- ukpga/2025/8/enacted #70
  ⟨124, 3, 21, 21⟩,  -- ukpga/2025/8/enacted #835
  ⟨124, 3, 21, 21⟩,  -- ukpga/2025/8/enacted #836
  ⟨124, 4, 21, 21⟩,  -- ukpga/2025/8/enacted #837
  ⟨124, 4, 21, 21⟩,  -- ukpga/2025/8/enacted #838
  ⟨124, 5, 21, 21⟩,  -- ukpga/2025/8/enacted #839
  ⟨124, 5, 21, 21⟩,  -- ukpga/2025/8/enacted #840
  ⟨124, 7, 21, 21⟩,  -- ukpga/2025/8/enacted #841
  ⟨124, 8, 21, 21⟩   -- ukpga/2025/8/enacted #842
]
-- END DATA

def named : List Direction := observations.filter (fun d => d.receiver != 0)

set_option maxRecDepth 8192 in
set_option maxHeartbeats 4000000 in
theorem frame :
    observations.length = 172 ∧ (∀ d ∈ observations, valid d) ∧
    (observations.flatMap positions).length = 622 ∧
    named.length = 30 ∧ (named.flatMap positions).length = 127 ∧
    (observations.filter (fun d => d.how == .pair && d.lo + 1 < d.hi)).length = 1 := by
  decide

set_option maxRecDepth 8192 in
set_option maxHeartbeats 4000000 in
theorem disjoint : named.Pairwise apart := by decide

theorem one_section {a b : Direction} {n : Nat}
    (ha : a ∈ named) (hb : b ∈ named) (same : a.host = b.host)
    (ca : covers a n) (cb : covers b n) : a = b :=
  unique_of_apart disjoint ha hb same ca cb

def destinations (p : Probe) : List Nat :=
  (named.filter (fun d => d.host == p.host && decide (covers d p.position))).map (·.receiver)

set_option maxRecDepth 8192 in
set_option maxHeartbeats 8000000 in
theorem addresses :
    probes.length = 87 ∧ (∀ p ∈ probes, destinations p = [p.assigned]) ∧
    (probes.filter (fun p => p.assigned == p.linked)).length = 79 ∧
    (∀ p ∈ probes, p.assigned ≠ p.linked ↔ p.host = s27host ∧ 3 ≤ p.position ∧ p.position ≤ 6) := by
  decide

-- An observer keeping only the opener and the two printed numbers cannot
-- classify the third subsection in both sections 62 and 105.
theorem endpoints_insufficient (read : Nat → Nat → Nat → Nat → Bool) :
    ¬ ((read s62.start s62.lo s62.hi 3 = true ↔ covers s62 3) ∧
       (read s105.start s105.lo s105.hi 3 = true ↔ covers s105 3)) := by
  rintro ⟨left, right⟩
  have no : ¬ covers s62 3 := by decide
  have yes : covers s105 3 := by decide
  exact no (left.mp (right.mpr yes))

end Lexfold.Scope
