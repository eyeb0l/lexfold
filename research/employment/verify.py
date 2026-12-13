"""Check the published record offline. Add --lean for fresh compilation and proof replay."""

from argparse import ArgumentParser
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import re
import shutil
import sys
from tempfile import TemporaryDirectory

from compare_tables import analyse
from evidence import RECEIPT, check
from workbook import HERE, digest, require

FORMAL = HERE.parent / "formal"
RECORDED = HERE / "results.json"
PINS = ("evidence/observations.json", "evidence/tool-logic.ods", "example.json", "workbook.py",
        "compare_tables.py", "evidence.py", "Corrections.lean", "Compare.lean", "Locks.lean",
        "lean-toolchain", "verify.py", "test_employment.py")
CLAIMS = {
    "pairSeparates": "The two printed contexts together distinguish all three involvement ratings.",
    "inRange": "Every summary value falls within its stated limit.",
    "allCodes": "For each scope, every allocated value has a representative record.",
    "preserves": "The representative reproduces every permitted corrected band.",
    "unique": "Records producing the same permitted bands must have the same code.",
    "sufficient": "These codes reproduce the requested results for any table using the bands.",
    "necessary": "Any successful summary for a table distinguishing all bands needs at least this many values.",
    "twoRows": "The lower bound already holds when the only required contexts are the two printed rows.",
}
WEAKEN = ("sufficient", "twoRows")
# Altering the two responses to the middle band in opposite directions still
# distinguishes all bands. Only the link to the publication catches this change.
REVERSE = ("| .medium => workerPaid", "| .medium => !workerPaid")
WRONG = {
    "Require benefits and management together": (
        "|| (r.management && !clearManagement)", "&& (r.management && !clearManagement)", "preserves"
    ),
    "Treat a single correction as no correction": (
        "| .single => !(b && m)", "| .single => !b && !m", "unique"
    ),
}


def library():
    sys.path.insert(0, str(FORMAL))
    try:
        spec = spec_from_file_location("employment_proof_tools", FORMAL / "verify.py")
        tools = module_from_spec(spec)
        spec.loader.exec_module(tools)
        # This export uses two of the three axioms in the shared verifier.
        # Narrow its exact inventory in this private module instance only.
        expected = {"propext", "Quot.sound"}
        require(expected <= tools.AXIOMS, "Check allowed axioms")
        tools.AXIOMS = expected
        return tools
    finally:
        sys.path.pop(0)


def claims(code, locks):
    require(not re.search(r"\b(sorry|admit|axiom|native_decide|unsafe)\b", code + locks),
            "Unexpected proof mechanism")
    found = list(re.finditer(r"^theorem (\w+) .*? := by", code, re.M | re.S))
    locked = re.findall(r"^example : .*? := (\w+)$", locks, re.M | re.S)
    require([m[1] for m in found] == list(CLAIMS) == locked, "Proof or lock missing")
    for before, after, *_ in [REVERSE, *WRONG.values()]:
        require(code.count(before) == 1 and before != after, "Invalid deliberate change")
    return [{"name": "Lexfold.Corrections." + m[1], "line": code.count("\n", 0, m.start()) + 1,
             "statement": CLAIMS[m[1]], "lean": " ".join(m[0].removesuffix(" := by").split())}
            for m in found]


def controls(suite, path, code, locks, expected):
    for marker, (old, new, claim) in WRONG.items():
        altered = code.replace(old, new)
        (path / "Wrong.lean").write_text(altered, encoding="utf-8")
        errors = suite.compile("Wrong", expect_error=True)
        start = altered.index("theorem " + claim + " ")
        first = 1 + altered.count("\n", 0, start)
        last = first + altered[start:].split("\n\n")[0].count("\n")
        require(errors and all(e["severity"] == "error" and e["pos"]["line"] >= first for e in errors)
                and any(e["pos"]["line"] <= last and "false" in e["data"].lower() for e in errors),
                f"Check the failing proposition for {marker}: {str(errors)[:700]}")
    weaker = code
    for name in WEAKEN:
        original = f"theorem {name} (s : Scope)"
        require(weaker.count(original) == 1, "Missing theorem to weaken")
        weaker = weaker.replace(original, original + " (_restrict : s = .fixed)")
    (path / "Weaker.lean").write_text(weaker, encoding="utf-8")
    (path / "Demand.lean").write_text(locks.replace("import Corrections", "import Weaker"),
                                     encoding="utf-8")
    require(not suite.compile("Weaker"), "Weaker statements failed to prove")
    errors = suite.compile("Demand", expect_error=True)
    require(len(errors) == len(WEAKEN) and all(
        sum(name in e["data"] and "type mismatch" in e["data"].lower() for e in errors) == 1
        for name in WEAKEN), "Weaker statement accepted or unexpected diagnostic")
    (path / "Reversed.lean").write_text(code.replace(*REVERSE), encoding="utf-8")
    for old, new in (("Locks", "ReversedLocks"), ("Compare", "ReversedCompare")):
        src = (HERE / (old + ".lean")).read_text(encoding="utf-8")
        (path / (new + ".lean")).write_text(src.replace("import Corrections", "import Reversed"),
                                            encoding="utf-8")
    for module in ("Reversed", "ReversedLocks", "ReversedCompare"):
        require(not suite.compile(module), "The transposed responses should still prove")
    wrong = suite.run(suite.lean, "--run", "ReversedCompare.lean").stdout
    altered_rows = [r.replace(",M,01,", ",M,10,") for r in expected.splitlines()]
    require(wrong.splitlines() == altered_rows and expected != wrong,
            "Transposition did not give exactly the intended counterexamples")


