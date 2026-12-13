"""Replay the projected evidence and the graph calculations. Add --lean to check the proofs."""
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

from crosscheck import HERE, digest, inputs, projection, replay, require

FORMAL = HERE.parents[3] / "formal"
PROJECTION = "3b91f9bcae509165a32cc501acb25ec0bce211f505c47b8cd2a6136845db5540"
MODULES = ("Detours", "Statements", "Trace")
SOURCES = ("verify.py", "crosscheck.py", "descriptions.json", "../../../../formal/verify.py",
           *(name + ".lean" for name in MODULES))
NAMESPACE = "Lexfold.Detours."
RESTRICT = "(into : Into G H t) (x y : V) (n : Nat) :"
MUTATIONS = [
    ("original", "y.val ∈ (rows[x.val]?).getD []", "x.val ∈ (rows[y.val]?).getD []", "22 27"),
    ("retained", "x = 22 ∨ x = 24", "x = 22 ∧ x = 24", "22 27"),
    ("retained", "y = 27", "y = 26", "22 26"),
    ("line", "x + 1", "x + 2", "0 1"),
]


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


def claims():
    descriptions = json.loads((HERE / "descriptions.json").read_bytes())
    proofs = []
    for module in MODULES:
        body = source(module)
        expected = "Init" if module == "Detours" else "Detours"
        require(re.findall(r"^import (.*)$", body, re.M) == [expected], "Unexpected proof dependency")
        require(not re.search(r"\b(sorry|admit|axiom|native_decide|unsafe|implemented_by)\b", body),
                f"Audit the Lean source in {module}")
        for match in re.finditer(r"^theorem (\w+)\b", body, re.M):
            name = NAMESPACE + match[1]
            proofs.append(dict(name=name, file=module + ".lean", line=body.count("\n", 0, match.start()) + 1,
                               meaning=descriptions[name]))
    locks = re.findall(r"^example :.*? := (\w+)$", source("Statements"), re.M | re.S)
    require([p["name"] for p in proofs] == list(descriptions) == [NAMESPACE + n for n in locks],
            "Match every theorem to its description and independent statement")
    return proofs


def controls():
    body = source("Detours")
    require(body.count(RESTRICT) == 1, "Check the extra premise site")
    tests = ["import Detours", "open Lexfold.Detours"]
    for i, (name, old, new, args) in enumerate(MUTATIONS):
        definition = re.search(rf"^def {name} .*?(?=\n\n)", body, re.M | re.S)[0]
        require(definition.count(old) == 1 and old != new, f"Check the mutation site in {name}")
        variant = definition.replace(old, new).replace("def " + name, f"def changed{i}")
        dependency = " original" if name == "retained" else ""
        tests.extend([variant, f"""example : ¬({name} {args} ↔ changed{i} {args}) := by
  unfold {name} changed{i}{dependency}
  decide"""])
    return "\n\n".join(tests) + "\n"


def check_lean(tools, lean, transcript, roots, changes):
    with TemporaryDirectory(prefix="lexfold-detours-") as tmp:
        work = Path(tmp)
        suite = tools.Suite(lean, work)
        for module in MODULES:
            shutil.copyfile(HERE / (module + ".lean"), work / (module + ".lean"))
            require(not suite.compile(module), f"Unexpected diagnostics in {module}")
        actual = suite.run(suite.lean, "--run", "Trace.lean").stdout
        require(actual == transcript, "Lean and Python disagree on the edge indicators")
        print(f"Both indicators agree on all {len(actual.splitlines())} ordered pairs.", flush=True)

        (work / "Mutations.lean").write_text(changes, encoding="utf-8")
        require(not suite.compile("Mutations"), "A change escaped its witness")
        weaker = source("Detours").replace(RESTRICT, RESTRICT[:-1] + "(_distinct : x ≠ y) :")
        locks = source("Statements").replace("import Detours", "import Weaker")
        (work / "Weaker.lean").write_text(weaker, encoding="utf-8")
        (work / "Challenge.lean").write_text(locks, encoding="utf-8")
        require(not suite.compile("Weaker"), "The restricted statement should still hold")
        errors = suite.compile("Challenge", expect_error=True)
        require(len(errors) == 1 and "distance_formula" in errors[0]["data"]
                and "type mismatch" in errors[0]["data"].lower(), f"Check the extra premise {errors}")
        print(f"Detected {len(MUTATIONS)} changes and rejected the extra premise.", flush=True)

        proof = work / "proof.ndjson"
        with proof.open("w", encoding="utf-8") as out:
            suite.run(suite.bin / "leanexport", "Detours", "--", *roots, output=out)
        tools.inspect_export(proof, roots)
        config = dict(use_stdin=False, export_file_path=str(proof), permitted_axioms=sorted(tools.AXIOMS),
                      unpermitted_axiom_hard_error=True, num_threads=2, nat_extension=True,
                      string_extension=True)
        (work / "nanoda.json").write_text(json.dumps(config), encoding="utf-8")
        for checker, args in tools.CHECKERS.items():
            jobs = ["--jobs=1"] if checker in {"con-ron", "con-leche"} else []
            suite.run(suite.bin / checker, *jobs, *args)
            print(f"{checker} accepted all {len(roots)} statements", flush=True)


def results(lean=None):
    tools = shared()
    proofs = claims()
    changes = controls()
    analysis, passages, reading = inputs()
    evidence = projection(analysis, passages, reading)
    require(digest(evidence) == PROJECTION, "The projected evidence changed. Review the edition.")
    experiment, trace = replay(evidence, reading["graph"]["html"], source("Detours"))
    if lean:
        check_lean(tools, lean, trace, [p["name"] for p in proofs], changes)
    return dict(experiment=experiment, proof=dict(
        lean=tools.LEAN_VERSION, commit=tools.LEAN_COMMIT, checkers=list(tools.CHECKERS),
        axioms=sorted(tools.AXIOMS), claims=proofs, mutations=MUTATIONS,
        restriction="Requiring different endpoints would exclude every journey from a vertex to itself.",
        ordered_pairs=len(trace.splitlines()), trace_sha256=sha256(trace.encode()).hexdigest(),
        inputs={name: sha256((HERE / name).read_bytes()).hexdigest() for name in SOURCES}))


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--lean", help="Path to the pinned Lean 4.36.0 executable")
    parser.add_argument("--record", action="store_true", help="Refresh the register after a full replay")
    args = parser.parse_args()
    if args.record and not args.lean:
        parser.error("--record requires --lean")
    data = results(args.lean)
    text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    record = HERE / "results.json"
    if args.record:
        record.write_text(text, encoding="utf-8")
    require(text == record.read_text(encoding="utf-8"), "Changed inputs, distances or proof inventory")
    mode = "Lean checked" if args.lean else "Checked the offline record (Lean not run) for"
    summary = data["experiment"]["html"]
    print(f"{mode} {len(data['proof']['claims'])} statements, {summary['reachable']} reachable pairs "
          f"and {summary['longer']} increases.")


if __name__ == "__main__":
    main()
