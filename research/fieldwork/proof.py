"""Check the missing-work proof with the repository's pinned Lean suite."""
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

from study import classify, require

HERE = Path(__file__).resolve().parent
MODULES = ("Envelope", "CheckEnvelope", "Trace")
CLAIMS = ("one", "counts", "sharp", "unavailable", "unretained")


def tools():
    folder = HERE.parent / "formal"
    sys.path.insert(0, str(folder))
    try:
        spec = spec_from_file_location("formal_verifier", folder / "verify.py")
        module = module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.pop(0)


def source(name):
    return (HERE / (name + ".lean")).read_text(encoding="utf-8")


def inventory():
    require(tuple(re.findall(r"^theorem (\w+)", source("Envelope"), re.M)) == CLAIMS,
            "Proof inventory changed")
    require(tuple(re.findall(r"^example :.*? := (\w+)$", source("CheckEnvelope"), re.M | re.S)) == CLAIMS,
            "Statement inventory changed")
    for name in MODULES:
        text = source(name)
        require(not re.search(r"\b(sorry|admit|axiom|native_decide|unsafe|implemented_by)\b", text),
                "Unexpected assumption or implementation")
        expected = "Init" if name == "Envelope" else "Envelope"
        require(re.findall(r"^import (.*)$", text, re.M) == [expected], "Check imports")


def controls(suite, work):
    text = source("Envelope")
    fragment = "if .O ∈ r ∧ .M ∉ r"
    require(text.count(fragment) == 1, "Missing mutation target")
    # Double-counting a reader with both M and O must invalidate the first theorem.
    (work / "OverlapError.lean").write_text(text.replace(fragment, "if .O ∈ r"))
    errors = suite.compile("OverlapError", expect_error=True)
    start = text[:text.index("theorem one")].count("\n") + 1
    stop = text[:text.index("def certain")].count("\n") + 1
    require(any(e["severity"] == "error" and start <= e["pos"]["line"] < stop and
                "omega" in e["data"] for e in errors), "Missed double counting")
    # A true, weaker statement about equal sized groups must fail the original type check.
    (work / "Restricted.lean").write_text(text.replace("theorem sharp (c s : Group) :",
                                                      "theorem sharp (c s : Group) (_same : c.length = s.length) :"))
    (work / "CheckRestricted.lean").write_text(source("CheckEnvelope").replace("import Envelope",
                                                                             "import Restricted"))
    require(not suite.compile("Restricted"), "Weakened theorem did not compile")
    errors = suite.compile("CheckRestricted", expect_error=True)
    require(len(errors) == 1 and "sharp" in errors[0]["data"] and "type mismatch" in errors[0]["data"].lower(),
            "Missed equal-size restriction")


def replay(lean):
    inventory()
    shared = tools()
    with TemporaryDirectory(prefix="lexfold-pilot-") as tmp:
        work = Path(tmp)
        suite = shared.Suite(lean, work)
        for name in MODULES:
            (work / (name + ".lean")).write_text(source(name), encoding="utf-8")
            require(not suite.compile(name), f"Unexpected diagnostics in {name}")
        trace = suite.run(suite.lean, "--run", "Trace.lean").stdout.splitlines()
        expected = []
        for marks in product("MUOC", repeat=6):
            m, o = classify(marks)
            expected.append(f"{''.join(marks)} {int(m)} {int(o)}")
        require(trace == expected, "Reader classification differs")
        controls(suite, work)
        print("4,096 classification rows agree. Double counting and weaker statement rejected.", flush=True)
        proof = work / "proof.ndjson"
        names = ["Lexfold.Pilot." + k for k in CLAIMS]
        with proof.open("w") as out:
            suite.run(suite.bin / "leanexport", "Envelope", "--", *names, output=out)
        shared.inspect_export(proof, names)
        config = dict(use_stdin=False, export_file_path=str(proof), permitted_axioms=sorted(shared.AXIOMS),
                      unpermitted_axiom_hard_error=True, num_threads=2, nat_extension=True, string_extension=True)
        (work / "nanoda.json").write_text(json.dumps(config))
        for checker, params in shared.CHECKERS.items():
            jobs = ["--jobs=1"] if checker in {"con-ron", "con-leche"} else []
            suite.run(suite.bin / checker, *jobs, *params)
            print(f"{checker} accepted the {len(names)} statements", flush=True)
