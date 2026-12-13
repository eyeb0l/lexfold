"""Rebuild the Brown v Ridley verification record without contacting any publisher."""

import json
import re
import shutil
import sys
from argparse import ArgumentParser
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from tempfile import TemporaryDirectory

from case_sources import HERE, read, references, require, sources
from enumeration import (
    compare,
    compressed_families,
    formatted,
    interactive,
    uncertain_ranges,
)
from mutants import WEAKEN, weak_program, witnesses

FORMAL = HERE.parent / "formal"
FILES = (
    "Boundary.lean",
    "Statements.lean",
    "Compare.lean",
    "capture_clml.py",
    "case_sources.py",
    "enumeration.py",
    "mutants.py",
    "verify.py",
    "evidence/manifest.json",
    "court.json",
    "references.json",
    "interactive.json",
)
CLAIMS = {
    "a_implies_b": "Every history satisfying A satisfies B.",
    "extreme_files": "The least and greatest completions both respect the record.",
    "neither_possible": "Both tests can fail exactly when no complete span is supported.",
    "both_possible": "Both can succeed exactly when the final span has no known failure.",
    "split_possible": "A possible span and a free final fact outside it suffice for B alone.",
    "split_forced": "A supported span and a known final failure are necessary and sufficient.",
    "minimal_evidence": "Exactly one final failure and an inclusion-minimal positive span remain.",
    "refine_record": "Adding consistent information cannot make a previously impossible split possible.",
    "finite_spans": "Lists of labels present exactly the specified finite family of spans.",
    "outside_exact": "A fact lies outside a finite span exactly when it differs from every label in it.",
    "finite_exact": "The executable returns exactly all possible pairs for every finite presentation.",
    "three_blocks": "Under the stated overlap assumptions the two end spans suffice.",
    "shared_unknown": "A shared unknown can allow both and neither while excluding B alone.",
    "single_loss": "With a single loss, B alone holds between the two landmarks.",
    "uncertain_loss": "For a range of possible cuts the endpoints determine possibility and certainty.",
    "compression_exact": "Exactly which candidate spans can be omitted while preserving B on every completion.",
    "truncation": "Keeping only the final decade computes A and preserves B exactly where no split is possible.",
}


def verifier():
    sys.path.insert(0, str(FORMAL))
    try:
        spec = spec_from_file_location("lexfold_proof_tools", FORMAL / "verify.py")
        module = module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.pop(0)


def declarations(program):
    require(
        not re.search(r"\b(sorry|admit|axiom|native_decide|unsafe)\b", program),
        "Audit proof source",
    )
    starts = list(re.finditer(r"^theorem (\w+)\b", program, re.MULTILINE))
    locks = (HERE / "Statements.lean").read_text()
    locked = re.findall(r"^example :.*? := (\w+)$", locks, re.MULTILINE | re.DOTALL)
    require(
        [m[1] for m in starts] == list(CLAIMS) == locked,
        "Claim, declaration or statement lock differs",
    )
    return [
        {
            "name": "Lexfold.Boundary." + m[1],
            "line": program.count("\n", 0, m.start()) + 1,
            "meaning": CLAIMS[m[1]],
        }
        for m in starts
    ]


def negative_controls(suite, work, program, examples):
    (work / "Counterexamples.lean").write_text(examples)
    require(not suite.compile("Counterexamples"), "Failed concrete witnesses")
    (work / "Weak.lean").write_text(weak_program(program))
    locks = (HERE / "Statements.lean").read_text().replace("import Boundary", "import Weak")
    (work / "RequireFull.lean").write_text(locks)
    require(not suite.compile("Weak"), "Weaker propositions should still prove")
    errors = suite.compile("RequireFull", expect_error=True)
    require(
        len(errors) == len(WEAKEN)
        and all(
            sum(name in e["data"] and "type mismatch" in e["data"].lower() for e in errors) == 1
            for name in WEAKEN
        ),
        f"Unexpected weakened-statement diagnostics: {errors}",
    )


