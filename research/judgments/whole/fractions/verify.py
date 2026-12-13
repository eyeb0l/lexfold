"""Check the recorded proof inventory and synthetic examples. Add --lean for a fresh proof run."""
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

from crosscheck import reference, require

HERE = Path(__file__).resolve().parent
MODULES = ("Fractions", "Statements", "Trace")
SOURCES = ("verify.py", "crosscheck.py", "descriptions.json", *(m + ".lean" for m in MODULES))
NAMESPACE = "Lexfold.Fractions."
GAIN = "theorem gain (xs : List Judgment) (narrow wide : Search) (nested : Nested xs narrow wide)"
# Each edit must change the output on the stated input.
MUTATIONS = [
    ("cells", "== some true && s x", "== some false && s x", "[⟨0, some true⟩] (fun _ => true)"),
    ("cells", "== none && !s x", "== none && s x", "[⟨0, none⟩] (fun _ => false)"),
    ("Cells.lower", "c.h + (c.m + c.v)", "c.h + c.m + c.u", "⟨1, 1, 0, 2⟩"),
    ("Cells.upper", "c.h + c.u + c.m)", "c.h + c.u + c.m + c.v)", "⟨1, 2, 1, 2⟩"),
    ("Cells.lower", "(c.u, c.u)", "(0, 0)", "⟨0, 0, 2, 0⟩"),
    ("Cells.upper", "(0, c.v)", "(0, 0)", "⟨0, 0, 0, 2⟩"),
    ("extra", "wide x && !narrow x", "wide x && narrow x", "(fun _ => false) (fun _ => true) ⟨0, none⟩"),
]


def shared():
    path = HERE.parents[2] / "formal"
    sys.path.insert(0, str(path))
    try:
        spec = spec_from_file_location("formal_verifier", path / "verify.py")
        module = module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.pop(0)


def claims():
    descriptions = json.loads((HERE / "descriptions.json").read_text())
    proofs = []
    for module in MODULES:
        source = (HERE / (module + ".lean")).read_text()
        expected = "Init" if module == "Fractions" else "Fractions"
        require(re.findall(r"^import (.*)$", source, re.M) == [expected], "Unexpected dependency")
        require(not re.search(r"\b(sorry|admit|axiom|native_decide|unsafe|implemented_by)\b", source),
                "Audit the Lean source")
        for match in re.finditer(r"^theorem (\w+)\b", source, re.M):
            name = NAMESPACE + match[1]
            proofs.append(dict(name=name, file=module + ".lean",
                               line=source.count("\n", 0, match.start()) + 1,
                               meaning=descriptions[name]))
    locks = re.findall(r"^example :.*? := (\w+)$", (HERE / "Statements.lean").read_text(), re.M | re.S)
    require([p["name"] for p in proofs] == list(descriptions) == [NAMESPACE + n for n in locks],
            "Match every theorem to its description and independent statement")
    return proofs


def controls():
    source = (HERE / "Fractions.lean").read_text()
    require(source.count(GAIN) == 1, "Check the statement to restrict")
    tests = ["import Fractions\nopen Lexfold.Fractions"]
    for i, (name, old, new, witness) in enumerate(MUTATIONS):
        expr = re.search(rf"^def {re.escape(name)} .*?(?=\n\n)", source, re.M | re.S)[0]
        require(expr.count(old) == 1 and old != new, f"Mutation site changed for {name}")
        variant = expr.replace(old, new).replace("def " + name, f"def changed{i}")
        tests += [variant, f"example : {name} {witness} ≠ changed{i} {witness} := by decide"]
    return "\n\n".join(tests) + "\n"


def replay(tools, lean, transcript, roots):
    with TemporaryDirectory(prefix="lexfold-fractions-") as tmp:
        work = Path(tmp)
        suite = tools.Suite(lean, work)
        for name in MODULES:
            shutil.copyfile(HERE / (name + ".lean"), work / (name + ".lean"))
            require(not suite.compile(name), f"Unexpected diagnostics in {name}")
        actual = suite.run(suite.lean, "--run", "Trace.lean").stdout
        require(actual == transcript, "Lean and exhaustive enumeration disagree")
        (work / "Mutations.lean").write_text(controls())
        require(not suite.compile("Mutations"), "Check the counterexamples to altered definitions")
        source = (HERE / "Fractions.lean").read_text()
        (work / "Reduced.lean").write_text(source.replace(GAIN, GAIN + " (_hit : 0 < (cells xs narrow).h)"))
        locks = (HERE / "Statements.lean").read_text().replace("import Fractions", "import Reduced")
        (work / "CheckReduced.lean").write_text(locks)
        require(not suite.compile("Reduced"), "The restricted theorem should still hold")
        errors = suite.compile("CheckReduced", expect_error=True)
        require(len(errors) == 1 and "gain" in errors[0]["data"] and
                "type mismatch" in errors[0]["data"].lower(), f"Check the weakening diagnostic {errors}")
        print(f"All synthetic traces agree. Detected {len(MUTATIONS)} changes and a weaker gain theorem.",
              flush=True)

        proof = work / "proof.ndjson"
        with proof.open("w") as out:
            suite.run(suite.bin / "leanexport", "Fractions", "--", *roots, output=out)
        tools.inspect_export(proof, roots)
        config = dict(use_stdin=False, export_file_path=str(proof), permitted_axioms=sorted(tools.AXIOMS),
                      unpermitted_axiom_hard_error=True, num_threads=2, nat_extension=True,
                      string_extension=True)
        (work / "nanoda.json").write_text(json.dumps(config))
        for checker, args in tools.CHECKERS.items():
            jobs = ["--jobs=1"] if checker in {"con-ron", "con-leche"} else []
            suite.run(suite.bin / checker, *jobs, *args)
            print(f"{checker} accepted all {len(roots)} statements", flush=True)


def results(lean=None):
    tools = shared()
    proofs = claims()
    controls()
    transcript, rows, assignments = reference()
    if lean:
        replay(tools, lean, transcript, [p["name"] for p in proofs])
    return dict(proof=dict(
        lean=tools.LEAN_VERSION, commit=tools.LEAN_COMMIT, checkers=list(tools.CHECKERS),
        axioms=sorted(tools.AXIOMS), claims=proofs, mutations=MUTATIONS,
        restriction="Requiring a definite narrow hit would exclude valid comparisons.",
        synthetic_lists=rows, choices=assignments, trace_sha256=sha256(transcript.encode()).hexdigest(),
        inputs={name: sha256((HERE / name).read_bytes()).hexdigest() for name in SOURCES}))


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--lean", help="Full path to the pinned Lean 4.36.0 executable")
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    if args.record and not args.lean:
        parser.error("A recorded run requires --lean")
    data = results(args.lean)
    text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    record = HERE / "results.json"
    if args.record:
        record.write_text(text)
    require(text == record.read_text(), "Changed proof sources, inventory or synthetic traces")
    proof = data["proof"]
    mode = "Lean checked" if args.lean else "Checked the offline record (Lean not run) for"
    print(f"{mode} {len(proof['claims'])} statements, "
          f"{proof['synthetic_lists']} synthetic lists and {proof['choices']} choices.")


if __name__ == "__main__":
    main()
