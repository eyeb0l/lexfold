"""Replay the declarations, executable comparisons and negative controls in isolation."""

import json
import re
import sys
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from tempfile import TemporaryDirectory

from experiments import require

HERE = Path(__file__).resolve().parent
FORMAL = HERE.parents[1] / "formal"
PREFIX = "Place."
VERSION = "4.36.0"
COMMIT = "611c117bfaf7b7ae1cfcf246ce6fba31e8f509e9"
AXIOMS = ["Classical.choice", "Quot.sound", "propext"]
CHECKERS = ["leanchecker", "leanchecker-paranoid", "lean4lean", "nanoda_bin", "con-leche", "con-ron"]
INVALID = (
    "\n", "X,1\n", "H,1,3,4\n", "H,-1\n", "H,+1\n", "H,01\n", "H,1.5\n", "H,1",
    "L,1,1,3\n", "D,4,1,1,1,1,1,2,1,2\n", "D,1,1,1,3,1,1,2,1,2\n",
    "A,1,2,1\n", "Q,1,0,1,1,1,3\n", "P,1,6,1,1,0,1,1,1,2,4,1,1,3,5,1,0,6\n",
)
WEAKEN = {
    "Deposit.cannotMerge": ("(right : 0 < b) :", "(right : 0 < b) (_even : (a+b) % 2 = 0) :"),
    "Record.earlierNotice": ("(prior : f.notified < start) (later : start ≤ f.begun)",
                             ("(prior : f.notified < start) (later : start ≤ f.begun)\n"
                             "    (_contradiction : start ≤ f.notified)")),
}


def harness():
    # Reuse the repository's pin checks, clean process environment and
    # export reader. No trusted input is read from a local Lean project.
    sys.path.insert(0, str(FORMAL))
    try:
        spec = spec_from_file_location("place_harness", FORMAL / "verify.py")
        module = module_from_spec(spec)
        spec.loader.exec_module(module)
    finally:
        sys.path.pop(0)
    require((module.LEAN_VERSION, module.LEAN_COMMIT) == (VERSION, COMMIT) and
            list(module.CHECKERS) == CHECKERS and sorted(module.AXIOMS) == AXIOMS,
            "Review shared proof verifier pins")
    module.ROOT = HERE
    module.INVALID = INVALID
    return module


def declarations():
    claims = (HERE / "Claims.lean").read_text(encoding="utf-8")
    locks = (HERE / "Locks.lean").read_text(encoding="utf-8")
    results = {}
    for ns in ("Deposit", "Record"):
        section = claims.split("namespace " + ns + "\n", 1)[1].split("end " + ns, 1)[0]
        lock = locks.split("open " + ns + "\n", 1)[1].split("\nend", 1)[0]
        props = re.findall(r"^example : (.*?) := (\w+)$", lock, re.MULTILINE | re.DOTALL)
        definitions = list(re.finditer(r"^theorem (\w+)\b.*? := by$", section, re.MULTILINE | re.DOTALL))
        require(len(props) == len(definitions) > 0, "Missing statement lock")
        for (typ, short), decl in zip(props, definitions, strict=True):
            key = ns + "." + short
            require(decl[1] == short and key not in results, f"Wrong declaration {key}")
            start = claims.index(section) + decl.start()
            end = claims.index("\n\n", claims.index(section) + decl.end())
            results[key] = {"type": " ".join(typ.split()), "line": 1 + claims.count("\n", 0, start),
                            "end": 1 + claims.count("\n", 0, end)}
    reports = re.findall(r"^#print axioms Place\.(\S+)$", locks, re.MULTILINE)
    require(list(results) == reports and len(reports) == locks.count("example :"),
            "Every published statement needs an axiom report")
    return results


def mutations(types):
    tests = json.loads((HERE / "mutations.json").read_text(encoding="utf-8"))
    program = (HERE / "Place.lean").read_text(encoding="utf-8")
    require(len(tests) == len({x["change"] for x in tests}), "Non-unique mutation label")
    for test in tests:
        require(test["claim"] in types and test["before"] != test["after"] and
                test["old"] != test["new"] and program.count(test["old"]) == 1,
                "Invalid mutation target: " + test["change"])
    return tests