def replay(lean, tools, roots, program, examples, transcript):
    with TemporaryDirectory(prefix="lexfold-boundary-") as scratch:
        work = Path(scratch)
        suite = tools.Suite(lean, work)
        for module in ("Boundary", "Statements", "Compare"):
            shutil.copyfile(HERE / (module + ".lean"), work / (module + ".lean"))
            require(not suite.compile(module), f"Diagnostics in {module}")
        actual = suite.run(suite.lean, "--run", "Compare.lean").stdout
        require(actual == transcript, "Python and Lean results differ")
        negative_controls(suite, work, program, examples)
        print("Lean evaluation, counterexamples and statement controls passed", flush=True)
        export = work / "proof.ndjson"
        with export.open("w", encoding="utf-8") as output:
            suite.run(suite.bin / "leanexport", "Boundary", "--", *roots, output=output)
        tools.inspect_export(export, roots)
        config = {
            "use_stdin": False,
            "export_file_path": str(export),
            "permitted_axioms": sorted(tools.AXIOMS),
            "unpermitted_axiom_hard_error": True,
            "num_threads": 2,
            "nat_extension": True,
            "string_extension": True,
        }
        (work / "nanoda.json").write_text(json.dumps(config))
        for checker, args in tools.CHECKERS.items():
            suite.run(suite.bin / checker, *args)
            print(f"{checker} accepted all {len(roots)} statements", flush=True)


def results(lean=None, html=None, pdf=None, tribunal=None, guide=None):
    provenance = sources(html, pdf)
    provenance.update(references(tribunal, guide))
    counts, transcript = compare()
    table = interactive()
    require((HERE / "interactive.json").read_text() == formatted(table), "Lookup changed")
    program = (HERE / "Boundary.lean").read_text()
    claims = declarations(program)
    cases, examples = witnesses(program)
    weak_program(program)
    tools = verifier()
    if lean:
        replay(lean, tools, [c["name"] for c in claims], program, examples, transcript)
    return {
        "title": "Which ten years count?",
        "jurisdiction": "England and Wales",
        "source": "Land Registration Act 2002, Schedule 6, paragraph 5(4)(c)",
        "question": "When can the belief requirement pass under B and fail under A?",
        "disposition": "Appeal allowed. First-tier Tribunal decision restored.",
        "treatment": {
            "earlier": "Zarb v Parry [2011] EWCA Civ 1306",
            "rejected": "The assumption that the period of reasonable belief must end on the relevant date.",
            "open": "Whether the earlier assumption bound the tribunals.",
            "pinpoints": [6, 38, 39, 40, 41, 45],
        },
        "limits": [
            "A fixed period of qualifying possession, attribution and eligible spans are inputs.",
            "A asks for the final span. B accepts any qualifying span, including the final one.",
            "Missing facts are independent except for repeated uses of the same label.",
            "The separate single-loss analysis instead links all facts through one uncertain cut.",
            "The model determines neither how evidence is weighed nor entitlement to registration.",
        ],
        "lean": tools.LEAN_VERSION,
        "commit": tools.LEAN_COMMIT,
        "checkers": list(tools.CHECKERS),
        "axioms": sorted(tools.AXIOMS),
        "claims": claims,
        "comparisons": counts,
        "single_loss": uncertain_ranges(),
        "compression": compressed_families(),
        "counterexamples": cases,
        "weakened": [x[2] for x in WEAKEN.values()],
        "sources": provenance,
        "interactive": table,
        "sha256": {f: sha256((HERE / f).read_bytes()).hexdigest() for f in FILES},
    }


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--lean", help="Path to the pinned Lean 4.36.0 executable")
    parser.add_argument("--court-html", type=Path, help="Frozen UKSC HTML page")
    parser.add_argument("--court-pdf", type=Path, help="Frozen UKSC PDF judgment")
    parser.add_argument("--tribunal-pdf", type=Path, help="Lands Chamber PDF")
    parser.add_argument("--guide-html", type=Path, help="Practice guide 4 HTML")
    parser.add_argument(
        "--record", action="store_true", help="Replace the checked verification record"
    )
    opts = parser.parse_args()
    if bool(opts.court_html) != bool(opts.court_pdf):
        parser.error("Supply --court-html and --court-pdf together")
    if opts.record and not (
        opts.lean and opts.court_html and opts.tribunal_pdf and opts.guide_html
    ):
        parser.error("Recording requires all four source files and the full Lean replay")
    output = HERE / "results.json"
    rebuilt = results(
        opts.lean, opts.court_html, opts.court_pdf, opts.tribunal_pdf, opts.guide_html
    )
    if opts.record:
        output.write_text(formatted(rebuilt), encoding="utf-8")
    require(rebuilt == read(output), "Recorded study differs from the rebuilt study")
    print(
        "Boundary study verified",
        "with proof replay" if opts.lean else "against recorded proofs",
        "and both court editions" if opts.court_html else "and retained source receipts",
    )


if __name__ == "__main__":
    main()
