"""Check the frozen ledger, optionally exporting the proofs to the pinned checkers."""
from argparse import ArgumentParser
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import re
import shutil
import sys
from tempfile import TemporaryDirectory

from ledger import HERE, report, require

FORMAL = HERE.parents[4] / "formal"
PLAN = "cbe6a4983a48a2cab0a94fc7fde458c952cb243df829f33eab61d85989603eb1"
MODULES = {"Switch": "../../model/Switch.lean", "Carry": "Carry.lean",
           "Statements": "Statements.lean", "Trace": "Trace.lean"}
CLAIMS = {
    "reconcile": "Any intermediate claim pattern yields the final cap less the opening deduction.",
    "lost_opening": "Losing the opening deduction when AP2 is unclaimed adds E once.",
    "no_excess": "This extra amount vanishes exactly for an AP2 claim or a zero E.",
    "previous_period": "Deducting every previous entitlement loses the increases on skipped periods.",
    "increasing": "Cumulative Step 3 cannot fall under the fixed cost assumptions.",
    "skipped_steps": "The shortfall is non-negative and zero only if each skipped increase is zero.",
    "link": "Connect the revised two-period switch to both paths through the next claim.",
    "loss": "Dropping the old costs reduces AP3 by E plus the exact gain from pooling.",
    "restart_bounds": "The loss is between the old limits and exceeds E precisely at a strict crossing.",
    "upper_edge": "Characterise equality at the larger old limit.",
    "positive_pair": "Both outcomes can be strictly positive. Test exactly when.",
    "omit_both": "After a skipped AP2, dropping both costs and offset loses exactly at a crossing.",
}
INVALID = ("1,1,1,1,1,1", "0,1,1\n", "2,1,1,1,1,1\n", "1,1,1,1,1,0\n", "2,1,1,1,1,2,1,1,1\n",
           "1,1,2,1,1,1\n", "1,1,1,1,2,1\n", "1,1,1,-1,1,1\n", "1,1,1,01,1,1\n")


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
    for name, dependency in (("Switch", "Init"), ("Carry", "Switch"),
                             ("Statements", "Carry"), ("Trace", "Carry")):
        text = source(name)
        require(not re.search(r"\b(sorry|admit|axiom|native_decide|unsafe|implemented_by)\b", text),
                "Proof shortcut in " + name)
        require(re.findall(r"^import .*", text, re.M) == ["import " + dependency], "Import in " + name)
    code = source("Carry")
    names = [(m[1], code.count("\n", 0, m.start()) + 1) for m in re.finditer(r"^theorem (\w+)\b", code, re.M)]
    locks = re.findall(r"^example :.*? := (\w+)$", source("Statements"), re.M | re.S)
    require([name for name, _ in names] == list(CLAIMS) == locks, "Proof and statement inventory")
    return [dict(id=n, line=line, meaning=CLAIMS[n]) for n, line in names]


def controls(suite, work):
    def mutate(src, name, before, after):
        require(src.count(before) == 1, "Mutation site in " + name)
        updated = src.replace(before, after)
        (work / (name + ".lean")).write_text(updated, encoding="utf-8")
        return updated

    # Keep each amount unchanged. Change only the choice of previous period.
    changed = mutate(source("Carry"), "WrongPrior", "else claims y endCost previous ps",
                     "else claims y endCost (total y) ps")
    errors = suite.compile("WrongPrior", expect_error=True)
    lines = {claim["id"]: claim["line"] for claim in inventory()}
    require(any(lines["reconcile"] <= m["pos"]["line"] < lines["lost_opening"] and
                "omega could not prove" in m["data"] for m in errors), "Broken ledger escaped reconciliation")
    witness = changed[:changed.index("theorem reconcile")] + """
example : claims ⟨100,90⟩ ⟨100,95⟩ 400 [⟨⟨100,60⟩,false⟩] ≠
    lastTotal ⟨100,90⟩ ⟨100,95⟩ [⟨100,60⟩] - 400 := by decide
end Lexfold.Carry
"""
    (work / "Counter.lean").write_text(witness, encoding="utf-8")
    require(not suite.compile("Counter"), "No witness for wrong prior period")

    mutate(source("Carry"), "Weaker", "theorem omit_both (o", "theorem omit_both (_extra : True) (o")
    require(not suite.compile("Weaker"), "Weaker proof failed")
    mutate(source("Statements"), "Challenge", "import Carry", "import Weaker")
    errors = suite.compile("Challenge", expect_error=True)
    require(len(errors) == 1 and errors[0]["data"].startswith("Type mismatch\n  omit_both"),
            "Weakened premise escaped the type check")

    mutate(source("Trace"), "Swapped", "claimed == 1", "claimed == 0")
    require(not suite.compile("Swapped"), "Replay mutation failed")
    row = "2,100,90,100,60,0,100,95,1\n"
    for name, expected in (("Trace", "400,1200,800,1200,450,350,750,450,25,775"),
                           ("Swapped", "400,1200,800,800,800,0,750,450,25,775")):
        observed = suite.run(suite.lean, "--run", name + ".lean", stdin=row).stdout
        require(observed == expected + "\n", "Claim flag check in " + name)
    for row in INVALID:
        result = suite.run(suite.lean, "--run", "Trace.lean", stdin=row, expect_error=True)
        require(not result.stdout and any(reason in result.stderr for reason in
                ("truncated row", "non-canonical number", "expected natural", "invalid row")),
                "Unexpected rejection of " + repr(row))
    print(f"Detected three changes and rejected {len(INVALID)} invalid rows", flush=True)


