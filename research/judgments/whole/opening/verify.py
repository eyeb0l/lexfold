"""Check the recorded application. Use --lean to compile, challenge and export the proofs."""
from __future__ import annotations

from argparse import ArgumentParser
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
import re
import shutil
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from counts import HERE, SOURCES, check_literals, load, project, reference, require

MODULES = {"Fractions": "../fractions/Fractions.lean", "Opening": "Opening.lean",
           "Statements": "Statements.lean", "Trace": "Trace.lean"}
FILES = (*MODULES.values(), "counts.py", "descriptions.json", "verify.py",
         "../locations/verify.py", "../../../formal/verify.py")
PREFIX = "Lexfold.Opening."
CONTROLS = {
    "disagreement": "Making [2025] UKSC 43 a double yes breaks the primary and combined certificates.",
    "swap": "Exchanging the answers for [2025] UKSC 1 and 2 preserves all totals but fails two citation checks.",
    "premise": "Requiring unanimity on the 2025 readings compiles but fails the independent statement.",
}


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


def source(name):
    return (HERE / MODULES[name]).read_text(encoding="utf-8")


def claims():
    descriptions = load(HERE / "descriptions.json")
    for module in MODULES:
        text = source(module)
        expected = {"Fractions": "Init", "Opening": "Fractions"}.get(module, "Opening")
        require(re.findall(r"^import (.*)$", text, re.M) == [expected], "Check imports " + module)
        require(not re.search(r"\b(sorry|admit|axiom|native_decide|unsafe|implemented_by)\b", text),
                "Check proof assumptions in " + module)
    opening = source("Opening")
    require(re.findall(r"^namespace (\S+)$", opening, re.M) == [PREFIX[:-1]], "Unexpected namespace")
    proofs = []
    for match in re.finditer(r"^theorem (\w+)\b", opening, re.M):
        name = PREFIX + match[1]
        proofs.append(dict(name=name, file="Opening.lean",
                           line=1 + opening.count("\n", 0, match.start()), meaning=descriptions[name]))
    locks = re.findall(r"^example : .*? := (\w+)$", source("Statements"), re.M | re.S)
    require(proofs and [p["name"] for p in proofs] == list(descriptions) == [PREFIX + n for n in locks],
            "Match all theorems to independent statements and descriptions")
    return proofs


def change(text, before, after):
    require(text.count(before) == 1 and before != after, "Inspect control site " + before)
    return text.replace(before, after)


def alternatives(text):
    forced = change(text, "⟨2025, 43, .noneFound, .yes, [.depart]⟩",
                    "⟨2025, 43, .yes, .yes, [.depart]⟩")
    swapped = change(text, "⟨2025, 1, .yes, .yes, []⟩", "⟨2025, 1, .noneFound, .noneFound, []⟩")
    swapped = change(swapped, "⟨2025, 2, .noneFound, .noneFound, []⟩", "⟨2025, 2, .yes, .yes, []⟩")
    restricted = change(text, "theorem primary :",
                        "theorem primary (_agree : ∀ r ∈ rows2025, r.web = r.paper) :")
    return forced, swapped, restricted


def challenge(suite, work, transcript):
    forced, swapped, restricted = alternatives(source("Opening"))
    (work / "Forced.lean").write_text(forced, encoding="utf-8")
    errors = suite.compile("Forced", expect_error=True)
    require(len(errors) == 2 and all(m["severity"] == "error" for m in errors)
            and all(any("cells (List.map entry " + rows + ")" in m["data"]
                        and ("is false" in m["data"] or "application type mismatch" in m["data"])
                        for m in errors) for rows in ("rows2025", "rowsAll")),
            "The changed classification must invalidate exactly two input calculations")

    (work / "Swapped.lean").write_text(swapped, encoding="utf-8")
    driver = change(source("Trace"), "import Opening", "import Swapped")
    (work / "CheckSwap.lean").write_text(driver, encoding="utf-8")
    require(not suite.compile("Swapped"), "The swapped rows should leave every count unchanged")
    actual = suite.run(suite.lean, "--run", "CheckSwap.lean").stdout
    mismatches = [x.split("|")[0] for x, y in zip(transcript.splitlines(), actual.splitlines(), strict=True)
                  if x != y]
    require(mismatches == ["2025-1", "2025-2"], "Check the identity-preserving transcript")

    (work / "Restricted.lean").write_text(restricted, encoding="utf-8")
    locks = change(source("Statements"), "import Opening", "import Restricted")
    (work / "CheckRestricted.lean").write_text(locks, encoding="utf-8")
    require(not suite.compile("Restricted"), "The weaker theorem should still compile")
    errors = suite.compile("CheckRestricted", expect_error=True)
    require(len(errors) == 1 and "primary" in errors[0]["data"] and
            "type mismatch" in errors[0]["data"].lower(), "Check the rejected premise")
    print("Detected both data changes and the weaker theorem.", flush=True)


def replay(tools, lean, transcript, roots):
    with TemporaryDirectory(prefix="lexfold-opening-") as scratch:
        work = Path(scratch)
        suite = tools.Suite(lean, work)
        for module, path in MODULES.items():
            shutil.copyfile(HERE / path, work / (module + ".lean"))
            require(not suite.compile(module), "Review diagnostics for " + module)
        actual = suite.run(suite.lean, "--run", "Trace.lean").stdout
        require(actual == transcript, "Lean and Python disagree on the inventory or a choice")
        challenge(suite, work, transcript)

        proof = work / "proof.ndjson"
        with proof.open("w", encoding="utf-8") as out:
            suite.run(suite.bin / "leanexport", "Opening", "--", *roots, output=out)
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
    rows, occurrences = project()
    check_literals(rows, source("Opening"))
    periods, transcript = reference(rows)
    statements = claims()
    alternatives(source("Opening"))
    tools = shared()
    if lean:
        replay(tools, lean, transcript, [p["name"] for p in statements])
    return dict(
        sources=SOURCES, judgments=len(rows), occurrences=occurrences, periods=periods,
        proof=dict(lean=tools.LEAN_VERSION, commit=tools.LEAN_COMMIT, checkers=list(tools.CHECKERS),
                   axioms=sorted(tools.AXIOMS), claims=statements, controls=CONTROLS,
                   trace_sha256=sha256(transcript.encode()).hexdigest(),
                   inputs={name: sha256((HERE / name).read_bytes()).hexdigest() for name in FILES}))


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--lean", help="The pinned Lean 4.36.0 executable")
    parser.add_argument("--record", action="store_true", help="Write a new record after full proof replay")
    args = parser.parse_args()
    if args.record and not args.lean:
        parser.error("Recording requires --lean")
    data = results(args.lean)
    text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    path = HERE / "results.json"
    if args.record:
        path.write_text(text, encoding="utf-8")
    require(text == path.read_text(encoding="utf-8"), "Check the changed data, calculations or proof files")
    mode = "Lean checked" if args.lean else "Checked the offline record (Lean not run) for"
    print(f"{mode} {len(data['proof']['claims'])} claims, {data['judgments']} judgments, "
          f"{data['periods']['all']['choices']} joint choices.")


if __name__ == "__main__":
    main()
