"""Check the fixed projections, or compare them with the Lean proof and replay."""
from argparse import ArgumentParser
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import re
import shutil
import sys
from tempfile import TemporaryDirectory

from compare import HERE, report, require

FORMAL = HERE.parents[4] / "formal"
PROTOCOL = "81c3ab971162626d08becb3ac5949e926b3b59bdc5b5781ac4919659b88fca7c"
MODULES = {"Switch": "../../model/Switch.lean", "Inputs": "Inputs.lean",
           "Statements": "Statements.lean", "Trace": "Trace.lean"}
CLAIMS = {
    "calculation": "Recover both earlier calculations using the selected totals and the revised Step 2 sum.",
    "sufficient": "The old answer is fixed. Revised answers agree exactly on equal sums or a binding common cap.",
    "european": "Find all possible old European amounts in whole pennies.",
    "allocation": "Find all possible UK allocations before the optional restriction.",
    "choices": "Characterise all histories matching the selected observations.",
    "sums": "Every whole-penny sum in the calculated interval has a witness, and none outside does.",
    "sharp": "Both Step 4 endpoints are attained and bound all compatible results.",
    "width": "Give the exact difference between those endpoints.",
    "identified": "A result is unique exactly for a single sum or a cap binding at the least sum.",
    "possible": "Test an arbitrary candidate for both the range and the exact money scale.",
    "old_answer": "The original UK-only answer can occur under the revision exactly when within the bounds.",
    "uncapped": "With current UK known, strictly below the earlier cap the old European amount is fixed.",
    "at_cap": "With current UK known, simplify the width at the old cap when the cap is a whole penny.",
    "split_uk": "With old European known, compute both limits as current UK varies in each domain.",
    "paired": "Two pairs give the same selected inputs and different revised bases even in the narrower domain.",
}
INVALID = ("0,1,0,10,9,6,10,6", "0,1,0,10,9,6,10\n", "2,1,0,10,9,6,10,6\n",
           "0,1,0,10,09,6,10,6\n", "0,1,0,10,-1,6,10,6\n", "0,1,1,10,5,6,10,6\n",
           "0,1,0,10,11,6,10,6\n", "0,1,0,10,9,6,10,11\n")


def shared():
    sys.path.insert(0, str(FORMAL))
    try:
        spec = spec_from_file_location("formal_verifier", FORMAL / "verify.py")
        module = module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.pop(0)


def source(module):
    return (HERE / MODULES[module]).read_text(encoding="utf-8")


def inventory():
    for name, dependency in (("Switch", "Init"), ("Inputs", "Switch"),
                             ("Statements", "Inputs"), ("Trace", "Inputs")):
        text = source(name)
        require(not re.search(r"\b(sorry|admit|axiom|native_decide|unsafe|implemented_by)\b", text),
                "Proof shortcut in " + name)
        require(re.findall(r"^import .*", text, re.M) == ["import " + dependency], "Import in " + name)
    code = source("Inputs")
    names = [(m[1], code.count("\n", 0, m.start()) + 1) for m in re.finditer(r"^theorem (\w+)\b", code, re.M)]
    locks = re.findall(r"^example :.*? := (\w+)$", source("Statements"), re.M | re.S)
    require([name for name, _ in names] == list(CLAIMS) == locks, "Proof and statement inventory")
    return [dict(id=n, line=line, meaning=CLAIMS[n]) for n, line in names]


