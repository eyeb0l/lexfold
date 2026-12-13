"""Check the frozen panel, overlap bounds and proof receipts. Add --lean for replay."""

from argparse import ArgumentParser
from collections import defaultdict
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from itertools import combinations_with_replacement
import json
import re
import shutil
import sys
from tempfile import TemporaryDirectory
from pathlib import Path

from analyse import bounds, calculate, panel_csv
from capture import HERE, require
from observations import reconstruct

FORMAL = HERE.parent / "formal"
CLAIMS = {
    "necessary": "Every table meeting the margins stays inside the bounds.",
    "attainable": "Each integer in the range has a table with the stated margins.",
    "exact_range": "The range describes precisely the feasible counts, with or without the additional completion restriction.",
    "nonempty": "Compatible margins leave at least one feasible count.",
    "pending_in_time": "When pending cases outnumber late cases, at least the excess must be in the two in-time columns.",
    "split": "Retaining separate groups can narrow the range and can never widen it.",
    "stricter": "Requiring the first timing category to have finished can only raise the lower bound.",
    "not_identified": "Even with that requirement, identical margins can allow different answers.",
}
PINS = (
    "capture.py",
    "observations.py",
    "analyse.py",
    "verify.py",
    "Overlap.lean",
    "Statements.lean",
    "Evaluate.lean",
    "evidence/manifest.json",
)
# Every change is well typed. Give the wrong rule a closed example on which
# the accepted interval excludes it or admits an answer that it discards.
BREAKS = {
    "Reduce the late count by every pending case": (
        "max (s - l)",
        "max (s - (l-p))",
        "lower false 1 1 2 1 = 1",
    ),
    "Assume every case labelled in time met the ordinary deadline": (
        "min s (m + e)",
        "min s (m + e - e)",
        "upper 1 1 2 = 2",
    ),
    "Drop the selected-outcome cap": (
        "min s (m + e)",
        "min (s+1) (m + e)",
        "upper 2 1 1 = 1",
    ),
    "Ignore the additional completion restriction": (
        "if closed then s + p - (e + l)",
        "if closed then s + p - (e + l + p)",
        "lower true 1 1 2 2 = 2",
    ),
}


def load_runner():
    sys.path.insert(0, str(FORMAL))
    try:
        spec = spec_from_file_location("formal_tools", FORMAL / "verify.py")
        module = module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.pop(0)


def enumerate_small(limit=7):
    """Enumerate 3 by 3 tables, independently of the constructive proof."""
    classes = defaultdict(set)
    total = 0
    for n in range(limit + 1):
        # A multiset of cell indices represents each table exactly once.
        for visits in combinations_with_replacement(range(9), n):
            counts = tuple(visits.count(i) for i in range(9))
            m, e, late = (sum(counts[j : j + 3]) for j in (0, 3, 6))
            s, p = (sum(counts[j::3]) for j in (0, 1))
            x = counts[0] + counts[3]
            classes[m, e, late, s, p, False].add(x)
            if counts[1] == 0:
                classes[m, e, late, s, p, True].add(x)
            total += 1
    for (m, e, late, s, p, strict), observed in classes.items():
        smallest = max(0, s - late, s + p - e - late if strict else 0)
        largest = min(s, m + e)
        require(
            observed == set(range(smallest, largest + 1)),
            f"Hole in range {m, e, late, s, p, strict}",
        )
    return dict(maximum_total=limit, tables=total, sets_of_margins=len(classes))


def examples(panel):
    for entries in panel.values():
        for name in sorted(entries):
            row = entries[name]
            for broad in (False, True):
                s = row.full + row.partial if broad else row.full
                yield (
                    (row.met, row.extended, row.late, s, row.pending),
                    bounds(row, broad),
                )


def verify_table(inputs, x, table, closed):
    """Re-add all nine exported cells. No use of the Lean construction here."""
    m, e, late, s, p = inputs
    require(len(table) == 9 and min(table) >= 0, "Wrong table shape or negative value")
    require(
        tuple(sum(table[i : i + 3]) for i in (0, 3, 6)) == (m, e, late)
        and tuple(sum(table[i::3]) for i in (0, 1, 2)) == (s, p, m + e + late - s - p),
        "Timeliness or outcome margins changed",
    )
    require(table[0] + table[3] == x, "Inconsistent joint count")
    require(not closed or table[1] == 0, "Outstanding case put in the first column")


