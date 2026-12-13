"""Check the published judgment partitions offline. Add --lean to replay the proofs."""

from argparse import ArgumentParser
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import re
import shutil
import sys
from tempfile import TemporaryDirectory

from comparison import HERE, calculate, inputs, projection, require

FILES = ("Language.lean", "Statements.lean", "Compare.lean", "comparison.py", "verify.py")
CLAIMS = {
    "by_value": "The differences on rows equal the sum of the costs in the observed groups.",
    "lower_bound": "Every deterministic rule using this feature incurs at least the sum of the minority counts.",
    "attained": "Taking each group’s majority attains that lower bound.",
    "refinement": "A feature from which another can be computed cannot have a higher minimum.",
    "covers_all": "Opening every group containing a positive retains all positives.",
    "least_reading": "No rule using that feature retains all positives while opening fewer rows.",
    "sharp_scores": "The two minima for seven features under all four resolutions of the disputed readings.",
    "positive_year": "Every positive row belongs to the period specified by its total, for all resolutions.",
    "no_reuse": "Any exact match that retains the total fails to carry a positive to a different period.",
    "detailed_views": "This applies to all five detailed views in this study.",
}
# Each altered function must compile and contradict a closed, true example.
MUTATIONS = (
    ("values", ".eraseDups", "", "values [1, 1] id = [1]"),
    ("bound", "min (yes", "max (yes", "bound [true, true, false] (fun _ => 0) id = 1"),
    ("review", "rs.any", "rs.all", "review [true, false] (fun _ => 0) id 0 = true"),
    ("resolve", ".cobalt => cobalt", ".cobalt => cobalt && foodrise",
     "resolve true false ⟨2024, 40, .cobalt, [11, 21, 24, 21]⟩ = true"),
    ("project", ".order => families r", ".order => r.hits",
     "project .order ⟨2024, 23, .both, [11, 12]⟩ = [1, 1]"),
    ("transfer", "x.year != r.year", "x.year == r.year",
     "transfer [⟨2024, 23, .both, [11, 12]⟩] (project .total) (resolve false false) "
     "⟨2024, 43, .neither, [20, 40]⟩ = false"),
)
RESTRICT = "(covers : Covers rs f vote rule) :"


def verifier(folder, name):
    sys.path.insert(0, str(folder))
    try:
        spec = spec_from_file_location(name, folder / "verify.py")
        module = module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.pop(0)


def same(actual, expected, message):
    # Python's ordinary equality identifies 1 with true and 0 with false.
    require(json.dumps(actual, sort_keys=True, allow_nan=False) ==
            json.dumps(expected, sort_keys=True, allow_nan=False), message)


def evidence():
    previous = verifier(HERE.parent, "judgment_results")
    frozen = previous.read("results.json")
    same(previous.build(), frozen, "Published judgment data differ from the frozen readings")
    rows = inputs(frozen)
    origins = ("protocol.md", "coding.tsv", "second/decisions.tsv", "readings.json",
               "papers.json", "masks.json.xz", "results.json")
    pins = {f: sha256((HERE.parent / f).read_bytes()).hexdigest() for f in origins}
    return rows, dict(cut_off=frozen["end"], judgments=len(frozen["records"]),
                      matched=len(rows), occurrences=sum(len(r.words) for r in rows), sha256=pins)


def declarations(source):
    require(not re.search(r"\b(sorry|admit|axiom|native_decide|unsafe|implemented_by)\b", source),
            "Audit proof source")
    roots = list(re.finditer(r"^theorem (\w+)\b", source, re.MULTILINE))
    locks = (HERE / "Statements.lean").read_text()
    expected = re.findall(r"^example :.*? := (\w+)$", locks, re.MULTILINE | re.DOTALL)
    require([r[1] for r in roots] == list(CLAIMS) == expected, "Changed statement inventory")
    return [dict(name="Lexfold.Language." + r[1], line=source.count("\n", 0, r.start()) + 1,
                 meaning=CLAIMS[r[1]]) for r in roots]


def controls(source):
    tests = ["import Language", "open Lexfold.Language", "variable {R K : Type} [DecidableEq K]"]
    for name, old, new, claim in MUTATIONS:
        body = re.search(rf"^def {name} .*?(?=\n\n)", source, re.MULTILINE | re.DOTALL)
        require(body and body[0].count(old) == 1, f"Changed mutation site for {name}")
        tests.append(body[0].replace(old, new).replace("def " + name, "def changed_" + name))
        tests.append(f"example : {claim} := by decide")
        tests.append(f"example : ¬ (changed_{claim}) := by decide")
    require(source.count(RESTRICT) == 1, "Changed coverage hypothesis")
    weak = source.replace(RESTRICT, "(_unique : rs.Nodup) " + RESTRICT)
    return "\n\n".join(tests) + "\n", weak


