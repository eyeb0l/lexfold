"""Check the frozen arithmetic, or rebuild the Lean proofs and run all six checkers."""
from argparse import ArgumentParser
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import re
import shutil
import sys
from tempfile import TemporaryDirectory

from arithmetic import CUTOFF, HERE, report, require

FORMAL = HERE.parents[3] / "formal"
PROTOCOL = "f7684c3d644c88a17811bd80421ef208ee33b29df2de3f2c2921f6e9a5ce2f63"
MODULES = ("Switch", "Statements", "Trace")
CLAIMS = {
    "crossing": "The revised gain is the smaller distance to the ceiling on opposite sides and zero otherwise.",
    "strict_gain": "The revised base is at least the current base, strictly so exactly on opposite sides.",
    "current_bounds": "If current UK costs are within the total, the revised base lies between UK costs and 80% of that total.",
    "two_limits": "The difference is limited by the amount surviving Step 2 and the combined ceiling.",
    "reversal": "Give separate tests for a negative difference and a negative base.",
    "substitution": "A larger old measure can add at most the unused part of the combined ceiling.",
    "boundary": "Changing the start across the cut-off leaves the base unchanged exactly on equality or saturation.",
    "identification": "Give the necessary and sufficient conditions for four distinct signed answers.",
    "rate": "The exact 34% projection preserves equality and strict order on non-negative amounts.",
    "reversal_family": "At every positive integer scale the two comparisons can have opposite signs.",
    "company_b": "Project Company B for any possible old UK amount and recover the original formula.",
}
INVALID = ("1,1,1,1,1,1", "1,1,1,1,1\n", "1,01,1,1,1,1\n", "1,-1,1,1,1,1\n",
           "0,1,1,1,1,1\n", "1,1,2,1,1,1\n", "1,1,1,2,1,1\n", "1,1,1,1,1,2\n")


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
    return (HERE / (module + ".lean")).read_text(encoding="utf-8")


def inventory():
    for module in MODULES:
        text = source(module)
        require(not re.search(r"\b(sorry|admit|axiom|native_decide|unsafe|implemented_by)\b", text),
                "Proof shortcut in " + module)
        require(re.findall(r"^import .*", text, re.M) == ["import Init" if module == "Switch" else "import Switch"],
                "Unexpected import in " + module)
    code = source("Switch")
    require(f"if start < {CUTOFF.toordinal()} then before x else after x" in code, "Opt-in date")
    names = [(m[1], code.count("\n", 0, m.start()) + 1) for m in re.finditer(r"^theorem (\w+)\b", code, re.M)]
    locks = re.findall(r"^example :.*? := (\w+)$", source("Statements"), re.M | re.S)
    require([name for name, _ in names] == list(CLAIMS) == locks, "Proof and statement inventory")
    return [dict(id=n, line=line, meaning=CLAIMS[n]) for n, line in names]


def controls(suite, work):
    def change(module, name, before, after):
        text = source(module)
        require(text.count(before) == 1, "Mutation site in " + module)
        (work / (name + ".lean")).write_text(text.replace(before, after), encoding="utf-8")

    change("Switch", "Separate", "cap (x.oldWorld + x.newWorld) (q + x.newUK)",
           "cap x.oldWorld q + cap x.newWorld x.newUK")
    errors = suite.compile("Separate", expect_error=True)
    first, second = inventory()[:2]
    require(any(first["line"] <= m["pos"]["line"] < second["line"] and
                "omega could not prove" in m["data"] for m in errors), "Crossing survived separate caps")

    change("Switch", "Weaker", "theorem strict_gain (x", "theorem strict_gain (_extra : True) (x")
    require(not suite.compile("Weaker"), "Weaker theorem did not compile")
    change("Statements", "Challenge", "import Switch", "import Weaker")
    errors = suite.compile("Challenge", expect_error=True)
    require(len(errors) == 1 and errors[0]["data"].startswith("Type mismatch\n  strict_gain"),
            "Added premise escaped the independent statement")

    change("Trace", "Clipped", "step4Only x, selected x start", "step4Only x, max 0 (selected x start)")
    require(not suite.compile("Clipped"), "Clipping mutant did not compile")
    row = "739580,500,450,100,200,100\n"
    for module, expected in (("Trace", "-1000"), ("Clipped", "0")):
        value = suite.run(suite.lean, "--run", module + ".lean", stdin=row).stdout.split(",")[4]
        require(value == expected, "Unexpected signed base in " + module)
    for row in INVALID:
        result = suite.run(suite.lean, "--run", "Trace.lean", stdin=row, expect_error=True)
        require(not result.stdout and any(reason in result.stderr for reason in
                ("truncated row", "non-canonical number", "expected natural", "invalid row")),
                "Unexpected rejection of " + repr(row))
    print(f"Detected three changes and rejected {len(INVALID)} invalid rows", flush=True)


def replay(tools, lean, requests, answers):
    with TemporaryDirectory(prefix="lexfold-switch-") as tmp:
        work = Path(tmp)
        suite = tools.Suite(lean, work)
        for name in MODULES:
            shutil.copyfile(HERE / (name + ".lean"), work / (name + ".lean"))
            require(not suite.compile(name), "Unexpected diagnostics in " + name)
        actual = suite.run(suite.lean, "--run", "Trace.lean", stdin=requests).stdout
        require(actual == answers, "Lean and rational arithmetic disagree")
        print(f"Matched {len(answers.splitlines())} traces", flush=True)
        controls(suite, work)
        proof = work / "proof.ndjson"
        names = ["Lexfold.Switch." + name for name in CLAIMS]
        with proof.open("w", encoding="utf-8") as out:
            suite.run(suite.bin / "leanexport", "Switch", "--", *names, output=out)
        tools.inspect_export(proof, names)
        config = dict(use_stdin=False, export_file_path=str(proof), permitted_axioms=sorted(tools.AXIOMS),
                      unpermitted_axiom_hard_error=True, num_threads=2, nat_extension=True, string_extension=True)
        (work / "nanoda.json").write_text(json.dumps(config), encoding="utf-8")
        for checker, args in tools.CHECKERS.items():
            jobs = ["--jobs=1"] if checker in {"con-ron", "con-leche"} else []
            suite.run(suite.bin / checker, *jobs, *args)
            print(f"{checker} accepted all {len(names)} statements", flush=True)


def build(lean=None):
    files = ["../protocol.md", "cases.json", "arithmetic.py", "verify.py", "test_switch.py",
             "../../../../formal/verify.py", *(name + ".lean" for name in MODULES)]
    inputs = {name: sha256((HERE / name).read_bytes()).hexdigest() for name in files}
    require(inputs["../protocol.md"] == PROTOCOL, "Changed protocol")
    claims = inventory()
    summary, requests, answers = report()
    tools = shared()
    if lean:
        replay(tools, lean, requests, answers)
    return dict(arithmetic=summary, proof=dict(lean=tools.LEAN_VERSION, commit=tools.LEAN_COMMIT,
        checkers=list(tools.CHECKERS), axioms=sorted(tools.AXIOMS), claims=claims,
        controls=["Cap the periods separately.", "Give strict gain another premise.",
                  "Replace negative bases by zero."], invalid_rows=len(INVALID), inputs=inputs))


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
    require(text == out.read_text(encoding="utf-8"), "Changed evidence, proof or comparison")
    print("Switch model checked", "with Lean" if args.lean else "offline (Lean not run)")