def controls(suite, work):
    def change(module, name, before, after):
        text = source(module)
        require(text.count(before) == 1, "Mutation site in " + module)
        (work / (name + ".lean")).write_text(text.replace(before, after), encoding="utf-8")

    change("Inputs", "Truncated", "then x.oldWorld else recovered x", "then recovered x else recovered x")
    errors = suite.compile("Truncated", expect_error=True)
    lines = {claim["id"]: claim["line"] for claim in inventory()}
    require(any(lines["european"] <= m["pos"]["line"] < lines["allocation"] and
                "omega could not prove" in m["data"] for m in errors), "Old cap no longer hides R")

    change("Inputs", "Weaker", "theorem old_answer (p", "theorem old_answer (_extra : True) (p")
    require(not suite.compile("Weaker"), "Weaker proof did not compile")
    change("Statements", "Challenge", "import Inputs", "import Weaker")
    errors = suite.compile("Challenge", expect_error=True)
    require(len(errors) == 1 and errors[0]["data"].startswith("Type mismatch\n  old_answer"),
            "Extra premise escaped the independent type")

    change("Trace", "Swapped", "a == 1,b == 1", "b == 1,a == 1")
    require(not suite.compile("Swapped"), "Replay mutation failed to compile")
    row = "0,1,0,10,9,6,10,6\n"
    for module, expected in (("Trace", "40,20,35,14,16,30,40"), ("Swapped", "40,20,35,11,19,15,40")):
        observed = suite.run(suite.lean, "--run", module + ".lean", stdin=row).stdout
        require(observed == expected + "\n", "Unexpected input substitution in " + module)
    for row in INVALID:
        result = suite.run(suite.lean, "--run", "Trace.lean", stdin=row, expect_error=True)
        require(not result.stdout and any(reason in result.stderr for reason in
                ("truncated row", "non-canonical number", "expected natural", "invalid row")),
                "Unexpected rejection of " + repr(row))
    print(f"Detected three mutations and rejected {len(INVALID)} invalid rows", flush=True)


def replay(tools, lean, requests, answers):
    with TemporaryDirectory(prefix="lexfold-inputs-") as tmp:
        work = Path(tmp)
        suite = tools.Suite(lean, work)
        for name, path in MODULES.items():
            shutil.copyfile(HERE / path, work / (name + ".lean"))
            require(not suite.compile(name), "Unexpected diagnostics in " + name)
        actual = suite.run(suite.lean, "--run", "Trace.lean", stdin=requests).stdout
        require(actual == answers, "Lean and independent groups disagree")
        print(f"Matched {len(answers.splitlines())} traces", flush=True)
        controls(suite, work)
        proof = work / "proof.ndjson"
        names = ["Lexfold.Inputs." + name for name in CLAIMS]
        with proof.open("w", encoding="utf-8") as out:
            suite.run(suite.bin / "leanexport", "Inputs", "--", *names, output=out)
        tools.inspect_export(proof, names)
        config = dict(use_stdin=False, export_file_path=str(proof), permitted_axioms=sorted(tools.AXIOMS),
                      unpermitted_axiom_hard_error=True, num_threads=2, nat_extension=True, string_extension=True)
        (work / "nanoda.json").write_text(json.dumps(config), encoding="utf-8")
        for checker, args in tools.CHECKERS.items():
            jobs = ["--jobs=1"] if checker in {"con-ron", "con-leche"} else []
            suite.run(suite.bin / checker, *jobs, *args)
            print(f"{checker} accepted all {len(names)} statements", flush=True)


def build(lean=None):
    files = ["../protocol.md", "../description.json.gz", "cases.json", "compare.py", "verify.py", "test_inputs.py",
             "../../model/arithmetic.py", "../../model/results.json", "../../../../../formal/verify.py",
             *MODULES.values()]
    inputs = {name: sha256((HERE / name).read_bytes()).hexdigest() for name in files}
    require(inputs["../protocol.md"] == PROTOCOL, "Changed protocol")
    earlier = json.loads((HERE / "../../model/results.json").read_text(encoding="utf-8"))["proof"]["inputs"]
    for name in ("Switch.lean", "arithmetic.py"):
        require(earlier[name] == inputs["../../model/" + name], "Changed earlier definition in " + name)
    claims = inventory()
    summary, requests, answers = report()
    tools = shared()
    if lean:
        replay(tools, lean, requests, answers)
    return dict(comparison=summary, proof=dict(lean=tools.LEAN_VERSION, commit=tools.LEAN_COMMIT,
        checkers=list(tools.CHECKERS), axioms=sorted(tools.AXIOMS), claims=claims,
        controls=["Treat E at the cap as conclusive.", "Weaken the UK-only answer claim.",
                  "Swap the two extra inputs."], invalid_rows=len(INVALID), inputs=inputs))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--offline", action="store_true", help="Check the register without running Lean (default)")
    mode.add_argument("--lean", help="Path to the pinned Lean executable")
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    if args.record and not args.lean:
        parser.error("Recording requires --lean")
    text = json.dumps(build(args.lean), ensure_ascii=False, indent=2) + "\n"
    out = HERE / "results.json"
    if args.record:
        out.write_text(text, encoding="utf-8")
    require(text == out.read_text(encoding="utf-8"), "Changed proof or projection comparison")
    print("Input study checked", "with Lean" if args.lean else "offline (Lean not run)")