def compare_lines(actual, expected):
    require(actual == expected, "Missing, altered or extra Lean row or total")


def replay(lean, tools, roots, transcript, tests, weak):
    with TemporaryDirectory(prefix="lexfold-language-") as scratch:
        work = Path(scratch)
        suite = tools.Suite(lean, work)
        for module in ("Language", "Statements", "Compare"):
            shutil.copyfile(HERE / (module + ".lean"), work / (module + ".lean"))
            require(not suite.compile(module), f"Diagnostics in {module}")
        compare_lines(suite.run(suite.lean, "--run", "Compare.lean").stdout, transcript)
        (work / "Counterexamples.lean").write_text(tests)
        require(not suite.compile("Counterexamples"), "Changed definitions need concrete witnesses")
        (work / "Weak.lean").write_text(weak)
        locks = (HERE / "Statements.lean").read_text().replace("import Language", "import Weak")
        (work / "RequireFull.lean").write_text(locks)
        require(not suite.compile("Weak"), "The weaker theorem should still prove")
        failures = suite.compile("RequireFull", expect_error=True)
        require(len(failures) == 1 and "least_reading" in failures[0]["data"]
                and "type mismatch" in failures[0]["data"].lower(), f"Wrong diagnostic: {failures}")
        print("All judgment rows, group totals, mutations and statement controls passed", flush=True)

        proof = work / "proof.ndjson"
        with proof.open("w", encoding="utf-8") as output:
            suite.run(suite.bin / "leanexport", "Language", "--", *roots, output=output)
        tools.inspect_export(proof, roots)
        config = dict(use_stdin=False, export_file_path=str(proof), permitted_axioms=sorted(tools.AXIOMS),
                      unpermitted_axiom_hard_error=True, num_threads=2, nat_extension=True, string_extension=True)
        (work / "nanoda.json").write_text(json.dumps(config))
        for checker, args in tools.CHECKERS.items():
            # Keep the four closed reductions from competing for memory.
            jobs = ["--jobs=1"] if checker in {"con-leche", "con-ron"} else []
            suite.run(suite.bin / checker, *jobs, *args)
            print(f"{checker} accepted all {len(roots)} statements", flush=True)


def results(lean=None):
    rows, provenance = evidence()
    source = (HERE / "Language.lean").read_text()
    analysis, transcript = calculate(rows, projection(rows, source))
    claims = declarations(source)
    tests, weak = controls(source)
    tools = verifier(HERE.parents[1] / "formal", "proof_tools")
    if lean:
        replay(lean, tools, [c["name"] for c in claims], transcript, tests, weak)
    return dict(
        target="The wide direct vote on a matching judgment. Contextual readings are excluded.",
        choices={"cobalt": "2024-40", "foodrise": "2026-37"},
        interpretation="Both minima use the labels in hindsight. Withheld lists reuse a key with "
                       "a positive in either other period. The inclusive variant also opens unseen keys.",
        source=provenance, **analysis,
        lean=tools.LEAN_VERSION, commit=tools.LEAN_COMMIT, checkers=list(tools.CHECKERS),
        axioms=sorted(tools.AXIOMS), claims=claims,
        counterexamples=[dict(function=f, before=a, after=b, witness=c) for f, a, b, c in MUTATIONS],
        weakened="Assume the list contains no duplicate rows in least_reading.",
        sha256={f: sha256((HERE / f).read_bytes()).hexdigest() for f in FILES},
    )


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--lean", help="Path to the pinned Lean 4.36.0 executable")
    parser.add_argument("--record", action="store_true", help="Replace the result after full verification")
    args = parser.parse_args()
    if args.record and not args.lean:
        parser.error("--record requires --lean")
    data = results(args.lean)
    output = HERE / "results.json"
    formatted = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    if args.record:
        output.write_text(formatted)
    require(output.read_text() == formatted, "Different result or verification record")
    mode = "with Lean replay" if args.lean else "against recorded proofs (Lean not run)"
    print("Judgment limits verified", mode, data["comparisons"])


if __name__ == "__main__":
    main()
