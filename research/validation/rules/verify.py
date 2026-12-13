"""Reproduce the independent threshold and calendar review offline."""

from argparse import ArgumentParser
from datetime import date, timedelta
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import re
import shutil
import sys

from documents import FORMAL, HERE, check, digest, require

CLAIMS = ("matchesOriginal", "difference", "bothEqualities", "answers", "distinct", "cannotUseTwo")
# These are pence. The first three pairs form the diagnostic panel.
PAIRS = (
    (100000, 0),
    (1000000, 800000),
    (200000, 150000),
    (500000, 400000),
    (499995, 399996),
    (499996, 399997),
    (100001, 0),
    (499999, 399999),
    (1000000, 800001),
    (1000000, 799999),
    (200000, 50000),
    (0, 0),
    (600000, 600001),
    (500001, 400001),
    (500005, 400004),
    (100000, 100000),
)
# Year-month-day of last trigger, length, request, receipt, last day.
# The dates, chosen before calculating, include the four March examples in DR-CON-01.
DATES = (
    ("2024-01-31", 30, "2024-02-23", "2024-02-29", "2024-03-08"),
    ("2024-01-31", 30, "2024-02-24", "2024-02-29", "2024-03-07"),
    ("2024-01-31", 30, "2024-02-25", "2024-02-29", "2024-03-07"),
    ("2024-01-31", 30, "2024-03-01", "2024-03-01", "2024-03-08"),
    ("2023-01-31", 30, "2023-02-23", "2023-03-01", "2023-03-09"),
    ("2024-12-13", 30, "2025-01-01", "2025-01-02", "2025-01-14"),
    ("2024-12-31", 30, "2025-01-01", "2025-01-01", "2025-01-31"),
    ("2024-03-01", 30, "2024-03-04", "2024-03-06", "2024-04-03"),
    ("2024-03-01", 30, "2024-03-30", "2024-04-02", "2024-04-09"),
    ("2024-03-01", 30, "2024-03-25", "2024-03-25", "2024-04-01"),
    ("2024-03-01", 5, "2024-03-05", "2024-03-06", "2024-03-13"),
)


def verdict(assessed, deducted, strict_cash, strict_percent, gross):
    # Read the two *exceptions* and count in hundredths of a penny.
    if deducted >= assessed:
        return False
    amount = assessed if gross else assessed - deducted
    below = amount <= 100000 if strict_cash else amount < 100000
    too_much = 100 * deducted >= 80 * assessed if strict_percent else 100 * deducted > 80 * assessed
    return not (below or too_much)


def calendar(trigger, days, request, receipt, expected):
    # Start with the dates that could have counted under the original clock.
    # Keep those left unused when the request was made. Allocate a fresh date
    # after receipt for each unused one, subject to the seven-day floor.
    start, q, r = map(date.fromisoformat, (trigger, request, receipt))
    running = [start + timedelta(days=i) for i in range(1, days + 1)]
    require(q in running and q <= r, "Invalid request or receipt")
    unused = [day for day in running if q <= day]
    last = r + timedelta(days=max(7, len(unused)))
    require(last.isoformat() == expected, "Unexpected calendar answer")
    return dict(
        trigger=trigger,
        request=request,
        receipt=receipt,
        limit=days,
        request_day=(q - start).days,
        receipt_day=(r - start).days,
        last_day=(last - start).days,
        last_date=expected,
    )


def bools(values):
    return " ".join(str(x).lower() for x in values)


