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

from arrows import CAPTURES, reference, require

HERE = Path(__file__).resolve().parent
MODULES = ("Destinations", "Statements", "Trace")
PREFIX = "Lexfold.Destinations."
FILES = (*(m + ".lean" for m in MODULES), "descriptions.json", "arrows.py", "verify.py",
         "test_destinations.py", "../../../../formal/verify.py",
         *("../evidence/" + name for name in CAPTURES))
CONTROLS = {
    "premise": "A redundant restriction on the question leaves a provable result. Its independent statement rejects the restriction.",
    "paths": "Copying written citations into the path fields conceals the exchange and changes exactly the two middle trace rows.",
    "instruction": "An instruction shared by two hosts can match even with the wrong host destination.",
    "duplicate": "Agreement between the destinations alone lets a duplicate pass even after three successful named checks.",
    "property": "If every position has a different checked property, the table can be determined without any individual checks."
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
        expected = "Init" if name == "Destinations" else "Destinations"
        require(re.findall(r"^import (.*)$", text, re.M) == [expected], "Unexpected dependency in " + name)
        require(not re.search(r"\b(sorry|admit|axiom|native_decide|unsafe|implemented_by)\b", text),
                "Review proof assumptions in " + name)
    descriptions = json.loads((HERE / "descriptions.json").read_text(encoding="utf-8"), object_pairs_hook=distinct)
    model = source("Destinations")
    require(re.findall(r"^namespace (.*)$", model, re.M) == [PREFIX[:-1]], "Unexpected namespace")
    proofs = []
    for m in re.finditer(r"^theorem (\w+)\b", model, re.M):
        name = PREFIX + m[1]
        proofs.append(dict(name=name, file="Destinations.lean", line=model.count("\n", 0, m.start()) + 1,
                           meaning=descriptions[name]))
    require([p["name"] for p in proofs] == list(descriptions) == [PREFIX + n for n in statements()],
            "Match each theorem to its independent statement and description")
    return proofs


def change(text, old, new):
    require(text.count(old) == 1 and old != new, "Check control site " + old)
    return text.replace(old, new)


def alternatives():
    text = source("Destinations")
    theorem = "theorem middle_question (read : Letter × Letter → A)"
    restricted = change(text, theorem, theorem + " (_same : read (b, b) = read (c, c))")
    copied = change(source("Trace"), "let paths := note.paths", "let paths := note.written")

    # Specialise the locked claims and prove the negations of three tempting variants.
    locks = {name: re.sub(r"\b[HIC]\b", "Letter", prop) for name, prop in statements().items()}
    instruction = change(locks["endpoint_checks"], "Function.Injective f → ", "")
    duplicate = change(locks["identified_iff"], "valid f m k t", "weak f m k t")
    property_free = change(locks["identified_iff"], "m x = m y → ", "")
    prelude = source("Statements").split("example :", 1)[0]
    weak = prelude[prelude.index("private def valid"):prelude.index("private def observations")]
    weak = change(change(weak, "def valid", "def weak"), "complete f t", "(∀ x, (t x).2 = f (t x).1)")
    witnesses = f"""{prelude}{weak}
example : ¬ ({instruction}) := by
  intro h
  let t := fun x => ((supplied x).1, a)
  have good : complete (fun _ => a) t := by
    unfold complete t
    decide
  have wrong := (h (fun _ => a) t good b).2.mpr rfl
  exact (show (c, a) ≠ (b, a) by decide) wrong

example : ¬ ({duplicate}) := by
  intro h
  let t : Letter → Letter × Letter := fun x => if x = a then (b, b) else (x, x)
  have pass : weak id (fun _ => a) (fun x => x ≠ a) t := by
    unfold weak t
    decide
  have unique : ∀ x y : Letter, ¬(x ≠ a) → ¬(y ≠ a) → a = a → x = y := by decide
  have wrong := congrFun ((h id (fun _ => a) (fun x => x ≠ a)).mpr unique t pass) a
  exact (show (b, b) ≠ (a, a) by decide) wrong

example : ¬ ({property_free}) := by
  intro h
  have unique : ∀ t, valid (id : Letter → Letter) id (fun _ => False) t → t = fun x => (x, x) := by
    intro t pass
    funext x
    exact (endpoint_checks id t pass.1 x).1.mpr (pass.2.1 x)
  have wrong := (h id id (fun _ => False)).mp unique a b id id
  exact (show a ≠ b by decide) wrong
"""
    return restricted, copied, witnesses


def challenge(suite, work, expected):
    restricted, copied, witnesses = alternatives()
    locks = change(source("Statements"), "import Destinations", "import Restricted")
    for name, body in (("Witnesses", witnesses), ("Restricted", restricted),
                       ("CheckRestricted", locks), ("Copied", copied)):
        (work / (name + ".lean")).write_text(body, encoding="utf-8")
    require(not suite.compile("Witnesses"), "Review the three explicit counterexamples")
    require(not suite.compile("Restricted"), "The restricted theorem should still compile")
    errors = suite.compile("CheckRestricted", expect_error=True)
    require(len(errors) == 1 and errors[0]["severity"] == "error" and
            "type mismatch" in errors[0]["data"].lower() and "middle_question" in errors[0]["data"],
            "Expected the independent statement to reject the extra premise")
    actual = suite.run(suite.lean, "--run", "Copied.lean").stdout
    changed = [(x, y) for x, y in zip(expected.splitlines(), actual.splitlines(), strict=True) if x != y]
    require(changed == [
        ("page|b|F3|bb|cc|b|an amount in respect of|c", "page|b|F3|bb|bb|b|an amount in respect of|b"),
        ("page|c|F6|cc|bb|c|an amount in respect of|b", "page|c|F6|cc|cc|c|an amount in respect of|c"),
    ], "Check which rows lost the exchange")
    print("Detected a weaker theorem, copied labels and three false alternatives.", flush=True)



def replay(tools, lean, roots, transcript):
    with TemporaryDirectory(prefix="lexfold-destinations-") as tmp:
        work = Path(tmp)
        suite = tools.Suite(lean, work)
        for name in MODULES:
            shutil.copyfile(HERE / (name + ".lean"), work / (name + ".lean"))
            require(not suite.compile(name), "Unexpected diagnostics in " + name)
        actual = suite.run(suite.lean, "--run", "Trace.lean").stdout
        require(actual == transcript, "Lean and Python disagree on a page row, assignment or check")
        challenge(suite, work, transcript)
        proof = work / "proof.ndjson"
        with proof.open("w", encoding="utf-8") as out:
            suite.run(suite.bin / "leanexport", "Destinations", "--", *roots, output=out)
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
    print(f"{mode} {len(data['proof']['claims'])} claims, {len(data['examples'])} page rows "
          f"and {data['grid']['comparisons']:,} grid comparisons.")


if __name__ == "__main__":
    main()
