"""Executable counterexamples to plausible alterations of the finite decision rule."""

from case_sources import require
from enumeration import BLOCKS, evaluate, result_names

# Description, exact edit, partial record, expected bit mask after the edit.
MUTANTS = (
    ("Treat a possible span as established", "decide (m i = .yes)", "decide (m i ≠ .no)", "?YN", 2),
    (
        "Leave the final span out of B",
        "let allSpans := last :: others",
        "let allSpans := others",
        "NYY",
        5,
    ),
    ("Discard the earlier history", "split := allSpans.any", "split := [last].any", "YYN", 0),
    (
        "One good fact suffices for a span",
        "(s.all fun i => decide (m i ≠ .no))",
        "(s.any fun i => decide (m i ≠ .no))",
        "YNN",
        3,
    ),
    (
        "Require proof before allowing a possible span",
        "(s.all fun i => decide (m i ≠ .no))",
        "(s.all fun i => decide (m i = .yes))",
        "?YN",
        1,
    ),
    (
        "Resolve the same missing fact differently for A and B",
        "decide (m i ≠ .yes) && outside i s",
        "decide (m i ≠ .yes)",
        "Y?Y",
        7,
    ),
    ("Require the entire final span to fail", "(last.any fun i", "(last.all fun i", "YYN", 0),
    (
        "Require proof before allowing a possible failure",
        "decide (m i ≠ .yes) && outside i s",
        "decide (m i = .no) && outside i s",
        "YY?",
        4,
    ),
    (
        "Discard a known positive fact",
        "decide (m i ≠ .yes) && outside i s",
        "outside i s",
        "YYY",
        6,
    ),
    (
        "Look for failure anywhere in the record",
        "(last.any fun i",
        "((others.flatten ++ last).any fun i",
        "NYY",
        6,
    ),
    ("One final fact suffices for A", "both := last.all", "both := last.any", "YYN", 6),
    (
        "Exclude unknowns from possible success of A",
        "both := last.all fun i => decide (m i ≠ .no)",
        "both := last.all fun i => decide (m i = .yes)",
        "YY?",
        2,
    ),
)

WEAKEN = {
    "minimal_evidence": (
        "(r : Record T) :",
        "(r : Record T) (_known : ∀ i, r.yes i ∨ r.no i) :",
        "Assume no facts are missing",
    ),
    "uncertain_loss": (
        "(ordered : lo ≤ hi) :",
        "(ordered : lo ≤ hi) (_strict : lo < hi) :",
        "Omit single-point ranges",
    ),
}


def outcomes_literal(mask):
    return "⟨" + ", ".join("true" if mask & bit else "false" for bit in (1, 2, 4)) + "⟩"


def witnesses(program):
    body = program.split("def outcomes ", 1)[1].split("/--", 1)[0].strip()
    lean = ["import Boundary", "open Lexfold.Boundary"]
    cases = []
    for i, (description, old, new, key, wrong) in enumerate(MUTANTS):
        require(body.count(old) == 1, f"Changed mutation site for {description}")
        name = f"altered{i}"
        altered = body.replace(old, new)
        lean.append(f"def {name} {altered}")
        marks = {"Y": "Mark.yes", "N": "Mark.no", "?": "Mark.unknown"}
        values = ", ".join(marks[c] for c in key)
        args = f"[1, 2] [[0, 1], [0, 1, 2]] (fun i => [{values}][i]?.getD .unknown)"
        correct = evaluate(*BLOCKS, key)
        require(correct != wrong, f"Uninformative counterexample for {description}")
        for function, answer in (("outcomes", correct), (name, wrong)):
            lean.append(f"example : {function} {args} = {outcomes_literal(answer)} := by decide")
        cases.append(
            {
                "change": description,
                "record": key,
                "correct": result_names(correct),
                "altered": result_names(wrong),
            }
        )
    return cases, "\n\n".join(lean) + "\n"


def weak_program(program):
    for theorem, (old, new, _) in WEAKEN.items():
        start = program.index("theorem " + theorem + " ")
        end = program.index(" := by", start)
        header = program[start:end]
        require(header.count(old) == 1, f"Changed statement for {theorem}")
        program = program[:start] + header.replace(old, new) + program[end:]
    return program
