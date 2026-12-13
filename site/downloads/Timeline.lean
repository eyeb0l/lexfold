import Init

/-!
A judgment date is a calendar day. A court marker, an argument and delivery of
reasons are different events. There is no rule here about binding force or
about when a text became accessible to the participants in litigation.
-/

namespace Lexfold.Timeline

structure Decision where
  key : Nat
  first : Nat
  last : Nat
  handed : Nat
  deriving DecidableEq, Repr

structure Pair where
  citing : Decision
  cited : Decision
  mentions : Nat
  updateOnly : Bool
  deriving DecidableEq, Repr

/-- The records give days only. Slots permit any ordering within a day. -/
structure Clock where
  delivery : Decision → Nat
  close : Decision → Nat

def present (c : Clock) (p : Pair) : Bool :=
  decide (p.cited.handed < p.citing.last ∨
          (p.cited.handed = p.citing.last ∧ c.delivery p.cited ≤ c.close p.citing))

def strict (p : Pair) := decide (p.cited.handed < p.citing.last)
def inclusive (p : Pair) := decide (p.cited.handed ≤ p.citing.last)

def early : Clock := ⟨fun _ => 0, fun _ => 1⟩
def late : Clock := ⟨fun _ => 1, fun _ => 0⟩

theorem certain (p : Pair) :
    (∀ c, present c p = true) ↔ p.cited.handed < p.citing.last := by
  constructor
  · intro h
    simpa [present, late] using h late
  · intro h c
    simp [present, h]

theorem possible (p : Pair) :
    (∃ c, present c p = true) ↔ p.cited.handed ≤ p.citing.last := by
  constructor
  · rintro ⟨c, h⟩
    simp only [present, decide_eq_true_eq] at h
    omega
  · intro h
    exact ⟨early, by simp [present, early]; omega⟩

private theorem monotone (xs : List Pair) (f g : Pair → Bool)
    (h : ∀ p, f p = true → g p = true) : xs.countP f ≤ xs.countP g := by
  induction xs with
  | nil => simp
  | cons p xs ih =>
    have := h p
    cases a : f p <;> cases b : g p <;> simp_all <;> omega

/-- A single ordering for all cases attains each end of the interval. -/
theorem sharp (xs : List Pair) :
    (∀ c, xs.countP strict ≤ xs.countP (present c) ∧
      xs.countP (present c) ≤ xs.countP inclusive) ∧
    xs.countP (present late) = xs.countP strict ∧
    xs.countP (present early) = xs.countP inclusive := by
  refine ⟨fun c => ⟨monotone xs _ _ ?_, monotone xs _ _ ?_⟩, ?_, ?_⟩
  · exact fun p h => (certain p).mpr (of_decide_eq_true h) c
  · exact fun p h => decide_eq_true ((possible p).mp ⟨c, h⟩)
  · apply List.countP_congr
    intro p _
    simp [present, late, strict]
  · apply List.countP_congr
    intro p _
    simp [present, early, inclusive]
    omega

/-- Each step follows a printed reference from a citing to a cited judgment. -/
inductive Follows (xs : List Pair) : Decision → Decision → Prop where
  | one (p) (h : p ∈ xs) : Follows xs p.citing p.cited
  | more {a b c} (left : Follows xs a b) (right : Follows xs b c) : Follows xs a c

def ordered (p : Pair) := decide (p.cited.handed < p.citing.handed)

theorem decreases (xs : List Pair) (ok : xs.all ordered = true)
    (a b : Decision) (path : Follows xs a b) : b.handed < a.handed := by
  induction path with
  | one p h => exact of_decide_eq_true (List.all_eq_true.mp ok p h)
  | more _ _ l r => exact Nat.lt_trans r l

theorem closed (xs : List Pair) (ok : xs.all ordered = true)
    (a b : Decision) (path : Follows xs a b) (d : Nat) (inc : a.handed ≤ d) :
    b.handed ≤ d ∧ a ≠ b := by
  have h := decreases xs ok a b path
  exact ⟨Nat.le_trans (Nat.le_of_lt h) inc, fun e => (Nat.lt_irrefl _) (e ▸ h)⟩

/-- Require n whole calendar days between deliveries. Addition keeps a date
after hand-down out even for n = 0. Subtraction on naturals could hide it. -/
def enough (n : Nat) (p : Pair) := decide (p.cited.handed + n ≤ p.citing.handed)

def boundary (xs : List Pair) (n : Nat) : Bool :=
  xs.all (enough n) && !(xs.all (enough (n+1)))

