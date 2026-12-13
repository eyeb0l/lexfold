/-
  Three possible involvement bands, with and without later corrections.
  Assumptions are visible in the definitions. There is no model here of
  a live service, of the correct account of a dispute or of legal status.
-/
namespace Lexfold.Corrections

inductive Band where
  | low | medium | high
deriving DecidableEq

structure Facts where
  benefit : Bool
  management : Bool
  mediumIntro : Bool

inductive Scope where
  | fixed | single | both

/-- A correction sets the specified answer to No, including if already No. -/
def permitted (s : Scope) (b m : Bool) : Bool :=
  match s with
  | .fixed => !b && !m
  | .single => !(b && m)
  | .both => true

def band (r : Facts) (clearBenefit clearManagement : Bool) : Band :=
  if (r.benefit && !clearBenefit) || (r.management && !clearManagement) then .high
  else if r.mediumIntro then .medium else .low

/-- The two rows in the article. True denotes the printed employment result.
    No other band, question or context is assigned a score. -/
def pair (workerPaid : Bool) : Band → Bool
  | .low => false
  | .medium => workerPaid
  | .high => true

def Separates {C Y : Type} (table : C → Band → Y) : Prop :=
  ∀ i j, (∀ c, table c i = table c j) → i = j

theorem pairSeparates : Separates pair := by
  intro i j agree
  have p := agree true
  have q := agree false
  cases i <;> cases j <;> simp_all [pair]

/-- Codes range from zero up to the specified number of distinguishable values. -/
def size : Scope → Nat
  | .fixed => 3
  | .single => 7
  | .both => 8

def code (s : Scope) (r : Facts) : Nat :=
  let n := 4 * r.benefit.toNat + 2 * r.management.toNat + r.mediumIntro.toNat
  min n (size s - 1)

def readCode (n : Nat) : Facts :=
  ⟨decide (4 ≤ n), decide (n % 4 ≥ 2), decide (n % 2 = 1)⟩

theorem inRange (s : Scope) (r : Facts) : code s r < size s := by
  have positive : 0 < size s := by cases s <;> decide
  exact Nat.lt_of_le_of_lt (Nat.min_le_right _ _) (by omega : size s - 1 < size s)

theorem allCodes (s : Scope) :
    ∀ i : Fin (size s), code s (readCode i.val) = i.val := by
  cases s <;> decide

theorem preserves (s : Scope) (r : Facts) :
    ∀ b m, permitted s b m → band (readCode (code s r)) b m = band r b m := by
  rcases r with ⟨a, d, t⟩
  cases s <;> cases a <;> cases d <;> cases t <;> decide

theorem unique (s : Scope) (r t : Facts) :
    (∀ b m, permitted s b m → band r b m = band t b m) → code s r = code s t := by
  rcases r with ⟨a, d, i⟩
  rcases t with ⟨x, y, z⟩
  cases s <;> cases a <;> cases d <;> cases i <;> cases x <;> cases y <;> cases z <;> decide

variable {C Y S : Type}

/-- A single summary is written before the correction and context are chosen. -/
def Replays (s : Scope) (table : C → Band → Y) (store : Facts → S) : Prop :=
  ∃ use : S → Bool → Bool → C → Y,
    ∀ r b m, permitted s b m → ∀ c, use (store r) b m c = table c (band r b m)

theorem sufficient (s : Scope) (table : C → Band → Y) :
    ∃ store : Facts → Fin (size s), Replays s table store := by
  refine ⟨fun r => ⟨code s r, inRange s r⟩,
    fun i b m c => table c (band (readCode i.val) b m), ?_⟩
  intro r b m ok c
  exact congrArg (table c) (preserves s r b m ok)

theorem necessary (s : Scope) (table : C → Band → Y) (dist : Separates table)
    (store : Facts → S) (works : Replays s table store) :
    ∃ inject : Fin (size s) → S, ∀ i j, inject i = inject j → i = j := by
  obtain ⟨use, replay⟩ := works
  refine ⟨fun i => store (readCode i.val), ?_⟩
  intro i j equal
  apply Fin.ext
  have same : code s (readCode i.val) = code s (readCode j.val) := by
    apply unique
    intro b m ok
    apply dist
    intro c
    rw [← replay _ b m ok c, ← replay _ b m ok c]
    exact congrArg (fun q => use q b m c) equal
  rwa [allCodes s i, allCodes s j] at same

theorem twoRows (s : Scope) (store : Facts → S) (works : Replays s pair store) :
    ∃ inject : Fin (size s) → S, ∀ i j, inject i = inject j → i = j := by
  exact necessary s pair pairSeparates store works

end Lexfold.Corrections
