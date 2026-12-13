import Check

namespace Lexfold.Certificate

/-- A balanced ordered forest runs from the next unused tick a up to, but
    excluding, b. A retained character costs one tick. An element costs one
    tick on entry and one on exit, with its children in between. -/
inductive Forest : Nat → Nat → Type where
  | done {a : Nat} : Forest a a
  | text {a b : Nat} (rest : Forest (a+1) b) : Forest a b
  | node {a m b : Nat} (children : Forest (a+1) m) (rest : Forest (m+1) b) :
      Forest a b

structure Span where
  enter : Nat
  leave : Nat

namespace Forest

variable {a b : Nat} {x y : Span}

def Has : {i j : Nat} → Forest i j → Span → Prop
  | _, _, .done, _ => False
  | _, _, .text rest, x => Has rest x
  | i, _, @node _ m _ children rest, x =>
      x = ⟨i,m⟩ ∨ Has children x ∨ Has rest x

/-- A structural definition. No endpoint comparison is used. -/
def Above : {i j : Nat} → Forest i j → Span → Span → Prop
  | _, _, .done, _, _ => False
  | _, _, .text rest, x, y => Above rest x y
  | i, _, @node _ m _ children rest, x, y =>
      (x = ⟨i,m⟩ ∧ Has children y) ∨ Above children x y ∨ Above rest x y

def First : {i j : Nat} → Forest i j → Span → Prop
  | _, _, .done, _ => False
  | _, _, .text _, _ => False
  | i, _, @node _ m _ _ _, x => x = ⟨i,m⟩

/-- Two elements occur consecutively at the same level. A retained
    character, an intervening element or a change of level breaks the run. -/
def Follows : {i j : Nat} → Forest i j → Span → Span → Prop
  | _, _, .done, _, _ => False
  | _, _, .text rest, x, y => Follows rest x y
  | i, _, @node _ m _ children rest, x, y =>
      (x = ⟨i,m⟩ ∧ First rest y) ∨ Follows children x y ∨ Follows rest x y

theorem ordered (t : Forest a b) : a ≤ b := by
  induction t with
  | done => exact Nat.le_refl _
  | text _ ih => exact Nat.le_of_succ_le ih
  | node _ _ ih ir => exact Nat.le_trans (Nat.le_of_succ_le ih) (Nat.le_of_succ_le ir)

theorem bounds (t : Forest a b) (hx : t.Has x) :
    a ≤ x.enter ∧ x.enter < x.leave ∧ x.leave < b := by
  induction t with
  | done => exact False.elim hx
  | text _ ih =>
    obtain ⟨l,w,r⟩ := ih hx
    exact ⟨Nat.le_of_succ_le l, w, r⟩
  | @node a m b kids rest ih ir =>
    rcases hx with rfl | h | h
    · exact ⟨Nat.le_refl _, kids.ordered, rest.ordered⟩
    · obtain ⟨l,w,r⟩ := ih h
      exact ⟨Nat.le_of_succ_le l, w, Nat.lt_trans r rest.ordered⟩
    · obtain ⟨l,w,r⟩ := ir h
      exact ⟨Nat.le_of_lt (Nat.lt_trans kids.ordered l), w, r⟩

theorem above_sound (t : Forest a b) (h : t.Above x y) :
    x.enter < y.enter ∧ y.leave < x.leave := by
  induction t with
  | done => exact False.elim h
  | text _ ih => exact ih h
  | node kids _ ih ir =>
    rcases h with ⟨rfl, hy⟩ | h | h
    · obtain ⟨lo,_,hi⟩ := kids.bounds hy
      exact ⟨lo,hi⟩
    · exact ih h
    · exact ir h

theorem above_complete (t : Forest a b) (hx : t.Has x) (hy : t.Has y)
    (lo : x.enter < y.enter) (hi : y.leave < x.leave) : t.Above x y := by
  induction t with
  | done => exact False.elim hx
  | text _ ih => exact ih hx hy
  | @node a m b kids rest ih ir =>
    rcases hx with rfl | hx | hx
    · rcases hy with rfl | hy | hy
      · exact False.elim (Nat.lt_irrefl a lo)
      · exact Or.inl ⟨rfl, hy⟩
      · obtain ⟨l,w,_⟩ := rest.bounds hy
        exact False.elim (Nat.lt_asymm (Nat.lt_trans l w) hi)
    · obtain ⟨l,_,r⟩ := kids.bounds hx
      rcases hy with rfl | hy | hy
      · exact False.elim (Nat.lt_asymm l lo)
      · exact Or.inr (Or.inl (ih hx hy))
      · obtain ⟨j,w,_⟩ := rest.bounds hy
        exact False.elim (Nat.lt_asymm (Nat.lt_trans r (Nat.lt_trans j w)) hi)
    · obtain ⟨l,_,_⟩ := rest.bounds hx
      rcases hy with rfl | hy | hy
      · exact False.elim (Nat.lt_asymm (Nat.lt_trans kids.ordered l) lo)
      · obtain ⟨_,w,r⟩ := kids.bounds hy
        exact False.elim (Nat.lt_asymm (Nat.lt_trans (Nat.lt_trans w r) l) lo)
      · exact Or.inr (Or.inr (ir hx hy))

