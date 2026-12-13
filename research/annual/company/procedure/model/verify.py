"""Validate the frozen calendar study, or recompile, replay and export its proofs."""
from __future__ import annotations

import argparse
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import re
import shutil
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
FORMAL = HERE.parents[3] / "formal"
MODULES = {"Timing": "../../timing/Timing.lean", "Filing": "Filing.lean",
           "Statements": "Statements.lean", "Trace": "Trace.lean"}
CLAIMS = {
    "interval": "On one interval already begun by upload, effect at filing implies effect at upload.",
    "no_gap": "Even without the grant assumption, effect at both endpoints rules out a gap at upload.",
    "placement": "Give the precise interval bounds for 100, 110 and 010 on expiry or supersession.",
    "timing_date": "The first check equals the earlier date limb under the transition without erasure.",
    "timing_route": "The earlier route also depends on suitability and surviving effect.",
    "unchanged_dates": "The same dates can leave a route open or fail it on accompaniment or completion.",
    "forced_pairs": "Three pairs each disagree on just one admissible observation.",
    "sufficient": "Any list containing all three contrasts separates all five checks.",
    "necessary_and_sufficient": "Under the interval implication every separating list contains all three.",
    "unanimous": "Agreement on one row occurs exactly at 000, 111 or 011.",
    "ambiguous_pass": "A single positive answer never identifies one of the five checks.",
    "sixth_rule": "Checking period end alone differs from the first rule only on 011 in this domain.",
    "late_start": "Allow a grant after upload and 001 can replace 110.",
    "interrupted": "Allow interrupted effect and 101 can replace 100.",
    "dated_rows": "The six dated examples realise the six admissible triples.",
}
INVALID = (
    ("B,1,01,0\n", "non-canonical number"), ("B,-1,0,0\n", "expected natural"),
    ("B,1,0,2\n", "invalid bit"), ("B,1,0,0", "truncated row"),
    ("B,1,0,0,0\n", "unknown record"), ("C,1,2,1,3,4,1\n", "invalid calendar"),
    ("C,1,2,1,2,4,1,4\n", "invalid calendar"), ("C,1,2,1,5,4,1,4\n", "invalid calendar"),
    ("C,1,2,1,3,4,2,1\n", "invalid calendar"), ("C,1,2,1,3,4,3,4\n", "invalid calendar"),
    ("C,1,2,1,3,4,0,4\n", "invalid calendar"),
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def shared():
    sys.path.insert(0, str(FORMAL))
    try:
        spec = spec_from_file_location("formal_verifier", FORMAL / "verify.py")
        module = module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.pop(0)


def source(name):
    return (HERE / MODULES[name]).read_text(encoding="utf-8")


def inventory():
    for name, dependency in (("Timing", "Init"), ("Filing", "Timing"),
                             ("Statements", "Filing"), ("Trace", "Filing")):
        text = source(name)
        require(not re.search(r"\b(sorry|admit|axiom|native_decide|unsafe|implemented_by)\b", text),
                "Unexpected proof shortcut in " + name)
        require(re.findall(r"^import .*", text, re.M) == ["import " + dependency], "Imports in " + name)
    text = source("Filing")
    statements = [(m[1], text.count("\n", 0, m.start()) + 1)
                  for m in re.finditer(r"^theorem (\w+)\b", text, re.M)]
    locks = re.findall(r"^example :.*? := (\w+)$", source("Statements"), re.M | re.S)
    require([n for n, _ in statements] == list(CLAIMS) == locks, "Proof and statement inventory")
    return [dict(id=n, line=line, meaning=CLAIMS[n]) for n, line in statements]


def controls(suite, work):
    def change(module, name, old, new):
        text = source(module)
        require(text.count(old) == 1, "Mutation site in " + name)
        (work / (name + ".lean")).write_text(text.replace(old, new), encoding="utf-8")

    change("Filing", "Duplicate", "(b.last || b.filed) && b.uploaded", "b.last || b.filed")
    failures = suite.compile("Duplicate", expect_error=True)
    target = next(item for item in inventory() if item["id"] == "sufficient")
    end = next(item for item in inventory() if item["id"] == "necessary_and_sufficient")
    require(any(target["line"] <= row["pos"]["line"] < end["line"] and
                "Rule.transition ≠ Rule.additional" in row["data"] and
                "proved that the proposition" in row["data"] for row in failures),
            "Expected a counterexample to sufficiency when the upload condition disappears")

    change("Filing", "Weaker", "theorem necessary_and_sufficient (rows",
           "theorem necessary_and_sufficient (_extra : True) (rows")
    require(not suite.compile("Weaker"), "Weaker statement failed to compile")
    change("Statements", "Challenge", "import Filing", "import Weaker")
    failures = suite.compile("Challenge", expect_error=True)
    require(len(failures) == 1 and failures[0]["data"].startswith("Type mismatch\n  necessary_and_sufficient"),
            "Expected the independent type to reject an extra premise")

    # An off-by-one translation in the replay code need not break any theorem.
    change("Trace", "ExtraDay", "some (.expiry d)", "some (.expiry (d+1))")
    require(not suite.compile("ExtraDay"), "Expiry mutant failed to compile")
    row = "C,739189,739251,738187,739283,739330,1,739283\n"
    for script, expected in (("Trace", "100,10010"), ("ExtraDay", "110,10111")):
        answer = suite.run(suite.lean, "--run", script + ".lean", stdin=row)
        require(answer.stdout == expected + ",transition,1,1\n", "Expiry boundary in " + script)
    for row, reason in INVALID:
        bad = suite.run(suite.lean, "--run", "Trace.lean", stdin=row, expect_error=True)
        require(not bad.stdout and reason in bad.stderr, "Unexpected rejection for " + repr(row))
    print(f"Detected all three changes and rejected {len(INVALID)} malformed rows", flush=True)


def replay(tools, lean, requests, answers):
    with TemporaryDirectory(prefix="lexfold-filing-") as tmp:
        work = Path(tmp)
        suite = tools.Suite(lean, work)
        for name, path in MODULES.items():
            shutil.copyfile(HERE / path, work / (name + ".lean"))
            require(not suite.compile(name), "Unexpected diagnostics in " + name)
        observed = suite.run(suite.lean, "--run", "Trace.lean", stdin=requests).stdout
        require(observed == answers, "Lean and calendar traces differ")
        print(f"Matched {len(answers.splitlines())} trace rows", flush=True)
        controls(suite, work)
        proof = work / "proof.ndjson"
        names = ["Lexfold.Filing." + name for name in CLAIMS]
        with proof.open("w", encoding="utf-8") as stream:
            suite.run(suite.bin / "leanexport", "Filing", "--", *names, output=stream)
        tools.inspect_export(proof, names)
        config = dict(use_stdin=False, export_file_path=str(proof), permitted_axioms=sorted(tools.AXIOMS),
                      unpermitted_axiom_hard_error=True, num_threads=2, nat_extension=True, string_extension=True)
        (work / "nanoda.json").write_text(json.dumps(config), encoding="utf-8")
        for checker, args in tools.CHECKERS.items():
            jobs = ["--jobs=1"] if checker in {"con-ron", "con-leche"} else []
            suite.run(suite.bin / checker, *jobs, *args)
            print(f"{checker} accepted all {len(names)} statements", flush=True)


def build(lean=None):
    from calendars import report

    claims = inventory()
    calendar, requests, answers = report()
    tools = shared()
    if lean:
        replay(tools, lean, requests, answers)
    files = [*MODULES.values(), "cases.json", "calendars.py", "verify.py", "test_filing.py",
             "../protocol.md", "../../timing/cases.json", "../../timing/calendar_check.py",
             "../../../../formal/verify.py"]
    return dict(calendar=calendar, proof=dict(lean=tools.LEAN_VERSION, commit=tools.LEAN_COMMIT,
        checkers=list(tools.CHECKERS), axioms=sorted(tools.AXIOMS), claims=claims,
        controls=["Drop the upload condition.", "Add a premise to the minimality statement.",
                  "Allow one extra day of effect at expiry."], invalid_rows=len(INVALID),
        inputs={name: sha256((HERE / name).read_bytes()).hexdigest() for name in files}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", help="Path to the pinned Lean executable")
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    if args.record and not args.lean:
        parser.error("Recording requires --lean")
    text = json.dumps(build(args.lean), ensure_ascii=False, indent=2) + "\n"
    out = HERE / "results.json"
    if args.record:
        out.write_text(text, encoding="utf-8")
    require(text == out.read_text(encoding="utf-8"), "Changed data, proof or replay files")
    print("Filing model checked", "with Lean" if args.lean else "offline (Lean not run)")
