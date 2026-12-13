"""Recompute the issue ledger. Recheck the local court files and Lean proofs on request."""
from __future__ import annotations

import argparse
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import re
import shutil
import sys
from tempfile import TemporaryDirectory

from ledger import summarise
from page_map import CITATION, HERE, TRIAL, mapping, metadata, originals, read, require

MODULES = ("Assent", "Statements", "Trace")
CLAIMS = {
    "guaranteed": "Exactly when every completion gives a strict majority.",
    "possible": "Exactly when some completion gives a strict majority.",
    "exhaustive": "Every assignment to the three seats appears once.",
    "distribution": "Of 27 assignments, 1 favours enforcement, 7 favour a remedy and 19 give neither.",
    "identification": "Enforcement has a majority only in the recorded assignment, and does then.",
    "insufficient": "The order and four writers’ preferences alone cannot classify every assignment.",
    "each_join_matters": "Every remaining completion favours enforcement exactly when all three joins are known.",
    "reported": "Selected panel counts follow from the entered opinions and agreements.",
    "reversal": "Reading paragraph 48 as adopting the alternative reverses the preference.",
    "profit_share": "Counting applications inferred from more general statements takes two to seven.",
    "decisive_application": "Only the inference from Briggs determines whether that support reaches four.",
}
PROTOCOL = "afa495a8a29d0979ca4e11ae7dacce3453f323d7e761a1beebcb034b8576095e"


def shared():
    directory = HERE.parents[2] / "formal"
    sys.path.insert(0, str(directory))
    try:
        spec = spec_from_file_location("formal_verifier", directory / "verify.py")
        module = module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.pop(0)


def source(module):
    return (HERE / (module + ".lean")).read_text(encoding="utf-8")


def locked():
    return re.findall(r"^example : (.*?) := (\w+)$", source("Statements"), re.M | re.S)


def inventory(table):
    for name in MODULES:
        body = source(name)
        require(not re.search(r"\b(sorry|admit|axiom|native_decide|unsafe|implemented_by)\b", body)
                and re.findall("^import .*", body, re.M) == [
                    "import Init" if name == "Assent" else "import Assent"], "Audit Lean source " + name)
    body = source("Assent")
    require(body.count("-- BEGIN READINGS") == body.count("-- END READINGS") == 1 and
            "-- BEGIN READINGS\n" + table + "-- END READINGS" in body, "Different Lean inputs")
    found = {m[1]: body.count("\n", 0, m.start()) + 1
             for m in re.finditer(r"^theorem (\w+)\b", body, re.M)}
    require(list(found) == list(CLAIMS) == [name for st, name in locked()], "Check theorem list")
    return [dict(name=name, line=line, claim=CLAIMS[name]) for name, line in found.items()]


def controls(suite, work):
    text = source("Assent")
    site = "def duty : Opinions := ⟨.yes, .no, .no, .reserved⟩"
    require(text.count(site) == 1, "Locate duty attribution")
    changed = text.replace(site, site.replace(".yes", ".no"))
    (work / "Misread.lean").write_text(changed, encoding="utf-8")
    errors = suite.compile("Misread", expect_error=True)
    start = changed[:changed.index("theorem reported :")].count("\n") + 1
    stop = changed[:changed.index("def lostCondition")].count("\n") + 1
    require(any(m["severity"] == "error" and start <= m["pos"]["line"] < stop
                and "false" in m["data"] for m in errors), "Mutation missed the panel totals")
    # A failed proof alone could be a tactic failure. Retain the changed definitions,
    # then actually prove both the contrary count and the negation of the locked claim.
    statement, = [st for st, name in locked() if name == "reported"]
    witness = (changed.split("theorem exhaustive :")[0]
               + "example : (panel duty).count .no = 6 ∧ majority (panel duty) = .remedy := by decide\n"
               + "example : ¬ (" + statement + ") := by decide\nend Lexfold.Assent\n")
    (work / "Witness.lean").write_text(witness, encoding="utf-8")
    require(not suite.compile("Witness"), "Failed to verify contrary result")

    site = "theorem reported :"
    require(text.count(site) == 1, "Locate reported theorem")
    (work / "Reduced.lean").write_text(text.replace(site, "theorem reported (_extra : True) :"))
    (work / "Checks.lean").write_text(source("Statements").replace("import Assent", "import Reduced"))
    require(not suite.compile("Reduced"), "Weaker theorem failed")
    errors = suite.compile("Checks", expect_error=True)
    require(len(errors) == 1 and "reported" in errors[0]["data"]
            and "type mismatch" in errors[0]["data"].lower(), "Weakening escaped type check")