private theorem and_true {p q : Bool} : (p && q) = true ↔ p = true ∧ q = true := by
  constructor
  · cases p <;> cases q <;> intro h <;> cases h
    exact ⟨rfl, rfl⟩
  · rintro ⟨rfl,rfl⟩
    rfl

theorem nested_iff (t : Forest a b) (hx : t.Has x) (hy : t.Has y) :
    encloses x.enter x.leave y.enter y.leave = true ↔ t.Above x y := by
  constructor
  · intro h
    obtain ⟨l,r⟩ := and_true.mp h
    exact t.above_complete hx hy (Nat.le_of_ble_eq_true l) (Nat.le_of_ble_eq_true r)
  · intro h
    obtain ⟨l,r⟩ := t.above_sound h
    exact and_true.mpr ⟨Nat.ble_eq_true_of_le l, Nat.ble_eq_true_of_le r⟩

theorem first_enter (t : Forest a b) (h : t.First x) : x.enter = a := by
  cases t with
  | done => exact False.elim h
  | text => exact False.elim h
  | node => cases h; rfl

theorem first_of_enter (t : Forest a b) (hx : t.Has x) (h : x.enter = a) : t.First x := by
  cases t with
  | done => exact False.elim hx
  | text rest => exact False.elim (Nat.ne_of_gt (rest.bounds hx).1 h)
  | node kids rest =>
    rcases hx with h | hx | hx
    · exact h
    · exact False.elim (Nat.ne_of_gt (kids.bounds hx).1 h)
    · exact False.elim (Nat.ne_of_gt (Nat.lt_trans kids.ordered (rest.bounds hx).1) h)

theorem follows_sound (t : Forest a b) (h : t.Follows x y) : x.leave + 1 = y.enter := by
  induction t with
  | done => exact False.elim h
  | text _ ih => exact ih h
  | node _ rest ih ir =>
    rcases h with ⟨rfl, h⟩ | h | h
    · exact (rest.first_enter h).symm
    · exact ih h
    · exact ir h

theorem follows_complete (t : Forest a b) (hx : t.Has x) (hy : t.Has y)
    (e : x.leave + 1 = y.enter) : t.Follows x y := by
  induction t with
  | done => exact False.elim hx
  | text _ ih => exact ih hx hy
  | @node a m b kids rest ih ir =>
    rcases hx with rfl | hx | hx
    · rcases hy with rfl | hy | hy
      · exact False.elim (Nat.ne_of_gt (Nat.lt_trans kids.ordered (Nat.lt_succ_self m)) e)
      · obtain ⟨_,w,r⟩ := kids.bounds hy
        exact False.elim (Nat.ne_of_gt (Nat.lt_trans (Nat.lt_trans w r) (Nat.lt_succ_self m)) e)
      · exact Or.inl ⟨rfl, rest.first_of_enter hy e.symm⟩
    · obtain ⟨l,w,r⟩ := kids.bounds hx
      rcases hy with rfl | hy | hy
      · exact False.elim (Nat.ne_of_gt (Nat.lt_trans (Nat.lt_trans l w) (Nat.lt_succ_self _)) e)
      · exact Or.inr (Or.inl (ih hx hy))
      · exact False.elim (Nat.ne_of_lt (Nat.lt_of_le_of_lt r (rest.bounds hy).1) e)
    · obtain ⟨l,w,_⟩ := rest.bounds hx
      have after : m < x.leave + 1 := Nat.lt_trans (Nat.lt_trans l w) (Nat.lt_succ_self _)
      rcases hy with rfl | hy | hy
      · exact False.elim (Nat.ne_of_gt (Nat.lt_trans kids.ordered after) e)
      · obtain ⟨_,v,r⟩ := kids.bounds hy
        exact False.elim (Nat.ne_of_gt (Nat.lt_trans (Nat.lt_trans v r) after) e)
      · exact Or.inr (Or.inr (ir hx hy))

theorem adjacent_iff (t : Forest a b) (hx : t.Has x) (hy : t.Has y) :
    x.leave + 1 = y.enter ↔ t.Follows x y :=
  ⟨t.follows_complete hx hy, t.follows_sound⟩

end Forest
end Lexfold.Certificate

#print axioms Lexfold.Certificate.Forest.nested_iff
#print axioms Lexfold.Certificate.Forest.adjacent_iff
