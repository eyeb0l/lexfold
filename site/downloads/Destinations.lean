import Init

/-!
A row is named by its position in a text. It supplies a pair of destinations.
The first names a host. The second names an instruction. A separate reading
supplies the expected instruction for each host. The model compares identifiers,
leaving HTTP behaviour, legal effect and the choice of reading outside the proof.
-/

namespace Lexfold.Destinations

variable {H I C A : Type}

def expected (rule : H → I) (x : H) := (x, rule x)

/-- Every expected pair occurs once and no other pair occurs. -/
def Inventory (rule : H → I) (t : H → H × I) : Prop :=
  Function.Injective t ∧ ∀ h i, (∃ x, t x = (h, i)) ↔ i = rule h

private theorem paired {rule : H → I} {t : H → H × I}
    (good : Inventory rule t) (x : H) : (t x).2 = rule (t x).1 :=
  (good.2 _ _).mp ⟨x, rfl⟩

/-- The full inventory leaves exactly a common permutation of the two columns. -/
theorem inventory_iff (rule : H → I) (t : H → H × I) :
    Inventory rule t ↔ ∃ p : H → H, Function.Injective p ∧ Function.Surjective p ∧
      ∀ x, t x = (p x, rule (p x)) := by
  constructor
  · intro good
    refine ⟨fun x => (t x).1, ?_, ?_, fun x => Prod.ext rfl (paired good x)⟩
    · intro x y same
      apply good.1
      exact Prod.ext same ((paired good x).trans ((congrArg rule same).trans (paired good y).symm))
    · intro h
      obtain ⟨x, hx⟩ := (good.2 h (rule h)).mpr rfl
      exact ⟨x, congrArg Prod.fst hx⟩
  · rintro ⟨p, inj, onto, atRow⟩
    constructor
    · intro x y eq
      rw [atRow, atRow] at eq
      exact inj (congrArg Prod.fst eq)
    · intro h i
      constructor
      · rintro ⟨x, hx⟩
        rw [atRow] at hx
        obtain ⟨rfl, rfl⟩ := Prod.mk.inj hx
        rfl
      · rintro rfl
        obtain ⟨x, rfl⟩ := onto h
        exact ⟨x, atRow x⟩

/-- Comparing one endpoint with its own row can certify both. An instruction
may be shared, so the second comparison needs the extra hypothesis. -/
theorem endpoint_checks (rule : H → I) (t : H → H × I) (good : Inventory rule t) (x : H) :
    (t x = expected rule x ↔ (t x).1 = x) ∧
    (Function.Injective rule → (t x = expected rule x ↔ (t x).2 = rule x)) := by
  have host : t x = expected rule x ↔ (t x).1 = x :=
    ⟨fun h => congrArg Prod.fst h, fun h => Prod.ext h ((paired good x).trans (congrArg rule h))⟩
  exact ⟨host, fun inj => ⟨fun h => congrArg Prod.snd h,
    fun h => host.mpr (inj ((paired good x).symm.trans h))⟩⟩

/-- An independent property of the host can be checked at every row. Additional
checks compare the first destination directly with a named position. -/
def Passes (rule : H → I) (mark : H → C) (checked : H → Prop) (t : H → H × I) : Prop :=
  Inventory rule t ∧ (∀ x, mark (t x).1 = mark x) ∧ (∀ x, checked x → (t x).1 = x)

