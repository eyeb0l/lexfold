"""Verify the held evidence and the incidence grid, optionally rechecking the Lean export."""
from argparse import ArgumentParser
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import re
import shutil
import sys
from tempfile import TemporaryDirectory

from counts import compare

HERE = Path(__file__).resolve().parent
MODULES = {"Membership": "../model/Membership.lean", "Holdings": "Holdings.lean",
           "Statements": "Statements.lean", "Trace": "Trace.lean"}
PREFIX = "Lexfold.Holdings."


def load_module(folder, name):
    path = HERE / folder
    sys.path.insert(0, str(path))
    try:
        spec = spec_from_file_location(name, path / (name + ".py"))
        module = module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.pop(0)


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def statements():
    sources = {k: (HERE / v).read_text(encoding="utf-8") for k, v in MODULES.items()}
    for key, source in sources.items():
        dep = {"Membership": "Init", "Holdings": "Membership"}.get(key, "Holdings")
        require(re.findall(r"^import (.*)$", source, re.M) == [dep], key + " imports")
        require(not re.search(r"\b(sorry|admit|axiom|native_decide|unsafe|implemented_by)\b", source),
                key + " assumptions")
    names = re.findall(r"^theorem (\w+) ", sources["Holdings"], re.M)
    require(names and names == re.findall(r"^example : .*? := (\w+)$", sources["Statements"], re.M | re.S),
            "Check the independent statements")
    descriptions = json.loads((HERE / "descriptions.json").read_bytes())
    require(list(descriptions) == [PREFIX + n for n in names], "Check the reading guide")
    return list(descriptions)


def challenge(suite, base):
    # A true statement restricted to blocks with a complete group would omit
    # every false positive where all the recorded joint groups are incomplete.
    source = (base / "Holdings.lean").read_text()
    head = "theorem partial_credit (b : Block)"
    require(source.count(head) == 1, "Locate the restriction")
    (base / "Restricted.lean").write_text(source.replace(head, head + " (_some : 0 < tally represented b)"))
    check = (base / "Statements.lean").read_text().replace("import Holdings", "import Restricted")
    (base / "Check.lean").write_text(check)
    require(not suite.compile("Restricted"), "The weaker claim should compile")
    errors = suite.compile("Check", expect_error=True)
    require(len(errors) == 1 and "partial_credit" in errors[0]["data"]
            and "type mismatch" in errors[0]["data"].lower(), "Wrong error from the restricted claim")

    # Test the definitions as well as the statements. One row with a single
    # admitted joint holder must fail even if the threshold is otherwise met.
    start = "(names r).length = r.length then"
    require(source.count(start) == 1, "Locate the joint test")
    # Keep the same statements and use a direct counterexample to the changed rule.
    definitions = source.split("/-- Each recorded entry")[0].replace(start, "0 < (names r).length then")
    (base / "Incomplete.lean").write_text(definitions + """
example : represented [(0, true), (1, false)] = 0 := by decide
end Lexfold.Holdings
""")
    errors = suite.compile("Incomplete", expect_error=True)
    require(len(errors) == 1 and "decide" in errors[0]["data"] and "false" in errors[0]["data"],
            "Unexpected outcome on partial membership")


def replay(profile, lean, names, transcript):
    with TemporaryDirectory(prefix="lexfold-holdings-") as folder:
        base = Path(folder)
        suite = profile.Suite(lean, base)
        for module, filename in MODULES.items():
            shutil.copyfile(HERE / filename, base / (module + ".lean"))
            require(not suite.compile(module), "Unexpected diagnostic " + module)
        require(suite.run(suite.lean, "--run", "Trace.lean").stdout == transcript,
                "Lean disagrees with the incidence calculation")
        challenge(suite, base)
        export = base / "proof.ndjson"
        with export.open("w", encoding="utf-8") as output:
            suite.run(suite.bin / "leanexport", "Holdings", "--", *names, output=output)
        profile.inspect_export(export, names)
        config = dict(use_stdin=False, export_file_path=str(export), permitted_axioms=sorted(profile.AXIOMS),
                      unpermitted_axiom_hard_error=True, num_threads=2, nat_extension=True, string_extension=True)
        (base / "nanoda.json").write_text(json.dumps(config))
        for checker, args in profile.CHECKERS.items():
            jobs = ["--jobs=1"] if checker in {"con-ron", "con-leche"} else []
            suite.run(suite.bin / checker, *jobs, *args)
            print(f"{checker} accepted {len(names)} results", flush=True)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--lean")
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    if args.record and not args.lean:
        parser.error("Recreating the record requires a full Lean replay")
    profile = load_module("../../../formal", "verify")
    original = load_module("../independent", "eligibility")
    names = statements()
    totals, transcript = compare(original.counts)
    if args.lean:
        replay(profile, args.lean, names, transcript)
    files = (*MODULES.values(), "descriptions.json", "counts.py", "verify.py",
             "../independent/eligibility.py", "../../../formal/verify.py")
    record = dict(counts=totals, claims=names, checkers=list(profile.CHECKERS),
                  lean=profile.LEAN_VERSION, commit=profile.LEAN_COMMIT, axioms=sorted(profile.AXIOMS),
                  trace_sha256=sha256(transcript.encode()).hexdigest(),
                  inputs={key: sha256((HERE / key).read_bytes()).hexdigest() for key in files})
    result = json.dumps(record, ensure_ascii=False, indent=2) + "\n"
    path = HERE / "results.json"
    if args.record:
        path.write_text(result, encoding="utf-8")
    require(result == path.read_text(encoding="utf-8"), "Compare the proof record")
    print("Full replay" if args.lean else "Offline record only", totals)


if __name__ == "__main__":
    main()