def replay(tools, lean, requests, answers):
    with TemporaryDirectory(prefix="lexfold-carry-") as tmp:
        work = Path(tmp)
        suite = tools.Suite(lean, work)
        suite.env.update(LEAN_NUM_THREADS="2", RAYON_NUM_THREADS="2")
        for name, path in MODULES.items():
            shutil.copyfile(HERE / path, work / (name + ".lean"))
            require(not suite.compile(name), "Unexpected diagnostics in " + name)
        actual = suite.run(suite.lean, "--run", "Trace.lean", stdin=requests).stdout
        require(actual == answers, "Lean disagrees with the independent ledger")
        print(f"Matched {len(answers.splitlines())} traces", flush=True)
        controls(suite, work)
        proof = work / "proof.ndjson"
        names = ["Lexfold.Carry." + name for name in CLAIMS]
        with proof.open("w", encoding="utf-8") as out:
            suite.run(suite.bin / "leanexport", "Carry", "--", *names, output=out)
        tools.inspect_export(proof, names)
        config = dict(use_stdin=False, export_file_path=str(proof), permitted_axioms=sorted(tools.AXIOMS),
                      unpermitted_axiom_hard_error=True, num_threads=2, nat_extension=True, string_extension=True)
        (work / "nanoda.json").write_text(json.dumps(config), encoding="utf-8")
        for checker, args in tools.CHECKERS.items():
            jobs = ["--jobs=1"] if checker in {"con-ron", "con-leche"} else []
            suite.run(suite.bin / checker, *jobs, *args)
            print(f"{checker} accepted all {len(names)} statements", flush=True)


def build(lean=None):
    files = ["../test-plan.md", "../results.json", "../../model/cases.json", "../../model/results.json",
             "ledger.py", "verify.py", "test_carry.py", "../../../../../formal/verify.py", *MODULES.values()]
    inputs = {name: sha256((HERE / name).read_bytes()).hexdigest() for name in files}
    require(inputs["../test-plan.md"] == PLAN, "Changed test plan")
    earlier = json.loads((HERE / "../../model/results.json").read_text(encoding="utf-8"))["proof"]["inputs"]
    for name in ("Switch.lean", "cases.json"):
        require(earlier[name] == inputs["../../model/" + name], "Changed input " + name)
    claims = inventory()
    summary, requests, answers = report()
    tools = shared()
    if lean:
        replay(tools, lean, requests, answers)
    return dict(comparison=summary, proof=dict(lean=tools.LEAN_VERSION, commit=tools.LEAN_COMMIT,
        checkers=list(tools.CHECKERS), axioms=sorted(tools.AXIOMS), claims=claims,
        controls=["Substitute the immediately preceding period.", "Add a premise to the missed AP2 statement.",
                  "Reverse the intermediate claim flag."], invalid_rows=len(INVALID), inputs=inputs))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--offline", action="store_true", help="Check the register without executing Lean (default)")
    mode.add_argument("--lean", help="Path to the pinned Lean executable")
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    if args.record and not args.lean:
        parser.error("Recording requires --lean")
    text = json.dumps(build(args.lean), ensure_ascii=False, indent=2) + "\n"
    out = HERE / "results.json"
    if args.record:
        out.write_text(text, encoding="utf-8")
    require(text == out.read_text(encoding="utf-8"), "Changed proof or ledger comparison")
    print("Carry study checked", "with Lean" if args.lean else "offline (Lean not run)")
