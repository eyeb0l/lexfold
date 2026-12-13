/-
Small calendars for the mutation tests. These are proved admissible without
using Claims, which should fail to compile after each change.
-/
import Rules
open Lexfold.Clocks

def every (_ : Nat) : Bool := true
def exceptDate (h d : Nat) : Bool := decide (d ≠ h)
def skipDate (h d : Nat) : Nat := if d = h then d + 1 else d

theorem allOpen : Valid every id := by
  intro d
  exact ⟨Nat.le_refl _, rfl, fun _ h _ => h⟩

theorem validSkip (h : Nat) : Valid (exceptDate h) (skipDate h) := by
  intro d
  refine ⟨?_, ?_, ?_⟩
  · unfold skipDate
    split <;> omega
  · simp [exceptDate, skipDate]
    split <;> simp <;> omega
  · intro i lo ok
    simp [exceptDate] at ok
    unfold skipDate
    split <;> omega