def checks():
    cases, answers = [], set()
    closed = ["import Boundaries", "open Lexfold Lexfold.Review"]
    for choices in product((False, True), repeat=3):
        values = [verdict(a, d, *choices) for a, d in PAIRS]
        code = tuple(values[:3])
        cash, percent, gross = choices
        require(code == (not cash, not percent, gross), "Indistinguishable panel")
        answers.add(code)
        cases.append(dict(strict_cash=cash, strict_percent=percent, gross=gross, outcomes=values))
        for (a, d), value in zip(PAIRS, values, strict=True):
            closed.append(
                f"example : reading {bools(choices)} {a} {d} = {str(value).lower()} := by decide"
            )
    require(len(answers) == 8, "Panel misses a reading")
    calendars = [calendar(*entry) for entry in DATES]
    for row in calendars:
        args = f"{row['limit']} {row['request_day']} {row['receipt_day']}"
        closed.append(f"example : Repair.source {args} = {row['last_day']} := by decide")
        closed.append(
            f"example : Repair.check {row['limit']} {row['request_day']} "
            f"(some {row['receipt_day']}) = .deadline {row['last_day']} := by decide"
        )
    chapter = (HERE / "essay.md").read_text(encoding="utf-8")
    links = re.findall(r"\]\((rules\.html\?[^)]+)\)", chapter)
    expected = [f"rules.html?assessed={a // 100}&deducted={d // 100}#tax" for a, d in PAIRS[:3]]
    leap = calendars[0]
    expected.append(
        f"rules.html?limit={leap['limit']}&request={leap['request_day']}"
        f"&receipt={leap['receipt_day']}#repair"
    )
    require(links == expected, "Chapter example links differ from the test cases")
    return cases, calendars, "\n".join(closed) + "\n"


def proof_tools():
    # Reuse the pinned release runner and checker configurations. Neither the
    # Python threshold implementation nor its test grid supplies these answers.
    sys.path.insert(0, str(FORMAL))
    try:
        spec = spec_from_file_location("study_tools", FORMAL / "verify.py")
        module = module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.pop(0)


def prove(executable, closed):
    tools = proof_tools()
    names = ["Lexfold.Review." + name for name in CLAIMS]
    with TemporaryDirectory(prefix="lexfold-boundaries-") as directory:
        work = Path(directory)
        suite = tools.Suite(executable, work)
        for module in ("Boundaries", "Statements"):
            shutil.copyfile(HERE / (module + ".lean"), work / (module + ".lean"))
        (work / "Cases.lean").write_text(closed, encoding="utf-8")
        for module in ("Rules", "Boundaries", "Statements", "Cases"):
            require(not suite.compile(module), f"Unexpected diagnostic in {module}")
        export = work / "proof.ndjson"
        with export.open("w", encoding="utf-8") as output:
            suite.run(suite.bin / "leanexport", "Boundaries", "--", *names, output=output)
        tools.inspect_export(export, names)
        nanoda = dict(
            use_stdin=False,
            export_file_path=str(export),
            permitted_axioms=sorted(tools.AXIOMS),
            unpermitted_axiom_hard_error=True,
            num_threads=2,
            nat_extension=True,
            string_extension=True,
        )
        (work / "nanoda.json").write_text(json.dumps(nanoda), encoding="utf-8")
        for checker, args in tools.CHECKERS.items():
            suite.run(suite.bin / checker, *args)
            print(f"{checker} accepted all six additional claims", flush=True)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--lean", help="Use the complete Lean 4.36.0 toolchain")
    parser.add_argument("--compare-live", action="store_true", help="Check supplementary downloads")
    parser.add_argument("--record", action="store_true", help="Re-pin results after a full run")
    args = parser.parse_args()
    if args.record and not args.lean:
        parser.error("--record requires --lean")
    documents = check(args.compare_live)
    cases, calendars, closed = checks()
    if args.lean:
        prove(args.lean, closed)
    production = [
        "Boundaries.lean",
        "Statements.lean",
        "documents.py",
        "verify.py",
        "evidence/manifest.json",
        "../../formal/Rules.lean",
        "../../formal/verify.py",
    ]
    data = dict(
        baseline="2025-01-01",
        observed="2026-12-13",
        lean="4.36.0",
        claims=CLAIMS,
        tax_pairs_in_pence=PAIRS,
        panel_size=3,
        readings=cases,
        dates=calendars,
        closed_examples=closed.count("example :"),
        cases_sha256=digest(closed.encode()),
        sha256={name: digest((HERE / name).read_bytes()) for name in production},
    )
    result = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    record = HERE / "results.json"
    if args.record:
        record.write_text(result, encoding="utf-8")
    require(record.read_text(encoding="utf-8") == result, "Independent review results changed")
    print(
        f"Checked {documents} captures, {len(cases) * len(PAIRS)} tax readings "
        f"and {len(calendars)} calendars."
    )
    print(
        "Lean rerun complete." if args.lean else "Verified the recorded checks only. Lean was not run."
    )


if __name__ == "__main__":
    main()
