"""Rebuild the comparison offline. With --lean also check, challenge and export the proofs."""
from __future__ import annotations

from argparse import ArgumentParser
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import re
import shutil
import sys
from tempfile import TemporaryDirectory

from dates import reference, require

HERE = Path(__file__).resolve().parent
MODULES = ("Contribution", "Statements", "Trace")
PREFIX = "Lexfold.Contribution."
FILES = (*(m + ".lean" for m in MODULES), "descriptions.json", "dates.py", "verify.py",
         "test_contribution.py", "../../../../formal/verify.py")
CONTROLS = {
    "premise": "Requiring an admission leaves a true but weaker theorem. The separate statement rejects it.",
    "swapped": "Swapping days 3 and 7 in the admitted example preserves the judicial date but changes three other entries.",
    "payment": "An agreement-only replacement for the judicial reading fails the no-date test on payment alone.",
    "tie": "Requiring an agreement strictly before payment fails the shortcut test on a same-day pair.",
}


def shared():
    path = HERE.parents[3] / "formal"
    sys.path.insert(0, str(path))
    try:
        spec = spec_from_file_location("formal_verifier", path / "verify.py")
        module = module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.pop(0)


def source(name):
    return (HERE / (name + ".lean")).read_text(encoding="utf-8")


def distinct(pairs):
    items = dict(pairs)
    require(len(items) == len(pairs), "Duplicate claim")
    return items


def statements():
    text = source("Statements")
    locks = re.findall(r"^example : (.*?) := (\w+)$", text, re.M | re.S)
    require(locks and len(locks) == text.count("example "), "Check the statement assignments")
    return distinct([(name, prop) for prop, name in locks])


def claims():
    for name in MODULES:
        text = source(name)
        expected = "Init" if name == "Contribution" else "Contribution"
        require(re.findall(r"^import (.*)$", text, re.M) == [expected], "Unexpected dependency in " + name)
        require(not re.search(r"\b(sorry|admit|axiom|native_decide|unsafe|implemented_by)\b", text),
                "Review proof assumptions in " + name)
    descriptions = json.loads((HERE / "descriptions.json").read_text(encoding="utf-8"), object_pairs_hook=distinct)
    model = source("Contribution")
    require(re.findall(r"^namespace (.*)$", model, re.M) == [PREFIX[:-1]], "Unexpected namespace")
    proofs = []
    for m in re.finditer(r"^theorem (\w+)\b", model, re.M):
        name = PREFIX + m[1]
        proofs.append(dict(name=name, file="Contribution.lean", line=model.count("\n", 0, m.start()) + 1,
                           meaning=descriptions[name]))
    require([p["name"] for p in proofs] == list(descriptions) == [PREFIX + n for n in statements()],
            "Match each theorem to its independent statement and description")
    return proofs


def change(text, old, new):
    require(text.count(old) == 1 and old != new, "Check control site " + old)
    return text.replace(old, new)


def alternatives():
    text = source("Contribution")
    theorem = "theorem original_shortcut (admission : Bool) (xs : List Event)"
    restricted = change(text, theorem, theorem + " (_accepted : admission = true)")
    swapped = change(source("Trace"), '("admitted", true, [.agreement 3, .payment 7])',
                     '("admitted", true, [.agreement 7, .payment 3])')

    # Prove explicit negations. A failed tactic alone would not refute a changed rule.
    locks = statements()
    definition, = re.findall(r"^def judicial .+$", text, re.M)
    variant = change(definition, "agreements xs ++ payments xs", "agreements xs")
    variant = change(variant, "def judicial ", "def byAgreement ")
    missing = change(locks["no_date"], "judicial xs", "byAgreement xs")
    strict = change(locks["agreement_shortcut"], "a ≤ p", "a < p")
    witnesses = f"""import Contribution
open Lexfold.Contribution

{variant}

example : judicial [.payment 3] = some 3 ∧ byAgreement [.payment 3] = none := by decide

example : ¬ ({missing}) := by
  intro h
  exact ((h [.payment 3]).mp rfl 3).2 (by simp)

example : ¬ ({strict}) := by
  intro h
  have impossible := (h [.agreement 3, .payment 3]).mp rfl 3 (by simp)
  simp at impossible
"""
    return restricted, swapped, witnesses