abbrev Report (H I C : Type) (checked : H → Prop) :=
  Prop × (H → I → Prop) × (H → Prop) × (H → C) × ({x // checked x} → H × I)

/-- Keep the pair inventory, the agreement test at every row, every observed
property and the full pairs at the positions checked individually. -/
def report (rule : H → I) (mark : H → C) (checked : H → Prop) (t : H → H × I) :=
  (Function.Injective t, fun h i => ∃ x, t x = (h, i),
    fun x => (t x).2 = rule (t x).1, fun x => mark (t x).1,
    fun x : {x // checked x} => t x.val)

theorem report_iff (rule : H → I) (mark : H → C) (checked : H → Prop) (t : H → H × I) :
    report rule mark checked t = report rule mark checked (expected rule) ↔
      Passes rule mark checked t := by
  have inj : Function.Injective (expected rule) := fun _ _ eq => congrArg Prod.fst eq
  have graph (h : H) (i : I) : (∃ x, expected rule x = (h, i)) ↔ i = rule h := by
    simp [expected, eq_comm]
  simp only [report, Prod.mk.injEq, funext_iff, eq_iff_iff, graph, inj, iff_true,
    Subtype.forall]
  change (Function.Injective t ∧ (∀ h i, (∃ x, t x = (h, i)) ↔ i = rule h) ∧
    (∀ x, (t x).2 = rule (t x).1 ↔ rule x = rule x) ∧
    (∀ x, mark (t x).1 = mark x) ∧ (∀ x, checked x → t x = expected rule x)) ↔ _
  constructor
  · rintro ⟨unique, pairs, _, tags, fixed⟩
    exact ⟨⟨unique, pairs⟩, tags, fun x hx => congrArg Prod.fst (fixed x hx)⟩
  · rintro ⟨good, tags, fixed⟩
    exact ⟨good.1, good.2, fun x => ⟨fun _ => rfl, fun _ => paired good x⟩, tags,
      fun x hx => (endpoint_checks rule t good x).1.mpr (fixed x hx)⟩

private def swap [DecidableEq H] (x y z : H) := if z = x then y else if z = y then x else z

private theorem exchange [DecidableEq H] (rule : H → I) (mark : H → C) (checked : H → Prop)
    (x y : H) (hx : ¬checked x) (hy : ¬checked y) (hm : mark x = mark y) :
    Passes rule mark checked (fun z => expected rule (swap x y z)) := by
  have twice (z : H) : swap x y (swap x y z) = z := by
    by_cases a : z = x
    · subst z
      by_cases b : y = x <;> simp [swap, b]
    by_cases b : z = y
    · subst z
      simp [swap, a]
    simp [swap, a, b]
  constructor
  · apply (inventory_iff _ _).mpr
    refine ⟨swap x y, ?_, fun z => ⟨swap x y z, twice z⟩, fun _ => rfl⟩
    intro a b eq
    exact (twice a).symm.trans ((congrArg (swap x y) eq).trans (twice b))
  constructor
  · intro z
    change mark (swap x y z) = mark z
    unfold swap
    split
    · next eq => exact hm.symm.trans (congrArg mark eq.symm)
    split
    · next eq => exact hm.trans (congrArg mark eq.symm)
    · rfl
  · intro z hz
    have a : z ≠ x := fun e => hx (e ▸ hz)
    have b : z ≠ y := fun e => hy (e ▸ hz)
    simp [expected, swap, a, b]

/-- All possible answers at a single position, including a constructive witness
for every rival that survives the checks. -/
theorem possible_pair (rule : H → I) (mark : H → C) (checked : H → Prop) (x y : H) :
    (∃ t, Passes rule mark checked t ∧ t x = (y, rule y)) ↔
      x = y ∨ (¬checked x ∧ ¬checked y ∧ mark x = mark y) := by
  constructor
  · rintro ⟨t, ⟨good, tags, fixed⟩, eq⟩
    by_cases same : x = y
    · exact .inl same
    have dest : (t x).1 = y := congrArg Prod.fst eq
    exact .inr ⟨fun h => same ((fixed x h).symm.trans dest),
      fun h => same (good.1 (eq.trans ((endpoint_checks rule t good y).1.mpr (fixed y h)).symm)),
      (tags x).symm.trans (congrArg mark dest)⟩
  · rintro (rfl | ⟨hx, hy, hm⟩)
    · exact ⟨expected rule, (report_iff _ _ _ _).mp rfl, rfl⟩
    · classical
      exact ⟨_, exchange rule mark checked x y hx hy hm, by simp [expected, swap]⟩

/-- A question about the supplied pair can have a unique answer even when
the pair itself remains uncertain. -/
theorem answer_iff (rule : H → I) (mark : H → C) (checked : H → Prop)
    (read : H × I → A) (x : H) :
    (∀ t, Passes rule mark checked t → read (t x) = read (expected rule x)) ↔
      ∀ y, ¬checked x → ¬checked y → mark x = mark y →
        read (expected rule y) = read (expected rule x) := by
  constructor
  · intro all y hx hy same
    obtain ⟨t, valid, eq⟩ := (possible_pair rule mark checked x y).mpr (.inr ⟨hx, hy, same⟩)
    exact (congrArg read eq).symm.trans (all t valid)
  · intro constant t valid
    have actual : t x = expected rule (t x).1 := Prod.ext rfl (paired valid.1 x)
    rcases (possible_pair rule mark checked x (t x).1).mp ⟨t, valid, actual⟩ with eq | ⟨hx, hy, hm⟩
    · exact congrArg read ((endpoint_checks rule t valid.1 x).1.mpr eq.symm)
    · exact (congrArg read actual).trans (constant _ hx hy hm)

/-- Sharp threshold. At most one unchecked position may remain per property value. -/
theorem identified_iff (rule : H → I) (mark : H → C) (checked : H → Prop) :
    (∀ t, Passes rule mark checked t → t = expected rule) ↔
      ∀ x y, ¬checked x → ¬checked y → mark x = mark y → x = y := by
  constructor
  · intro all x y hx hy same
    obtain ⟨t, valid, eq⟩ := (possible_pair rule mark checked x y).mpr (.inr ⟨hx, hy, same⟩)
    rw [all t valid] at eq
    exact congrArg Prod.fst eq
  · intro unique t valid
    funext x
    apply (answer_iff rule mark checked id x).mpr _ t valid
    intro y hx hy hm
    rw [unique x y hx hy hm]

/-- Every predictor confined to the report fails on one of two passing tables
if its question separates two unchecked positions with a common property. -/
theorem no_decoder (rule : H → I) (mark : H → C) (checked : H → Prop)
    (read : H × I → A) (x y : H) (hx : ¬checked x) (hy : ¬checked y)
    (same : mark x = mark y) (diff : read (expected rule x) ≠ read (expected rule y))
    (predict : Report H I C checked → A) :
    ∃ t, Passes rule mark checked t ∧ predict (report rule mark checked t) ≠ read (t x) := by
  obtain ⟨t, valid, eq⟩ := (possible_pair rule mark checked x y).mpr (.inr ⟨hx, hy, same⟩)
  by_cases h : predict (report rule mark checked (expected rule)) = read (expected rule x)
  · refine ⟨t, valid, ?_⟩
    rw [(report_iff _ _ _ _).mpr valid, h, eq]
    exact diff
  · exact ⟨expected rule, (report_iff _ _ _ _).mp rfl, h⟩


/- Four positions in section 114(2). The two letters following a note number
are its written citations. The final pair comes from the two href paths. -/
abbrev Letter := Fin 4
def a : Letter := 0
def b : Letter := 1
def c : Letter := 2
def d : Letter := 3

structure Note where
  number : Nat
  written : Letter × Letter
  paths : Letter × Letter
  deriving DecidableEq

def page : Letter → Note
  | 0 => ⟨2, (a, a), (a, a)⟩
  | 1 => ⟨3, (b, b), (c, c)⟩
  | 2 => ⟨6, (c, c), (b, b)⟩
  | 3 => ⟨8, (d, d), (d, d)⟩

/-- The two phrases in the operation. The replay checks the transcription against
the original words independently at all four positions. -/
inductive Phrase where
  | «the cash equivalent of»
  | «an amount in respect of»
  deriving DecidableEq

/-- Schedule 2 paragraph 19, indexed by instruction. Read the host and new words. -/
def paragraph : Letter → Letter × Phrase
  | 0 => (a, .«an amount in respect of»)
  | 1 => (b, .«an amount in respect of»)
  | 2 => (c, .«an amount in respect of»)
  | 3 => (d, .«an amount in respect of»)

def labels (x : Letter) := (page x).written
def supplied (x : Letter) := (page x).paths
def wording (x : Letter) := (paragraph x).2

theorem recorded_rows :
    page a = ⟨2, (a, a), (a, a)⟩ ∧ page b = ⟨3, (b, b), (c, c)⟩ ∧
    page c = ⟨6, (c, c), (b, b)⟩ ∧ page d = ⟨8, (d, d), (d, d)⟩ := by decide

/-- These instructions name the identically lettered host. This justifies
using the identity as the expected rule in this particular comparison. -/
theorem written_route :
    (∀ x, paragraph x = (x, .«an amount in respect of»)) ∧
    (∀ x, labels x = (x, x) ∧ (paragraph (labels x).2).1 = x) := by
  decide

theorem exchanged :
    ∀ x, (paragraph (supplied x).2).1 = (supplied x).1 ∧
      ((supplied x).1 ≠ x ↔ x = b ∨ x = c) ∧
      ((supplied x).2 ≠ (labels x).2 ↔ x = b ∨ x = c) := by decide

private theorem names : labels = expected id := funext fun x => (written_route.2 x).1

/-- Exactly which direct checks would miss this particular exchange? -/
theorem missed_iff (checked : Letter → Prop) :
    report id wording checked supplied = report id wording checked labels ↔
      ¬checked b ∧ ¬checked c := by
  rw [names, report_iff]
  constructor
  · rintro ⟨_, _, fixed⟩
    exact ⟨fun hb => (exchanged b).2.1.mpr (.inl rfl) (fixed b hb),
      fun hc => (exchanged c).2.1.mpr (.inr rfl) (fixed c hc)⟩
  · rintro ⟨hb, hc⟩
    refine ⟨?_, ?_, ?_⟩
    · unfold Inventory Function.Injective
      decide
    · decide
    · intro x hx
      apply Decidable.byContradiction
      intro bad
      rcases (exchanged x).2.1.mp bad with rfl | rfl
      · exact hb hx
      · exact hc hx

def outside (x : Letter) := x = a ∨ x = d

/-- Check the outside rows. A question at (b) is settled precisely when it
gives the same answer on the two middle pairs. -/
theorem middle_question (read : Letter × Letter → A) :
    (∀ t, report id wording outside t = report id wording outside labels →
      read (t b) = read (labels b)) ↔ read (c, c) = read (b, b) := by
  rw [names]
  simp only [report_iff, answer_iff]
  constructor
  · intro h
    exact h c (by unfold outside; decide) (by unfold outside; decide) rfl
  · intro h y _ hy _
    have middle : ∀ z, ¬(z = a ∨ z = d) → z = b ∨ z = c := by decide
    rcases middle y hy with rfl | rfl
    · rfl
    · exact h

end Lexfold.Destinations