def export(suite, runner, names):
    for module in ("Place", "Claims", "Replay"):
        require(not suite.compile(module), "Unexpected diagnostics from " + module)
    reports = {}
    for message in suite.compile("Locks"):
        result = re.fullmatch(r"'(Place\.\S+)' depends on axioms: \[(.*)\]", message["data"])
        require(result and result[1] not in reports, f"Unexpected report {message}")
        reports[result[1]] = set(result[2].split(", "))
    require(list(reports) == names and all(group <= set(AXIOMS) for group in reports.values()),
            "Unexpected exported axioms")
    proof = suite.scratch / "proof.ndjson"
    with proof.open("w", encoding="utf-8") as out:
        suite.run(suite.bin / "leanexport", "Claims", "--", *names, output=out)
    runner.inspect_export(proof, names)
    policy = {
        "use_stdin": False, "export_file_path": str(proof), "permitted_axioms": AXIOMS,
        "unpermitted_axiom_hard_error": True, "num_threads": 2, "nat_extension": True,
        "string_extension": True,
    }
    (suite.scratch / "nanoda.json").write_text(json.dumps(policy), encoding="utf-8")
    for checker, args in runner.CHECKERS.items():
        suite.run(suite.bin / checker, *args)
        print(f"{checker} accepted the export", flush=True)


def reject_weakenings(suite):
    original = (HERE / "Claims.lean").read_text(encoding="utf-8")
    target = suite.scratch / "Claims.lean"
    for claim, (old, new) in WEAKEN.items():
        require(original.count(old) == 1, "Ambiguous weakening")
        target.write_text(original.replace(old, new), encoding="utf-8")
        require(not suite.compile("Claims"), f"The weaker {claim} must itself compile")
        errors = suite.compile("Locks", expect_error=True)
        require(any(m["severity"] == "error" and claim.split(".")[1] in m["data"] for m in errors),
                f"Statement lock missed {claim}")
        print("Rejected weaker " + claim, flush=True)
    target.write_text(original, encoding="utf-8")


def witness(suite, tests, types, side):
    # A tactic failure alone is inconclusive. In the changed model check
    # both an observable difference and the negation of the locked claim.
    lines = ["import Place", "open Place"]
    for test in tests:
        claim = test["claim"]
        lines += ["section", "open " + claim.split(".")[0],
                  f"example : {test['term']} = {test[side]} := by decide"]
        if side == "after":
            lines += [f"example : ¬ ({types[claim]['type']}) := by", "  intro h",
                      f"  have conflict := {test['specialise']}", "  clear h",
                      "  revert conflict", "  decide"]
        lines += ["end"]
    (suite.scratch / "Witness.lean").write_text("\n".join(lines) + "\n", encoding="utf-8")
    require(not suite.compile("Witness"), "Unexpected witness diagnostics")


def reject_mutations(suite, tests, types):
    program = (HERE / "Place.lean").read_text(encoding="utf-8")
    target = suite.scratch / "Place.lean"
    witness(suite, tests, types, "before")
    for test in tests:
        claim = test["claim"]
        loc = types[claim]
        target.write_text(program.replace(test["old"], test["new"]), encoding="utf-8")
        require(not suite.compile("Place"), "Mutation did not compile cleanly")
        witness(suite, [test], types, "after")
        errors = suite.compile("Claims", expect_error=True)
        require(any(m["severity"] == "error" and m["fileName"].endswith("Claims.lean") and
                    loc["line"] <= m["pos"]["line"] <= loc["end"] for m in errors),
                f"{claim} did not reject {test['change']}")
        print(f"{claim} rejected the edit. {test['change']}", flush=True)


def run(lean, rows):
    types = declarations()
    tests = mutations(types)
    runner = harness()
    with TemporaryDirectory(prefix="lexfold-place-") as scratch:
        suite = runner.Suite(lean, Path(scratch))
        export(suite, runner, [PREFIX + claim for claim in types])
        suite.replay(rows)
        reject_weakenings(suite)
        reject_mutations(suite, tests, types)