def challenge(suite, work, expected):
    restricted, swapped, witnesses = alternatives()
    locks = change(source("Statements"), "import Contribution", "import Restricted")
    for module, body in (("Witnesses", witnesses), ("Restricted", restricted),
                         ("CheckRestricted", locks), ("Swapped", swapped)):
        (work / (module + ".lean")).write_text(body, encoding="utf-8")
    require(not suite.compile("Witnesses"), "Review the two counterexamples")
    require(not suite.compile("Restricted"), "The restricted theorem should still compile")
    errors = suite.compile("CheckRestricted", expect_error=True)
    require(len(errors) == 1 and errors[0]["severity"] == "error" and
            "type mismatch" in errors[0]["data"].lower() and "original_shortcut" in errors[0]["data"],
            "Expected the independent statement to reject the extra premise")
    actual = suite.run(suite.lean, "--run", "Swapped.lean").stdout
    changed = [(x, y) for x, y in zip(expected.splitlines(), actual.splitlines(), strict=True) if x != y]
    require(changed == [("admitted|true|a3,p7|3|3|7|3", "admitted|true|a7,p3|7|7|3|3")],
            "Check the exchanged days in the full trace")
    print("Detected a weaker theorem, swapped dates and two false alternatives.", flush=True)


def replay(tools, lean, roots, transcript):
    with TemporaryDirectory(prefix="lexfold-contribution-") as tmp:
        work = Path(tmp)
        suite = tools.Suite(lean, work)
        for name in MODULES:
            shutil.copyfile(HERE / (name + ".lean"), work / (name + ".lean"))
            require(not suite.compile(name), "Unexpected diagnostics in " + name)
        actual = suite.run(suite.lean, "--run", "Trace.lean").stdout
        require(actual == transcript, "Lean and Python disagree on an input or date")
        challenge(suite, work, transcript)
        proof = work / "proof.ndjson"
        with proof.open("w", encoding="utf-8") as out:
            suite.run(suite.bin / "leanexport", "Contribution", "--", *roots, output=out)
        tools.inspect_export(proof, roots)
        config = dict(use_stdin=False, export_file_path=str(proof), permitted_axioms=sorted(tools.AXIOMS),
                      unpermitted_axiom_hard_error=True, num_threads=2, nat_extension=True, string_extension=True)
        (work / "nanoda.json").write_text(json.dumps(config), encoding="utf-8")
        for checker, args in tools.CHECKERS.items():
            jobs = ["--jobs=1"] if checker in {"con-ron", "con-leche"} else []
            suite.run(suite.bin / checker, *jobs, *args)
            print(f"{checker} accepted all {len(roots)} statements", flush=True)


def results(lean=None):
    tools = shared()
    proofs = claims()
    alternatives()
    examples, grid, transcript = reference()
    if lean:
        replay(tools, lean, [p["name"] for p in proofs], transcript)
    return dict(examples=examples, grid=grid, proof=dict(
        lean=tools.LEAN_VERSION, commit=tools.LEAN_COMMIT, checkers=list(tools.CHECKERS),
        axioms=sorted(tools.AXIOMS), claims=proofs, controls=CONTROLS,
        trace_sha256=sha256(transcript.encode()).hexdigest(),
        inputs={name: sha256((HERE / name).read_bytes()).hexdigest() for name in FILES}))


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--lean", help="Full path to the pinned Lean 4.36.0 executable")
    parser.add_argument("--record", action="store_true", help="Update results after a complete proof run")
    args = parser.parse_args()
    if args.record and not args.lean:
        parser.error("Recording requires --lean")
    data = results(args.lean)
    text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    record = HERE / "results.json"
    if args.record:
        record.write_text(text, encoding="utf-8")
    require(text == record.read_text(encoding="utf-8"), "Review changed source files, examples or proofs")
    mode = "Lean checked" if args.lean else "Checked the offline record (Lean not run) for"
    print(f"{mode} {len(data['proof']['claims'])} claims, {len(data['examples'])} examples "
          f"and {data['grid']['comparisons']:,} grid comparisons.")


if __name__ == "__main__":
    main()
