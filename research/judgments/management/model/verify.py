"""Check the independent statutory counts, then optionally replay the Lean study."""
from argparse import ArgumentParser
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from math import comb
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import re
import shutil
import sys

HERE = Path(__file__).resolve().parent
PROFILE = HERE.parents[2] / "formal"
sys.path.insert(0, str(HERE.parent / "independent"))
try:
    from eligibility import counts
finally:
    sys.path.pop(0)


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def suite_tools():
    sys.path.insert(0, str(PROFILE))
    try:
        spec = spec_from_file_location("formal_suite", PROFILE / "verify.py")
        module = module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.pop(0)


def text(name):
    return (HERE / (name + ".lean")).read_text(encoding="utf-8")


def grid():
    changes = []
    lines = []
    eligible = 0
    for f in range(61):
        minimum = max(2, (f + 1) // 2)
        for q in range(f + 1):
            for m in range(q + 1):
                values = counts(f, q, m)
                actual = values["membership"]
                short = (m == 2 if q == 2 else m >= (q + 1) // 2)
                two = (m == 2 if f == 2 else m >= (f + 1) // 2)
                if values["premises"]:
                    eligible += 1
                    require(actual == values["enough"] == two == (m >= minimum), "Original count")
                    if short != actual:
                        require(short and not actual, "Unexpected direction")
                        changes.append((f, q, m))
                row = (f, q, m, values["premises"], actual, values["enough"], short, two, minimum)
                lines.append("|".join(map(str, row)).lower())
    require(len(lines) == comb(63, 3), "Incomplete count grid")
    require([x for x in changes if x[0] <= 5] == [(5, 4, 2)], "First example")
    return dict(triples=len(lines), eligible=eligible, different=len(changes)), "\n".join(lines) + "\n"


def challenges(suite, base):
    model, locks = text("Membership"), text("Statements")
    target = "(small : f ≤ 5)"
    require(model.count(target) == 1, "Missing challenge site")
    weaker = model.replace(target, "(small : f ≤ 4)")
    # An extra assumption can leave a true claim while excluding its only example.
    (base / "Restricted.lean").write_text(weaker)
    (base / "Check.lean").write_text(locks.replace("import Membership", "import Restricted"))
    require(not suite.compile("Restricted"), "The restricted statement should still hold")
    errors = suite.compile("Check", expect_error=True)
    require(len(errors) == 1 and "first_case" in errors[0]["data"]
            and "type mismatch" in errors[0]["data"].lower(), "Unexpected weakening result")
    witness = """import Membership
open Lexfold.Membership
example : ¬ (∀ f q m, premises f q → m ≤ q → q ≤ f → shorthand q m → membership f q m) := by
  intro accepted
  have := accepted 5 4 2 (by decide) (by decide) (by decide) (by decide)
  exact (by decide : ¬ membership 5 4 2) this

example : ¬ (∀ f q m, q ≤ f → m ≤ q → membership f q m → enough f m) := by
  intro accepted
  have := accepted 5 2 2 (by decide) (by decide) (by decide)
  exact (by decide : ¬ enough 5 2) this
"""
    (base / "Counterexamples.lean").write_text(witness)
    require(not suite.compile("Counterexamples"), "False alternatives require witnesses")


def replay(tools, lean, names, transcript):
    with TemporaryDirectory(prefix="lexfold-membership-") as tmp:
        base = Path(tmp)
        suite = tools.Suite(lean, base)
        for module in ["Membership", "Statements", "Trace"]:
            shutil.copyfile(HERE / (module + ".lean"), base / (module + ".lean"))
            require(not suite.compile(module), "Unexpected diagnostics in " + module)
        require(suite.run(suite.lean, "--run", "Trace.lean").stdout == transcript,
                "Lean and the independent comparison disagree")
        challenges(suite, base)
        export = base / "proof.ndjson"
        with export.open("w", encoding="utf-8") as output:
            suite.run(suite.bin / "leanexport", "Membership", "--", *names, output=output)
        tools.inspect_export(export, names)
        config = dict(use_stdin=False, export_file_path=str(export), permitted_axioms=sorted(tools.AXIOMS),
                      unpermitted_axiom_hard_error=True, num_threads=2, nat_extension=True, string_extension=True)
        (base / "nanoda.json").write_text(json.dumps(config))
        for checker, args in tools.CHECKERS.items():
            jobs = ["--jobs=1"] if checker in {"con-ron", "con-leche"} else []
            suite.run(suite.bin / checker, *jobs, *args)
            print(f"{checker} accepted {len(names)} results", flush=True)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--lean")
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    if args.record and not args.lean:
        parser.error("New records require proof replay")
    tools = suite_tools()
    labels = json.loads((HERE / "descriptions.json").read_text())
    names = re.findall(r"^theorem (\w+) ", text("Membership"), re.M)
    require(names == re.findall(r"^example : .*? := (\w+)$", text("Statements"), re.M | re.S),
            "Proof and statement inventories differ")
    require(list(labels) == ["Lexfold.Membership." + n for n in names], "Missing or reordered labels")
    for module in ("Membership", "Statements", "Trace"):
        require(not re.search(r"\b(sorry|admit|axiom|native_decide|unsafe|implemented_by)\b", text(module)),
                "Unexpected proof assumption")
    stats, trace = grid()
    if args.lean:
        replay(tools, args.lean, list(labels), trace)
    files = ("Membership.lean", "Statements.lean", "Trace.lean", "verify.py", "descriptions.json",
             "../independent/eligibility.py", "../evidence/manifest.json", "../../../formal/verify.py")
    record = dict(counts=stats, claims=list(labels), checkers=list(tools.CHECKERS),
                  lean=tools.LEAN_VERSION, commit=tools.LEAN_COMMIT, axioms=sorted(tools.AXIOMS),
                  trace_sha256=sha256(trace.encode()).hexdigest(),
                  inputs={key: sha256((HERE / key).read_bytes()).hexdigest() for key in files})
    result = json.dumps(record, ensure_ascii=False, indent=2) + "\n"
    path = HERE / "results.json"
    if args.record:
        path.write_text(result, encoding="utf-8")
    require(result == path.read_text(encoding="utf-8"), "Check the previous proof record")
    print("Full replay" if args.lean else "Offline record only", stats)


if __name__ == "__main__":
    main()
