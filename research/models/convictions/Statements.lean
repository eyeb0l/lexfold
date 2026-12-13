import Entries

namespace Lexfold.Entry

example : ∀ day date act flag, source day date act flag = draft day date act :=
  restatement
example : ∀ day d act flag, codeStart ≤ day → d ≤ day →
    (source day (some d) act flag = .preserved act ↔ d < codeStart) :=
  original_controls
example : ∀ day act flag, codeStart ≤ day → source day none act flag = .missing :=
  unknown_date
example : ∀ day a b act flag, a < codeStart → codeStart ≤ b → b ≤ day →
    ¬ ∃ v, source day (some a) act flag = v ∧ source day (some b) act flag = v :=
  no_single_answer

end Lexfold.Entry

namespace Lexfold.Charge

example : ∀ limit d ds, saved limit d ds = true ↔ earliest d ds < limit :=
  any_early
example : ∀ d ds, reading d ds = vintage (earliest d ds) :=
  earliest_controls
example : ∀ a b, a ≤ b → vintage a ≤ vintage b :=
  monotone
example : ∀ d e es, reading d (e::es) = min (vintage d) (reading e es) :=
  add_count
example : ∀ lo hi, lo ≤ hi →
    ((∀ d, lo ≤ d → d ≤ hi → vintage d = vintage lo) ↔ vintage lo = vintage hi) :=
  interval_exact
example : Entry.source 20201202 (some 20201201) .offence false = .notExcluded ∧
    reading 20200413 [] = 0 ∧ reading 20200414 [] = 1 ∧
    reading 20200414 [20200413] = 0 ∧ reading 20200413 [20200414] = 0 :=
  same_conviction

end Lexfold.Charge
