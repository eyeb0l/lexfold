"""Publish explicit types and run the same proof-export checkers as the first study."""

import json
import re
import shutil
import sys
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
FORMAL = HERE.parents[1] / "formal"
PREFIX = "Lexfold.Clocks."
INVALID = (
    "\n",
    "X,1,1111111111\n",
    "S,01,1111111111,post,0,1\n",
    "S,1,1111,post,0,1\n",
    "S,1,1111111112,post,0,1\n",
    "S,1,1111111111,post,86400,1\n",
    "S,1,1111111111,post,-1,1\n",
    "S,1,1111111111,post,0,0\n",
    "S,1,1111111111,fax,0,2\n",
    "S,1,1111111111,other,0,1\n",
    "S,1,1111111111,post,0,1,2\n",
    "S,1,0000000000,post,0,1\n",
    "S,1,1111111111,post,0,1",
    "R,1," + "1" * 79 + "\n",
    "R,1," + "1" * 42 + "0" * 38 + "\n",
)
WEAKEN = {
    "Service.restatement": (
        "(m : Method) (d sec sent : Nat) :",
        "(m : Method) (d sec sent : Nat) (_sameDate : sent = d) :",
    ),
    "Review.elapsedGap": (
        "(t a : Nat) :\n    elapsedTest",
        "(t a : Nat) (_open : days a = true) :\n    elapsedTest",
    ),
}


def require(test, message):
    if not test:
        raise ValueError(message)


def tools():
    sys.path.insert(0, str(FORMAL))
    try:
        spec = spec_from_file_location("clock_suite", FORMAL / "verify.py")
        module = module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.pop(0)


def declarations():
    claims = (HERE / "Claims.lean").read_text(encoding="utf-8")
    locks = (HERE / "Locks.lean").read_text(encoding="utf-8")
    types = re.findall(
        r"^example : (.*?) := (\w+)\n#print axioms Lexfold\.Clocks\.(\S+)$",
        locks,
        re.DOTALL | re.MULTILINE,
    )
    starts = list(re.finditer(r"^theorem (\w+) .*? := by$", claims, re.MULTILINE | re.DOTALL))
    require(
        len(types) == len(starts) == locks.count("#print axioms ") == 9,
        "Check every declaration and lock",
    )
    result = {}
    for (prop, called, name), start in zip(types, starts, strict=True):
        require(
            start[1] == called == name.split(".")[-1] and name not in result,
            f"Axiom report or statement lock mismatch for {name}",
        )
        low = claims.count("\n", 0, start.start()) + 1
        high = claims.count("\n", 0, claims.index("\n\n", start.end())) + 1
        result[name] = {"line": low, "end": high, "lean": " ".join(prop.split()), "prop": prop}
    return result


def witness(suite, tests, side, types):
    lines = ["import Witnesses", "open Lexfold.Clocks", "set_option maxRecDepth 5000"]
    for test in tests:
        name = test["claim"]
        lines += [
            "section",
            "open " + name.split(".")[0],
            f"example : {test['term']} = {test[side]} := by decide",
        ]
        if side == "after":
            lines += [
                f"example : ¬ ({types[name]['prop']}) := by",
                "  intro h",
                f"  have conflict := h {test['args']}",
                "  clear h",
                "  revert conflict",
                "  decide",
            ]
        lines += ["end"]
    (suite.scratch / "Negative.lean").write_text("\n".join(lines) + "\n", encoding="utf-8")
    for module in ("Witnesses", "Negative"):
        require(not suite.compile(module), f"Unexpected diagnostics in {module}")


def mutation_checks(suite, types, tests):
    original = (HERE / "Rules.lean").read_text(encoding="utf-8")
    target = suite.scratch / "Rules.lean"
    witness(suite, tests, "before", types)
    for test in tests:
        name = test["claim"]
        require(
            original.count(test["old"]) == 1 and test["old"] != test["new"],
            f"Check mutation target for {name}",
        )
        target.write_text(original.replace(test["old"], test["new"]), encoding="utf-8")
        require(not suite.compile("Rules"), "Mutation did not compile cleanly")
        witness(suite, [test], "after", types)
        errors = suite.compile("Claims", expect_error=True)
        require(
            any(
                m["severity"] == "error"
                and m["fileName"].endswith("Claims.lean")
                and types[name]["line"] <= m["pos"]["line"] <= types[name]["end"]
                for m in errors
            ),
            f"The proof of {name} should reject {test['change']}",
        )
        print("Rejected by " + name + " — " + test["change"], flush=True)


def lock_checks(suite):
    claims = (HERE / "Claims.lean").read_text(encoding="utf-8")
    target = suite.scratch / "Claims.lean"
    for name, (old, new) in WEAKEN.items():
        require(claims.count(old) == 1, f"Ambiguous weakening for {name}")
        target.write_text(claims.replace(old, new), encoding="utf-8")
        require(not suite.compile("Claims"), f"Weakening of {name} should still hold")
        errors = suite.compile("Locks", expect_error=True)
        require(
            any(m["severity"] == "error" and name.split(".")[-1] in m["data"] for m in errors),
            f"The statement lock should reject a weaker {name}",
        )
        print("Rejected a weaker " + name, flush=True)
    target.write_text(claims, encoding="utf-8")


def replay(suite, rows):
    require(not suite.compile("Replay"), "Unexpected replay diagnostics")
    command = (suite.lean, "--run", "Replay.lean")
    run = suite.run(*command, stdin="".join(request + "\n" for request, _ in rows))
    for (request, expected), actual in zip(rows, run.stdout.splitlines(), strict=True):
        require(
            actual == expected,
            f"Lean replay mismatch for {request}, got {actual}, expected {expected}",
        )
    for row in INVALID:
        rejected = suite.run(*command, stdin=row, expect_error=True)
        require(
            not rejected.stdout and "uncaught exception" in rejected.stderr,
            f"Bad malformed-input response for {row!r}",
        )
    print(f"{len(rows):,} rows matched. {len(INVALID)} malformed rows rejected.", flush=True)


def run(lean, rows):
    types = declarations()
    tests = json.loads((HERE / "mutations.json").read_bytes())
    runner = tools()
    with TemporaryDirectory(prefix="lexfold-clocks-") as name:
        work = Path(name)
        suite = runner.Suite(lean, work)
        for source in HERE.glob("*.lean"):
            shutil.copyfile(source, work / source.name)
        require(
            (HERE / "lean-toolchain").read_bytes() == (work / "lean-toolchain").read_bytes(),
            "Lean toolchain drift",
        )
        suite.proofs([PREFIX + name for name in types])
        if rows:
            replay(suite, rows)
        lock_checks(suite)
        mutation_checks(suite, types, tests)