theorem advance (xs : List Pair) (n : Nat) (atLimit : boundary xs n = true) (k : Nat) :
    xs.all (enough k) = true ↔ k ≤ n := by
  simp only [boundary, Bool.and_eq_true, Bool.not_eq_true', Bool.eq_false_iff] at atLimit
  obtain ⟨within, fails⟩ := atLimit
  constructor
  · intro h
    apply Classical.byContradiction
    intro above
    apply fails
    apply List.all_eq_true.mpr
    intro p hp
    have hk := List.all_eq_true.mp h p hp
    simp only [enough, decide_eq_true_eq] at hk ⊢
    omega
  · intro h
    apply List.all_eq_true.mpr
    intro p hp
    have hn := List.all_eq_true.mp within p hp
    simp only [enough, decide_eq_true_eq] at hn ⊢
    omega

def after (p : Pair) := decide (p.citing.last < p.cited.handed ∧ p.cited.handed < p.citing.handed)
def unheard (p : Pair) := decide (p.citing.last < p.cited.first)
def calls (xs : List Pair) := (xs.map Pair.mentions).sum
def sources (xs : List Pair) := (xs.map (fun p => p.citing.key)).eraseDups.length

end Lexfold.Timeline


namespace Lexfold.Timeline

-- YYYYNN identifies [YYYY] UKSC NN. Day zero is 1 January 2023.
-- First and last dates printed on the cover, then delivery of reasons.
private def j202402 : Decision := ⟨202402, 276, 277, 381⟩
private def j202406 : Decision := ⟨202406, 326, 326, 409⟩
private def j202408 : Decision := ⟨202408, 318, 319, 430⟩
private def j202413 : Decision := ⟨202413, 339, 340, 479⟩
private def j202414 : Decision := ⟨202414, 416, 417, 493⟩
private def j202416 : Decision := ⟨202416, 331, 332, 493⟩
private def j202417 : Decision := ⟨202417, 50, 51, 500⟩
private def j202418 : Decision := ⟨202418, 430, 431, 500⟩
private def j202419 : Decision := ⟨202419, 289, 290, 528⟩
private def j202422 : Decision := ⟨202422, 64, 65, 548⟩
private def j202424 : Decision := ⟨202424, 401, 401, 556⟩
private def j202426 : Decision := ⟨202426, 436, 437, 582⟩
private def j202427 : Decision := ⟨202427, 403, 403, 593⟩
private def j202428 : Decision := ⟨202428, 478, 479, 620⟩
private def j202429 : Decision := ⟨202429, 176, 177, 624⟩
private def j202431 : Decision := ⟨202431, 541, 541, 654⟩
private def j202432 : Decision := ⟨202432, 521, 522, 661⟩
private def j202434 : Decision := ⟨202434, 549, 549, 661⟩
private def j202436 : Decision := ⟨202436, 178, 179, 682⟩
private def j202437 : Decision := ⟨202437, 499, 499, 682⟩
private def j202438 : Decision := ⟨202438, 563, 564, 682⟩
private def j202441 : Decision := ⟨202441, 547, 548, 689⟩
private def j202501 : Decision := ⟨202501, 653, 653, 759⟩
private def j202503 : Decision := ⟨202503, 647, 687, 773⟩
private def j202505 : Decision := ⟨202505, 555, 555, 780⟩
private def j202506 : Decision := ⟨202506, 688, 688, 787⟩
private def j202507 : Decision := ⟨202507, 751, 751, 787⟩
private def j202508 : Decision := ⟨202508, 661, 662, 795⟩
private def j202509 : Decision := ⟨202509, 675, 675, 795⟩
private def j202510 : Decision := ⟨202510, 569, 570, 808⟩
private def j202512 : Decision := ⟨202512, 792, 793, 822⟩
private def j202514 : Decision := ⟨202514, 766, 767, 829⟩
private def j202515 : Decision := ⟨202515, 470, 471, 836⟩
private def j202516 : Decision := ⟨202516, 695, 696, 836⟩
private def j202517 : Decision := ⟨202517, 813, 813, 850⟩
private def j202518 : Decision := ⟨202518, 710, 711, 857⟩
private def j202519 : Decision := ⟨202519, 689, 690, 862⟩
private def j202520 : Decision := ⟨202520, 646, 646, 871⟩
private def j202521 : Decision := ⟨202521, 701, 704, 871⟩
private def j202522 : Decision := ⟨202522, 788, 788, 885⟩
private def j202525 : Decision := ⟨202525, 806, 807, 905⟩
private def j202528 : Decision := ⟨202528, 786, 787, 934⟩
private def j202529 : Decision := ⟨202529, 814, 816, 934⟩
private def j202530 : Decision := ⟨202530, 745, 746, 940⟩
private def j202532 : Decision := ⟨202532, 870, 870, 941⟩
private def j202533 : Decision := ⟨202533, 821, 823, 943⟩
private def j202542 : Decision := ⟨202542, 800, 801, 1054⟩
private def j202543 : Decision := ⟨202543, 863, 865, 1058⟩
private def j202544 : Decision := ⟨202544, 890, 890, 1074⟩
private def j202547 : Decision := ⟨202547, 892, 893, 1081⟩
private def j202549 : Decision := ⟨202549, 1038, 1038, 1082⟩
private def j202601 : Decision := ⟨202601, 1044, 1044, 1110⟩
private def j202604 : Decision := ⟨202604, 1074, 1074, 1137⟩
private def j202606 : Decision := ⟨202606, 778, 779, 1151⟩
private def j202607 : Decision := ⟨202607, 1052, 1052, 1151⟩
private def j202608 : Decision := ⟨202608, 1054, 1054, 1152⟩
private def j202609 : Decision := ⟨202609, 1065, 1067, 1158⟩
private def j202610 : Decision := ⟨202610, 1072, 1073, 1179⟩
private def j202613 : Decision := ⟨202613, 1130, 1130, 1207⟩
private def j202615 : Decision := ⟨202615, 1017, 1019, 1222⟩
private def j202616 : Decision := ⟨202616, 1023, 1025, 1248⟩
private def j202618 : Decision := ⟨202618, 1123, 1124, 1277⟩
private def j202619 : Decision := ⟨202619, 1137, 1138, 1277⟩
private def j202620 : Decision := ⟨202620, 1206, 1206, 1290⟩
private def j202621 : Decision := ⟨202621, 1263, 1263, 1290⟩
private def j202622 : Decision := ⟨202622, 1171, 1171, 1298⟩
private def j202623 : Decision := ⟨202623, 1248, 1248, 1298⟩
private def j202625 : Decision := ⟨202625, 1060, 1061, 1303⟩
private def j202626 : Decision := ⟨202626, 1122, 1122, 1303⟩
private def j202627 : Decision := ⟨202627, 1212, 1214, 1303⟩
private def j202628 : Decision := ⟨202628, 1271, 1271, 1303⟩
private def j202630 : Decision := ⟨202630, 1222, 1222, 1319⟩
private def j202631 : Decision := ⟨202631, 1283, 1283, 1334⟩
private def j202632 : Decision := ⟨202632, 1278, 1278, 1347⟩
private def j202634 : Decision := ⟨202634, 1268, 1269, 1360⟩
private def j202636 : Decision := ⟨202636, 1268, 1269, 1396⟩
private def j202637 : Decision := ⟨202637, 1257, 1257, 1424⟩

-- Citing judgment, cited judgment, occurrences and whether every
-- occurrence supplies a procedural update.
def observed : List Pair := [
  ⟨j202419, j202406, 1, false⟩,
  ⟨j202424, j202416, 1, false⟩,
  ⟨j202434, j202422, 1, false⟩,
  ⟨j202437, j202428, 2, false⟩,
  ⟨j202441, j202428, 2, false⟩,
  ⟨j202441, j202402, 1, false⟩,
  ⟨j202441, j202437, 1, true⟩,
  ⟨j202501, j202431, 1, false⟩,
  ⟨j202501, j202432, 1, false⟩,
  ⟨j202506, j202426, 1, false⟩,
  ⟨j202506, j202427, 1, false⟩,
  ⟨j202507, j202427, 1, false⟩,
  ⟨j202508, j202413, 1, false⟩,
  ⟨j202510, j202417, 1, false⟩,
  ⟨j202512, j202427, 1, false⟩,
  ⟨j202514, j202438, 1, false⟩,
  ⟨j202515, j202426, 1, false⟩,
  ⟨j202515, j202508, 1, false⟩,
  ⟨j202519, j202506, 1, false⟩,
  ⟨j202519, j202426, 1, false⟩,
  ⟨j202520, j202506, 1, false⟩,
  ⟨j202521, j202406, 1, false⟩,
  ⟨j202522, j202507, 1, false⟩,
  ⟨j202525, j202436, 1, false⟩,
  ⟨j202525, j202408, 1, false⟩,
  ⟨j202528, j202510, 1, false⟩,
  ⟨j202528, j202417, 1, false⟩,
  ⟨j202529, j202517, 2, false⟩,
  ⟨j202529, j202428, 1, false⟩,
  ⟨j202530, j202508, 1, false⟩,
  ⟨j202530, j202519, 1, false⟩,
  ⟨j202530, j202501, 1, false⟩,
  ⟨j202532, j202516, 1, false⟩,
  ⟨j202533, j202510, 1, false⟩,
  ⟨j202533, j202528, 1, false⟩,
  ⟨j202533, j202422, 1, false⟩,
  ⟨j202543, j202510, 1, false⟩,
  ⟨j202543, j202533, 1, false⟩,
  ⟨j202543, j202437, 1, false⟩,
  ⟨j202544, j202506, 1, false⟩,
  ⟨j202544, j202520, 1, false⟩,
  ⟨j202547, j202519, 1, false⟩,
  ⟨j202547, j202530, 1, false⟩,
  ⟨j202549, j202506, 1, false⟩,
  ⟨j202549, j202519, 1, false⟩,
  ⟨j202549, j202530, 1, false⟩,
  ⟨j202601, j202428, 1, false⟩,
  ⟨j202604, j202506, 1, false⟩,
  ⟨j202604, j202520, 1, false⟩,
  ⟨j202604, j202544, 1, false⟩,
  ⟨j202606, j202505, 1, false⟩,
  ⟨j202606, j202532, 1, false⟩,
  ⟨j202607, j202506, 1, false⟩,
  ⟨j202607, j202520, 1, false⟩,
  ⟨j202607, j202544, 1, false⟩,
  ⟨j202608, j202508, 1, false⟩,
  ⟨j202608, j202530, 1, false⟩,
  ⟨j202610, j202506, 1, false⟩,
  ⟨j202610, j202520, 1, false⟩,
  ⟨j202610, j202544, 1, false⟩,
  ⟨j202613, j202515, 1, false⟩,
  ⟨j202615, j202508, 1, false⟩,
  ⟨j202615, j202547, 1, false⟩,
  ⟨j202616, j202508, 1, false⟩,
  ⟨j202618, j202429, 1, false⟩,
  ⟨j202620, j202520, 1, false⟩,
  ⟨j202621, j202510, 1, false⟩,
  ⟨j202622, j202431, 1, false⟩,
  ⟨j202622, j202506, 1, false⟩,
  ⟨j202622, j202520, 1, false⟩,
  ⟨j202622, j202544, 1, false⟩,
  ⟨j202623, j202601, 1, false⟩,
  ⟨j202623, j202418, 1, false⟩,
  ⟨j202625, j202416, 2, false⟩,
  ⟨j202625, j202503, 2, false⟩,
  ⟨j202625, j202509, 1, false⟩,
  ⟨j202625, j202518, 1, false⟩,
  ⟨j202625, j202609, 1, false⟩,
  ⟨j202626, j202618, 1, false⟩,
  ⟨j202627, j202437, 1, false⟩,
  ⟨j202628, j202529, 1, false⟩,
  ⟨j202630, j202542, 1, true⟩,
  ⟨j202631, j202427, 1, false⟩,
  ⟨j202631, j202626, 1, false⟩,
  ⟨j202632, j202508, 1, false⟩,
  ⟨j202634, j202530, 1, false⟩,
  ⟨j202634, j202508, 1, false⟩,
  ⟨j202636, j202422, 1, false⟩,
  ⟨j202636, j202414, 1, false⟩,
  ⟨j202636, j202620, 1, false⟩,
  ⟨j202636, j202619, 1, false⟩,
  ⟨j202637, j202609, 1, false⟩]

end Lexfold.Timeline


namespace Lexfold.Timeline

def excludingUpdates := observed.filter (fun p => !p.updateOnly)

set_option maxRecDepth 10000
set_option maxHeartbeats 5000000

/-- These are checks on the entered days, not a certificate of legal effect. -/
theorem counts :
    observed.length = 92 ∧ calls observed = 97 ∧ sources observed = 51 ∧
    observed.countP strict = 62 ∧ observed.countP inclusive = 63 ∧
    observed.countP after = 29 ∧ calls (observed.filter after) = 32 ∧
    sources (observed.filter after) = 22 ∧ observed.countP unheard = 6 := by
  decide +kernel

theorem both_ends :
    (∀ c, 62 ≤ observed.countP (present c) ∧ observed.countP (present c) ≤ 63) ∧
    observed.countP (present late) = 62 ∧ observed.countP (present early) = 63 := by
  have h := sharp observed
  rw [counts.2.2.2.1, counts.2.2.2.2.1] at h
  exact h

theorem all_paths (a b : Decision) (path : Follows observed a b) :
    b.handed < a.handed :=
  decreases observed (by decide +kernel) a b path

theorem lead_time (k : Nat) :
    (observed.all (enough k) = true ↔ k ≤ 7) ∧
    (excludingUpdates.all (enough k) = true ↔ k ≤ 9) :=
  ⟨advance observed 7 (by decide +kernel) k, advance excludingUpdates 9 (by decide +kernel) k⟩

end Lexfold.Timeline