def replay(tools, lean, transcript):
    with TemporaryDirectory(dir=HERE, prefix="issue-check-") as scratch:
        work = Path(scratch)
        suite = tools.Suite(lean, work)
        for module in MODULES:
            shutil.copyfile(HERE / (module + ".lean"), work / (module + ".lean"))
            require(not suite.compile(module), "Unexpected messages from " + module)
        require(suite.run(suite.lean, "--run", "Trace.lean").stdout == transcript,
                "Lean and Python disagree")
        controls(suite, work)
        print(f"{len(transcript.splitlines())} comparisons and two adverse changes checked.", flush=True)
        roots = ["Lexfold.Assent." + name for name in CLAIMS]
        proof = work / "proof.ndjson"
        with proof.open("w") as output:
            suite.run(suite.bin / "leanexport", "Assent", "--", *roots, output=output)
        tools.inspect_export(proof, roots)
        (work / "nanoda.json").write_text(json.dumps(dict(
            use_stdin=False, export_file_path=str(proof), permitted_axioms=sorted(tools.AXIOMS),
            unpermitted_axiom_hard_error=True, num_threads=2, nat_extension=True, string_extension=True)))
        for checker, args in tools.CHECKERS.items():
            jobs = ["--jobs=1"] if checker in {"con-ron", "con-leche"} else []
            suite.run(suite.bin / checker, *jobs, *args)
            print(f"{checker} accepted the export", flush=True)


def build(lean=None, archive=None):
    entry, paragraphs, html, pdf = metadata()
    lengths = read(HERE / "lengths.json")
    pages = mapping(lengths, entry, paragraphs, html, pdf)
    if archive:
        require(originals(archive / "observed" / html["receipt"]["file"],
                          archive / "editions" / pdf["document"]["file"],
                          html, pdf, paragraphs) == lengths, "Different court editions or alignment")
        print("HTML and both PDF extractions agree after normalisation.", flush=True)
    register, table, transcript = summarise(entry, read(HERE / "positions.json"))
    claims = inventory(table)
    tools = shared()
    files = ["protocol.md", "positions.json", "lengths.json", "ledger.py", "page_map.py",
             "verify.py", "test_issues.py", "../../../formal/verify.py", *(m + ".lean" for m in MODULES)]
    hashes = {name: sha256((HERE / name).read_bytes()).hexdigest() for name in files}
    require(hashes["protocol.md"] == PROTOCOL, "Check the protocol")
    if lean:
        replay(tools, lean, transcript)
    return dict(citation=CITATION, html=html["receipt"], pdf=pdf["document"],
                sequence_sha256=lengths["sequence_sha256"], characters=lengths["characters"],
                trial_numbers={str(n): v for n, v in TRIAL.items()}, pages=pages, **register,
                proof=dict(lean=tools.LEAN_VERSION, commit=tools.LEAN_COMMIT, claims=claims,
                           checkers=list(tools.CHECKERS), axioms=sorted(tools.AXIOMS),
                           controls=["Reverse Briggs’s preference and prove the changed count.",
                                     "Add an extra premise to the panel theorem."],
                           observations=len(transcript.splitlines()),
                           trace_sha256=sha256(transcript.encode()).hexdigest(), inputs=hashes))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", help="Run Lean and the export checkers")
    parser.add_argument("--originals", type=Path, help="Directory containing observed/ and editions/")
    parser.add_argument("--record", action="store_true", help="Replace results after both replays")
    args = parser.parse_args()
    if args.record and not (args.lean and args.originals):
        parser.error("--record requires both --lean and --originals")
    result = build(args.lean, args.originals)
    rendered = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
    target = HERE / "results.json"
    if args.record:
        target.write_text(rendered, encoding="utf-8")
    require(rendered == target.read_text(encoding="utf-8"), "Issue register or proof inputs changed")
    print(f"{result['readings']} readings checked across {len(result['support'])} propositions.")
    if not args.lean:
        print("Used recorded Lean evidence. No proof replay.")
    if not args.originals:
        print("Used recorded edition lengths. No re-extraction.")
