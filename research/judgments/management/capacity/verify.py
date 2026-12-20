"""Check the English case readings, fifteen worked arrangements and proof record offline."""

from argparse import ArgumentParser
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import re
import shutil
import sys
from tempfile import TemporaryDirectory

from authorities import HERE, audit, documents, load
from extracts import indexed
from screen import check, digest, review
from trials import comparisons, date_examples, grid, timing

MODULES = ("Capacity", "Statements", "Trace")
PROFILE = "../../../formal/verify.py"


def formal():
    path = (HERE / PROFILE).resolve()
    sys.path.insert(0, str(path.parent))
    try:
        spec = spec_from_file_location("profile_lean", path)
        module = module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.pop(0)


def statements():
    sources = {k: (HERE / (k + ".lean")).read_text(encoding="utf-8") for k in MODULES}
    for name, source in sources.items():
        dependency = "Init" if name == "Capacity" else "Capacity"
        check(re.findall(r"^import (.*)$", source, re.M) == [dependency], name + " imports")
        check(not re.search(r"\b(sorry|admit|axiom|native_decide|unsafe|implemented_by)\b", source),
              name + " assumptions")
    names = re.findall(r"^theorem (\w+) ", sources["Capacity"], re.M)
    check(names and names == re.findall(r"^example : .*? := (\w+)$", sources["Statements"], re.M | re.S),
          "Independent statements")
    descriptions = load(HERE / "descriptions.json")
    check(list(descriptions) == ["Lexfold.Capacity." + n for n in names], "Check the reading guide")
    return list(descriptions)


def challenge(base, suite):
    # A true but restricted statement would exclude the very cases where
    # two missing answers together straddle the threshold.
    src = (base / "Capacity.lean").read_text(encoding="utf-8")
    head = "theorem gap (b : Block) (base : Answers) (holes : List Nat)"
    check(src.count(head) == 1, "Locate gap theorem")
    (base / "Restricted.lean").write_text(src.replace(head, head + " (_one : holes.length = 1)"))
    lock = (base / "Statements.lean").read_text(encoding="utf-8")
    (base / "Check.lean").write_text(lock.replace("import Capacity", "import Restricted"))
    check(not suite.compile("Restricted"), "Restricted statement should compile")
    errors = suite.compile("Check", expect_error=True)
    check(len(errors) == 1 and "gap" in errors[0]["data"] and "type mismatch" in errors[0]["data"].lower(),
          "Wrong failure on weakening")

    # Check an example against a changed definition as well as locking the statements.
    prefix = src.split("def score ")[0]
    check(prefix.count("row.all a") == 1, "Locate the joint test")
    (base / "Incomplete.lean").write_text(prefix.replace("row.all a", "row.any a") + """
example : point (fun i => i == 0) [0, 1] = 0 := by decide
end Lexfold.Capacity
""")
    errors = suite.compile("Incomplete", expect_error=True)
    check(len(errors) == 1 and "decide" in errors[0]["data"] and "false" in errors[0]["data"],
          "Partial joint membership no longer caught")


def replay(profile, lean, names, trace):
    with TemporaryDirectory(prefix="lexfold-capacity-") as folder:
        base = Path(folder)
        suite = profile.Suite(lean, base)
        for module in MODULES:
            src = HERE / (module + ".lean")
            shutil.copyfile(src, base / src.name)
            check(not suite.compile(module), "Unexpected diagnostic " + module)
        check(suite.run(suite.lean, "--run", "Trace.lean").stdout == trace,
              "Mismatch with the independently transcribed rows")
        challenge(base, suite)
        export = base / "proof.ndjson"
        with export.open("w", encoding="utf-8") as output:
            suite.run(suite.bin / "leanexport", "Capacity", "--", *names, output=output)
        profile.inspect_export(export, names)
        config = dict(use_stdin=False, export_file_path=str(export), permitted_axioms=sorted(profile.AXIOMS),
                      unpermitted_axiom_hard_error=True, num_threads=2, nat_extension=True, string_extension=True)
        (base / "nanoda.json").write_text(json.dumps(config))
        for checker, args in profile.CHECKERS.items():
            jobs = ["--jobs=1"] if checker in {"con-ron", "con-leche"} else []
            suite.run(suite.bin / checker, *jobs, *args)
            print(f"{checker} accepted {len(names)} results", flush=True)


def report(copies=None, pages=False, screen=False, lean=None):
    assets, coverage = review(copies if screen else None)
    texts = audit()
    cases = documents(assets, copies, pages)
    examples, totals, trace = grid()
    names = statements()
    profile = formal()
    if lean:
        replay(profile, lean, names, trace)
    files = [*(k + ".lean" for k in MODULES), "descriptions.json", "examples.json",
             "ledger.py", "trials.py", "verify.py", "../holdings/counts.py", "../holdings/law.json",
             "../independent/eligibility.py", PROFILE]
    record = dict(counts=totals, claims=names, checkers=list(profile.CHECKERS),
                  lean=profile.LEAN_VERSION, commit=profile.LEAN_COMMIT, axioms=sorted(profile.AXIOMS),
                  trace_sha256=digest(trace.encode()),
                  inputs={key: digest((HERE / key).read_bytes()) for key in files})
    readings = dict(study="English RTM companies · evidence at 20 December 2026",
                    examples=examples, dates=timing(), comparisons=comparisons(), documents=cases,
                    date_examples=date_examples(assets, cases, coverage["review"]["readings"]),
                    indexed=indexed(copies), screen=coverage, legislation=texts, xml=load(HERE / "evidence/manifest.json"),
                    observations=load(HERE / "evidence/rechecks.json"), proof=record)
    return {"results.json": record, "record.json": readings}


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--lean", help="Path to Lean 4.36.0 with all six checkers")
    parser.add_argument("--record", action="store_true", help="Write checked records after a full proof replay")
    parser.add_argument("--originals", type=Path, help="Locally held copies, in primary/ and papers/")
    parser.add_argument("--pages", action="store_true", help="Also check paragraph locations in the selected PDFs")
    parser.add_argument("--screen", action="store_true", help="Also rebuild the search index from the originals")
    args = parser.parse_args()
    if args.record and not args.lean:
        parser.error("--record requires --lean")
    if (args.pages or args.screen) and not args.originals:
        parser.error("--pages and --screen require --originals")
    records = report(args.originals, args.pages, args.screen, args.lean)
    for name, data in records.items():
        path = HERE / name
        result = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
        if args.record:
            path.write_text(result, encoding="utf-8")
        check(path.read_text(encoding="utf-8") == result, "Compare " + name)
    print("Lean replay" if args.lean else "Offline record only", records["results.json"]["counts"])
    print("Selected originals", bool(args.originals), "locations", args.pages, "full screen", args.screen)


if __name__ == "__main__":
    main()