def replay(lean, tools, roots, code, locks, transcript):
    with TemporaryDirectory(prefix="lexfold-employment-") as scratch:
        path = Path(scratch)
        suite = tools.Suite(lean, path)
        for module in ("Corrections", "Locks", "Compare"):
            shutil.copyfile(HERE / (module + ".lean"), path / (module + ".lean"))
            require(not suite.compile(module), f"Diagnostics in {module}")
        require(suite.run(suite.lean, "--run", "Compare.lean").stdout == transcript,
                "Lean and the spreadsheet comparison differ")
        controls(suite, path, code, locks, transcript)
        print("Enumeration, deliberate errors and type checks passed", flush=True)
        proof = path / "proof.ndjson"
        with proof.open("w", encoding="utf-8") as out:
            suite.run(suite.bin / "leanexport", "Corrections", "--", *roots, output=out)
        tools.inspect_export(proof, roots)
        config = {"use_stdin": False, "export_file_path": str(proof),
                  "permitted_axioms": sorted(tools.AXIOMS), "unpermitted_axiom_hard_error": True,
                  "num_threads": 2, "nat_extension": True, "string_extension": True}
        (path / "nanoda.json").write_text(json.dumps(config), encoding="utf-8")
        for checker, args in tools.CHECKERS.items():
            suite.run(suite.bin / checker, *args)
            print(f"{checker} accepted all {len(roots)} claims", flush=True)


def results(lean=None):
    sources = json.loads(RECEIPT.read_text(encoding="utf-8"))
    require(sources["observed_utc"] == "2026-12-13", "Check observation date")
    edition = check(sources)
    data, transcript = analyse()
    code = (HERE / "Corrections.lean").read_text(encoding="utf-8")
    locks = (HERE / "Locks.lean").read_text(encoding="utf-8")
    declarations = claims(code, locks)
    tools = library()
    require((HERE / "lean-toolchain").read_bytes() == (FORMAL / "lean-toolchain").read_bytes(),
            "Mismatched version pins")
    if lean:
        replay(lean, tools, [c["name"] for c in declarations], code, locks, transcript)
    return {
        "title": "Who paid the helper?", "cutoff": "2026-12-01", "observed": sources["observed_utc"],
        "limits": ("HMRC's April 2025 published CEST logic. No deployment, individual case, "
                   "frequency or legal status is inferred. The storage result concerns a "
                   "hypothetical complete record and only the stated corrections."),
        "study": data, "tribunal_comparison_characters": edition, "sources": sources["sources"],
        "claims": declarations,
        "verification": {"lean": tools.LEAN_VERSION, "commit": tools.LEAN_COMMIT,
                         "checkers": list(tools.CHECKERS), "axioms": sorted(tools.AXIOMS),
                         "weaker_claims": list(WEAKEN), "rejected_changes": list(WRONG),
                         "reversal_passes_proofs_but_changes_rows": transcript.count(",M,01,"),
                         "files_sha256": {f: digest((HERE / f).read_bytes()) for f in PINS}},
    }


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--lean", help="Path to the pinned Lean 4.36.0 executable")
    parser.add_argument("--record", action="store_true", help="Replace the deterministic study record")
    args = parser.parse_args()
    if args.record and not args.lean:
        parser.error("Recording requires the full Lean replay")
    rebuilt = json.dumps(results(args.lean), indent=2, ensure_ascii=False) + "\n"
    if args.record:
        RECORDED.write_text(rebuilt, encoding="utf-8")
    require(rebuilt == RECORDED.read_text(encoding="utf-8"), "The published record differs")
    print("Employment study verified", "with fresh proof replay" if args.lean else "against recorded proofs")


if __name__ == "__main__":
    main()
