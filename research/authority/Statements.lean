import Savings
import History

/- Each named proof must establish the full statement below. -/
section
open Savings

example : ∀ (start asOf : Nat) (settled determined : Evidence),
    answer start asOf settled determined = .notInForce ↔
      asOf < start := Savings.commencement

example : ∀ (start asOf : Nat) (settled determined : Evidence),
    answer start asOf settled determined = .excepted ↔
      start ≤ asOf ∧ (before start settled = true ∨ before start determined = true) := Savings.prior_event

example : ∀ (start asOf : Nat) (settled determined : Evidence),
    start ≤ asOf → before start settled = false → before start determined = false →
    (answer start asOf settled determined = .unresolved ↔
      settled = .missing ∨ determined = .missing) := Savings.missing_file

example : ∀ start asOf : Nat, start ≤ asOf →
    answer start asOf (.dated start) (.dated start) = .notExcepted := Savings.same_day

example : ∀ earlier later asOf day : Nat, earlier ≤ later → later ≤ asOf →
    ((answer earlier asOf (.dated day) .absent ≠ answer later asOf (.dated day) .absent) ↔
      earlier ≤ day ∧ day < later) := Savings.interval

example : ∀ earlier later asOf day : Nat, earlier ≤ later → later ≤ asOf →
    ((answer earlier asOf .absent (.dated day) ≠ answer later asOf .absent (.dated day)) ↔
      earlier ≤ day ∧ day < later) := Savings.interval_determination

example : ∀ day : Nat,
    (answer scotland baseline (.dated day) .absent ≠
     answer northernIreland baseline (.dated day) .absent) ↔
      733575 ≤ day ∧ day < 734485 := Savings.two_dates

example : answer scotland baseline (.dated july2010) .absent = .notExcepted ∧
    answer northernIreland baseline (.dated july2010) .absent = .excepted := Savings.example_2010

end

section
open History

example : ∀ (rows : List Entry) (r : Entry) (eventsBy evidenceBy : Nat),
    r ∈ view rows eventsBy evidenceBy ↔
      r ∈ rows ∧ r.occurred ≤ eventsBy ∧ r.dated ≤ evidenceBy := History.in_view

example : ∀ (rows : List Entry) (r : Entry) (day review : Nat),
    (r ∈ view rows day review ∧ r ∉ view rows day day) ↔
      r ∈ rows ∧ r.occurred ≤ day ∧ day < r.dated ∧ r.dated ≤ review := History.later_evidence

example : ∀ (rows : List Entry) (actor point : String) (a : Action),
    a ∈ actions rows actor point ↔
      ∃ r ∈ rows, (r.actor = actor ∧ r.target = some point) ∧
        r.action = a := History.relevant_action

example : ∀ (rows : List Entry) (source point : String) (a : Action),
    a ∈ supported_actions rows source point ↔
      ∃ r ∈ rows, (r.witness = source ∧ r.target = some point) ∧
        r.action = a := History.relevant_support

example : (view entries baseline baseline).length = 10 ∧
    (view entries baseline review).length = 11 ∧
    ((view entries baseline review).filter fun r =>
      decide (baseline < r.dated)).map Entry.point = ["jwanczuk-follow"] := History.later_account_at_baseline

example : supported_actions entries "jwanczuk" "odonnell-reading" = [.follows] ∧
    actions entries "jwanczuk" "odonnell-reading" = [] ∧
    actions entries "jwanczuk-ewca" "odonnell-reading" = [.follows] ∧
    ((entries.filter fun r => decide (r.target = some "odonnell-reading")).map
      Entry.actor) = ["jwanczuk-ewca"] ∧
    actions entries "jwanczuk" "jwanczuk-follow" = [.rejects, .reverses] := History.jwanczuk_attribution

example : actions (view entries baseline baseline) "agnew" "bear-link" = [.approves] ∧
    actions (view entries baseline baseline) "agnew" "bear-gap" = [.rejects] := History.agnew_on_bear

example : ¬ ∃ a : Action,
    actions (view entries baseline baseline) "agnew" "bear-link" = [a] ∧
    actions (view entries baseline baseline) "agnew" "bear-gap" = [a] := History.no_single_action

end
