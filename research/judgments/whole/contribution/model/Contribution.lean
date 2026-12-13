import Init

/-!
Dates supplied by three readings in the contribution study. Each event uses
its own day, independently of the order in which records arrive. Assume one
compensatory payment for the same damage and no judgment or award. Every
agreement fixes the relevant amount in discharge. The admission is fixed.
There is no model of the time limit, liability, evidence or procedure here.
-/

namespace Lexfold.Contribution

inductive Event where
  | agreement (day : Nat)
  | payment (day : Nat)
  | offer (day : Nat)
  | note (day : Nat)

def agreements (xs : List Event) : List Nat :=
  xs.filterMap fun
    | .agreement d => some d
    | _ => none

def payments (xs : List Event) : List Nat :=
  xs.filterMap fun
    | .payment d => some d
    | _ => none

/-- The later words, read for an agreement on the amount alone. -/
def later (xs : List Event) := (agreements xs).min?

/-- The earlier limb, on the assumption about discharge stated above. -/
def earlier (admission : Bool) (xs : List Event) :=
  if admission then later xs else none

def paymentOnly (xs : List Event) := (payments xs).min?

/-- Paragraph 232 as applied in the comparison. -/
def judicial (xs : List Event) := (agreements xs ++ payments xs).min?

def readings (admission : Bool) (xs : List Event) :=
  (earlier admission xs, later xs, paymentOnly xs, judicial xs)

private theorem agreement_mem (xs : List Event) (d : Nat) :
    d ∈ agreements xs ↔ .agreement d ∈ xs := by
  unfold agreements
  induction xs with
  | nil => simp
  | cons e xs ih => cases e <;> simp only [List.filterMap_cons, List.mem_cons, ih] <;> simp

private theorem payment_mem (xs : List Event) (d : Nat) :
    d ∈ payments xs ↔ .payment d ∈ xs := by
  unfold payments
  induction xs with
  | nil => simp
  | cons e xs ih => cases e <;> simp only [List.filterMap_cons, List.mem_cons, ih] <;> simp

/-- A witness must occur in the record and be no later than every rival. -/
theorem agreement_date (xs : List Event) (d : Nat) :
    later xs = some d ↔
      .agreement d ∈ xs ∧ ∀ t, .agreement t ∈ xs → d ≤ t := by
  simp only [later, List.min?_eq_some_iff, agreement_mem]

theorem original_date (admission : Bool) (xs : List Event) (d : Nat) :
    earlier admission xs = some d ↔
      admission = true ∧ .agreement d ∈ xs ∧ ∀ t, .agreement t ∈ xs → d ≤ t := by
  cases admission <;> simp [earlier, agreement_date]

theorem payment_date (xs : List Event) (d : Nat) :
    paymentOnly xs = some d ↔
      .payment d ∈ xs ∧ ∀ t, .payment t ∈ xs → d ≤ t := by
  simp only [paymentOnly, List.min?_eq_some_iff, payment_mem]

theorem judicial_date (xs : List Event) (d : Nat) :
    judicial xs = some d ↔
      (.agreement d ∈ xs ∨ .payment d ∈ xs) ∧
      ∀ t, (.agreement t ∈ xs ∨ .payment t ∈ xs) → d ≤ t := by
  simp only [judicial, List.min?_eq_some_iff, List.mem_append, agreement_mem, payment_mem]

theorem no_date (xs : List Event) :
    judicial xs = none ↔ ∀ t, .agreement t ∉ xs ∧ .payment t ∉ xs := by
  simp only [judicial, List.min?_eq_none_iff, List.eq_nil_iff_forall_not_mem,
    List.mem_append, agreement_mem, payment_mem, not_or]

private theorem no_agreement (xs : List Event) :
    later xs = none ↔ ∀ t, .agreement t ∉ xs := by
  simp only [later, List.min?_eq_none_iff, List.eq_nil_iff_forall_not_mem, agreement_mem]

theorem admission_change (admission : Bool) (xs : List Event) :
    earlier admission xs ≠ later xs ↔ admission = false ∧ ∃ t, .agreement t ∈ xs := by
  cases admission <;> simp [earlier, eq_comm (a := none), no_agreement]

/-- With the same observations for x in both searches, exactly when can y be ignored? -/
private theorem covers (x y : List Nat) :
    x.min? = (x ++ y).min? ↔ ∀ p ∈ y, ∃ a ∈ x, a ≤ p := by
  constructor
  · intro same p inY
    have mem := List.mem_append_right x inY
    obtain ⟨a, h⟩ := Option.isSome_iff_exists.mp (List.isSome_min?_of_mem mem)
    exact ⟨a, List.min?_mem (same.trans h), (List.min?_eq_some_iff.mp h).2 p mem⟩
  · intro covered
    symm
    cases h : x.min? with
    | none =>
      rw [List.min?_eq_none_iff] at h
      subst x
      simp [List.eq_nil_iff_forall_not_mem] at covered ⊢
      exact covered
    | some a =>
      obtain ⟨member, bound⟩ := List.min?_eq_some_iff.mp h
      refine List.min?_eq_some_iff.mpr ⟨List.mem_append_left _ member, ?_⟩
      intro p mem
      rcases List.mem_append.mp mem with inX | inY
      · exact bound p inX
      · obtain ⟨b, hb, le⟩ := covered p inY
        exact Nat.le_trans (bound b hb) le

theorem agreement_shortcut (xs : List Event) :
    later xs = judicial xs ↔ ∀ p, .payment p ∈ xs → ∃ a, .agreement a ∈ xs ∧ a ≤ p := by
  simp only [later, judicial, covers, payment_mem, agreement_mem]