def mutation_program(program):
    # Copy definitions alone, avoiding a failing proof as a supposed witness.
    definitions = program.split("theorem necessary")[0].removeprefix("import Init")
    code = ["import Overlap", "open Lexfold.Overlap"]
    for index, (needle, replacement, claim) in enumerate(BREAKS.values()):
        require(definitions.count(needle) == 1, "Recheck mutation site")
        ns = f"Wrong{index}"
        source = definitions.replace("Lexfold.Overlap", ns).replace(needle, replacement)
        code.extend(
            [
                f"example : {claim} := by decide",
                source,
                "end " + ns,
                f"example : ¬ ({ns}.{claim}) := by decide",
            ]
        )
    return "\n".join(code) + "\n"


def run_lean(program, tools, executable, names, cases):
    with TemporaryDirectory(prefix="lexfold-foi-") as tmp:
        work = Path(tmp)
        suite = tools.Suite(executable, work)
        (work / "Wrong.lean").write_text(mutation_program(program))
        for name in ("Overlap", "Statements", "Evaluate", "Wrong"):
            if name != "Wrong":
                shutil.copyfile(HERE / f"{name}.lean", work / f"{name}.lean")
            require(not suite.compile(name), f"Unexpected Lean diagnostics for {name}")
        sample = "".join(",".join(map(str, values)) + "\n" for values, _ in cases)
        res = suite.run(suite.lean, "--run", "Evaluate.lean", stdin=sample)
        lines = res.stdout.splitlines()
        require(len(lines) == 3 * len(cases), "Rows missing from the Lean cross-check")
        for i, (values, expected) in enumerate(cases):
            for j, answer in enumerate(expected):
                x, *matrix = map(int, lines[i * 3 + j].split(","))
                require(x == answer, "Lean and Python interval limits disagree")
                verify_table(values, x, matrix, j != 0)
        print(f"Checked {len(lines):,} constructed tables", flush=True)
        export = work / "proof.ndjson"
        with export.open("w", encoding="utf-8") as output:
            suite.run(suite.bin / "leanexport", "Overlap", "--", *names, output=output)
        tools.inspect_export(export, names)
        config = dict(
            use_stdin=False,
            export_file_path=str(export),
            permitted_axioms=sorted(tools.AXIOMS),
            unpermitted_axiom_hard_error=True,
            num_threads=2,
            nat_extension=True,
            string_extension=True,
        )
        (work / "nanoda.json").write_text(json.dumps(config))
        for checker, args in tools.CHECKERS.items():
            suite.run(suite.bin / checker, *args)
            print(f"{checker} accepted all {len(names)} overlap theorems", flush=True)


def verify(lean=None):
    panel, annual, audit = reconstruct()
    data = calculate(panel, annual, audit)
    tools = load_runner()
    program = (HERE / "Overlap.lean").read_text()
    names = ["Lexfold.Overlap." + name for name in CLAIMS]
    require(
        list(CLAIMS) == re.findall(r"^theorem (\w+)\b", program, re.M),
        "Unmatched theorem",
    )
    require(
        not re.search(r"\b(sorry|admit|axiom|unsafe|native_decide)\b", program),
        "Inspect proof",
    )
    mutation_program(program)
    cases = list(examples(panel))
    if lean:
        run_lean(program, tools, lean, names, cases)
    data.update(
        coverage="Quarterly non-routine requests, 39 central government reporting bodies",
        unit="Percentages of eligible requests. Changes in percentage points.",
        bounds="Broad uses grants in full and partial withholdings. Full uses grants in full only. The additional closed lower bound requires all cases in the deadline-met column to have finished.",
        proof=dict(
            lean=tools.LEAN_VERSION,
            commit=tools.LEAN_COMMIT,
            checkers=list(tools.CHECKERS),
            axioms=sorted(tools.AXIOMS),
            claims=[
                dict(name=n, statement=v)
                for n, v in zip(names, CLAIMS.values(), strict=True)
            ],
            negative_controls=list(BREAKS),
            real_tables=3 * len(cases),
            enumeration=enumerate_small(),
            sha256={k: sha256((HERE / k).read_bytes()).hexdigest() for k in PINS},
        ),
    )
    return data, panel_csv(panel).encode()


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument(
        "--lean", help="Path to the full Lean 4.36.0 toolchain's lean binary"
    )
    parser.add_argument(
        "--record",
        action="store_true",
        help="Replace recorded results after proof replay",
    )
    args = parser.parse_args()
    if args.record and not args.lean:
        parser.error("--record requires --lean")
    report, export = verify(args.lean)
    location = HERE / "results.json"
    csv = HERE / "panel.csv"
    if args.record:
        csv.write_bytes(export)
        location.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    require(csv.read_bytes() == export, "Panel extract changed")
    require(
        report == json.loads(location.read_text()),
        "FOI panel or proof inputs differ from this edition",
    )
    print(
        "FOI panel checked",
        "with Lean replay" if args.lean else "against recorded proofs",
        report["proof"]["enumeration"],
    )


if __name__ == "__main__":
    main()