private theorem same_minimum (x y : List Nat) (h : ∀ t, t ∈ x ↔ t ∈ y) :
    x.min? = y.min? := by
  apply Option.ext
  intro d
  simp only [List.min?_eq_some_iff, h]

theorem payment_shortcut (xs : List Event) :
    paymentOnly xs = judicial xs ↔ ∀ a, .agreement a ∈ xs → ∃ p, .payment p ∈ xs ∧ p ≤ a := by
  have swap : judicial xs = (payments xs ++ agreements xs).min? := by
    apply same_minimum
    simp only [List.mem_append, or_comm, implies_true]
  rw [swap]
  simp only [paymentOnly, covers, payment_mem, agreement_mem]

theorem original_shortcut (admission : Bool) (xs : List Event) :
    earlier admission xs = judicial xs ↔
      (admission = true ∧ ∀ p, .payment p ∈ xs → ∃ a, .agreement a ∈ xs ∧ a ≤ p) ∨
      (admission = false ∧ ∀ t, .agreement t ∉ xs ∧ .payment t ∉ xs) := by
  cases admission <;> simp [earlier, eq_comm (a := none), no_date, agreement_shortcut]

/-- In the absence of an agreement the change of reading can supply a new date. -/
theorem missing_agreement (xs : List Event) (d : Nat) :
    later xs = none ∧ judicial xs = some d ↔
      (∀ t, .agreement t ∉ xs) ∧ paymentOnly xs = some d := by
  rw [no_agreement]
  apply and_congr_right
  intro absent
  simp only [judicial_date, payment_date, absent, false_or]

/-- If both independent searches return days, determine the effect of switching. -/
theorem both_dates (xs : List Event) (a p : Nat)
    (ha : later xs = some a) (hp : paymentOnly xs = some p) :
    judicial xs = some (min a p) ∧
    (judicial xs ≠ some a ↔ p < a) ∧ (judicial xs ≠ some p ↔ a < p) := by
  obtain ⟨aMem, aBound⟩ := (agreement_date xs a).mp ha
  obtain ⟨pMem, pBound⟩ := (payment_date xs p).mp hp
  have date : judicial xs = some (min a p) := by
    apply (judicial_date xs _).mpr
    constructor
    · rcases Nat.le_total a p with h | h
      · rw [Nat.min_eq_left h]
        exact .inl aMem
      · rw [Nat.min_eq_right h]
        exact .inr pMem
    · rintro t (h | h)
      · exact Nat.le_trans (Nat.min_le_left _ _) (aBound t h)
      · exact Nat.le_trans (Nat.min_le_right _ _) (pBound t h)
  rw [date]
  simp
  constructor <;> omega

/-- Repeated records may refer to the same payment. No other payment day is allowed here. -/
theorem one_payment (xs : List Event) (p : Nat) (paid : .payment p ∈ xs)
    (only : ∀ t, .payment t ∈ xs → t = p) :
    judicial xs = some ((later xs).elim p (fun a => min a p)) := by
  have hp : paymentOnly xs = some p := by
    apply (payment_date xs p).mpr
    exact ⟨paid, fun t ht => Nat.le_of_eq (only t ht).symm⟩
  cases h : later xs with
  | none => exact ((missing_agreement xs p).mpr ⟨(no_agreement xs).mp h, hp⟩).2
  | some a => exact (both_dates xs a p h hp).1

/-- No function of admission and all the agreement dates can always recover the result. -/
theorem hidden_payment (predict : Bool → List Nat → Option Nat) (admission : Bool)
    (p q : Nat) (different : p ≠ q) :
    predict admission (agreements [.payment p]) ≠ judicial [.payment p] ∨
    predict admission (agreements [.payment q]) ≠ judicial [.payment q] := by
  change predict admission [] ≠ some p ∨ predict admission [] ≠ some q
  cases h : predict admission [] with
  | none => exact .inl (by simp)
  | some d =>
    by_cases e : d = p
    · exact .inr (by simp [e, different])
    · exact .inl (by simp [e])

theorem same_evidence (admission : Bool) (xs ys : List Event)
    (ha : ∀ t, .agreement t ∈ xs ↔ .agreement t ∈ ys)
    (hp : ∀ t, .payment t ∈ xs ↔ .payment t ∈ ys) :
    readings admission xs = readings admission ys := by
  have a : later xs = later ys := by
    apply same_minimum
    simp only [agreement_mem, ha, implies_true]
  have p : paymentOnly xs = paymentOnly ys := by
    apply same_minimum
    simp only [payment_mem, hp, implies_true]
  have j : judicial xs = judicial ys := by
    apply same_minimum
    simp only [List.mem_append, agreement_mem, payment_mem, ha, hp, implies_true]
  unfold readings earlier
  rw [a, p, j]

theorem reorder (admission : Bool) (xs ys : List Event) (h : xs.Perm ys) :
    readings admission xs = readings admission ys := by
  exact same_evidence admission xs ys (fun _ => h.mem_iff) (fun _ => h.mem_iff)

theorem repeat_record (admission : Bool) (xs : List Event) (e : Event) (h : e ∈ xs) :
    readings admission (e :: xs) = readings admission xs := by
  have mem (x : Event) : x ∈ e :: xs ↔ x ∈ xs := by
    rw [List.mem_cons]
    exact ⟨fun he => he.elim (fun eq => eq.symm ▸ h) id, Or.inr⟩
  exact same_evidence admission _ _ (fun _ => mem _) (fun _ => mem _)

theorem offer_or_note (admission : Bool) (xs : List Event) (t : Nat) :
    readings admission (.offer t :: xs) = readings admission xs ∧
    readings admission (.note t :: xs) = readings admission xs := by
  constructor <;> apply same_evidence <;> simp

end Lexfold.Contribution
