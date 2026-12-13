"""Verify the published study offline. Supply --lean for a fresh proof replay."""

from argparse import ArgumentParser
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import re
import shutil
import sys
from tempfile import TemporaryDirectory

from documents import HERE, read, require
from readings import analyse
from source_audit import evidence

FORMAL = HERE.parent / "formal"
PINS = (
    "Liberty.lean",
    "Locks.lean",
    "Compare.lean",
    "lean-toolchain",
    "verify.py",
    "readings.py",
    "source_audit.py",
    "documents.py",
    "statutes.py",
    "evidence/manifest.json",
    "evidence/documents.json",
    "evidence/passages.json",
)
CLAIMS = {
    "witnessFits": "Every selection admits the constructed completion for either value of P.",
    "pUnanswered": "For every selection each candidate answer about P remains possible.",
    "bothCompletions": "Flipping P in any answer row leaves its admissibility unchanged.",
    "reservationInvisible": "Dropping the reservation leaves every row’s admissibility unchanged.",
    "reservationVisible": "The two express statements keep a separate trace of the reservation.",
    "impliedChange": "The summary, the direct conclusion, or the conditional together with competence establish change.",
    "impliedCompetence": "Only the summary or the conclusion on the referred question entails competence.",
    "noConverse": "Overruling and the conditional alone permit both answers on competence.",
    "fullAnswers": "Exactly five answers are fixed by all eight passages.",
    "allAnswers": "A necessary and sufficient condition identifies every selection preserving the six answers.",
    "allRecords": "A stronger condition also preserves express overruling and reservation.",
    "splitSummary": "The two summary points together do the same work as the two corresponding conclusions.",
}
# Each erroneous edition must compile far enough to break a named proof.
MUTATIONS = (
    (
        "Converse",
        "f.bridge → a.unchanged → ¬a.competent",
        "f.bridge → ¬a.unchanged → a.competent",
        "noConverse",
    ),
    (
        "Invent a fresh negative finding about P",
        "f.first → ¬a.mig",
        "f.first → ¬a.mig ∧ ¬a.p",
        "bothCompletions",
    ),
    (
        "Treat an express reservation as a fresh positive result",
        "f.second → ¬a.meg",
        "f.second → ¬a.meg ∧ (f.reserved → a.p)",
        "reservationInvisible",
    ),
    (
        "Treat competence as readiness",
        "f.minister → a.competent",
        "f.minister → a.competent ∧ a.ready",
        "fullAnswers",
    ),
    (
        "Treat revision as optional",
        "f.revision → ¬a.ready",
        "f.revision → a.ready",
        "fullAnswers",
    ),
    (
        "Erase the reservation tag",
        "(f.reserved, f.summary || f.overrule)",
        "(false, f.summary || f.overrule)",
        "reservationVisible",
    ),
    (
        "Treat an implication as an express overruling",
        "(f.reserved, f.summary || f.overrule)",
        "(f.reserved, f.bridge || f.summary || f.overrule)",
        "allRecords",
    ),
)
WEAKEN = (
    (
        "Fix the candidate answer",
        "theorem noConverse (b : Bool) :",
        "theorem noConverse (b : Bool) (_yes : b = true) :",
        "noConverse",
    ),
    (
        "Require that the reservation has already been kept",
        "theorem allRecords (f : File) :",
        "theorem allRecords (f : File) (_known : f.reserved) :",
        "allRecords",
    ),
)


def proof_library():
    sys.path.insert(0, str(FORMAL))
    try:
        spec = spec_from_file_location("proof_tools", FORMAL / "verify.py")
        tools = module_from_spec(spec)
        spec.loader.exec_module(tools)
        return tools
    finally:
        sys.path.pop(0)


def statements(code, locks):
    definitions = list(re.finditer(r"^theorem (\w+) .*? := by", code, re.M | re.S))
    require(
        [m[1] for m in definitions] == list(CLAIMS), "Review the named propositions"
    )
    require(
        not re.search(r"\b(sorry|admit|unsafe|axiom|native_decide)\b", code + locks),
        "Unexpected proof mechanism",
    )
    require(
        re.findall(r"^example : .*? :=\s*(\w+)\s*$", locks, re.M | re.S)
        == list(CLAIMS),
        "Every theorem needs a statement lock",
    )
    for _, before, after, _ in (*MUTATIONS, *WEAKEN):
        require(
            code.count(before) == 1 and before != after, "Check the negative controls"
        )
    return [
        {
            "name": "Lexfold.Liberty." + m[1],
            "statement": CLAIMS[m[1]],
            "line": code[: m.start()].count("\n") + 1,
            "lean": " ".join(m[0].removesuffix(" := by").split()),
        }
        for m in definitions
    ]


def reject_errors(suite, folder, code, locks):
    for label, old, new, claim in MUTATIONS:
        changed = code.replace(old, new)
        (folder / "Wrong.lean").write_text(changed, encoding="utf-8")
        failures = suite.compile("Wrong", expect_error=True)
        start = changed.index("theorem " + claim + " ")
        first = 1 + changed[:start].count("\n")
        last = first + changed[start:].split("\n\n")[0].count("\n")
        require(
            any(
                m["severity"] == "error" and first <= m["pos"]["line"] <= last
                for m in failures
            )
            and all(
                m["pos"]["line"] >= 1 + changed[: changed.index("theorem ")].count("\n")
                for m in failures
            ),
            f"Check diagnostic for {label}: {str(failures)[:500]}",
        )
    for label, old, new, claim in WEAKEN:
        (folder / "Weak.lean").write_text(code.replace(old, new), encoding="utf-8")
        (folder / "Require.lean").write_text(
            locks.replace("import Liberty", "import Weak"), encoding="utf-8"
        )
        require(not suite.compile("Weak"), f"Weakened theorem should prove: {label}")
        errors = suite.compile("Require", expect_error=True)
        require(
            len(errors) == 1
            and claim in errors[0]["data"]
            and "type mismatch" in errors[0]["data"].lower(),
            f"Review lock for {label}",
        )


def replay(lean, tools, claims, lines, code, locks):
    with TemporaryDirectory(prefix="lexfold-liberty-") as temp:
        folder = Path(temp)
        suite = tools.Suite(lean, folder)
        for name in ("Liberty", "Locks", "Compare"):
            shutil.copyfile(HERE / (name + ".lean"), folder / (name + ".lean"))
            require(not suite.compile(name), f"Unexpected diagnostics for {name}")
        built = suite.run(suite.lean, "--run", "Compare.lean").stdout
        require(
            built == lines,
            "Lean and Python differ on the admissible rows or express marks",
        )
        reject_errors(suite, folder, code, locks)
        print("Enumeration and all deliberate errors checked", flush=True)

        proof = folder / "proof.ndjson"
        names = [c["name"] for c in claims]
        with proof.open("w", encoding="utf-8") as out:
            suite.run(suite.bin / "leanexport", "Liberty", "--", *names, output=out)
        tools.inspect_export(proof, names)
        settings = dict(
            use_stdin=False,
            export_file_path=str(proof),
            permitted_axioms=sorted(tools.AXIOMS),
            unpermitted_axiom_hard_error=True,
            num_threads=2,
            nat_extension=True,
            string_extension=True,
        )
        (folder / "nanoda.json").write_text(json.dumps(settings), encoding="utf-8")
        for checker, arguments in tools.CHECKERS.items():
            suite.run(suite.bin / checker, *arguments)
            print(f"{checker} accepted all {len(names)} claims", flush=True)


def results(lean=None):
    tools = proof_library()
    sources = evidence()
    experiment, lines = analyse(sources)
    code = (HERE / "Liberty.lean").read_text(encoding="utf-8")
    locks = (HERE / "Locks.lean").read_text(encoding="utf-8")
    claims = statements(code, locks)
    if lean:
        replay(lean, tools, claims, lines, code, locks)
    return {
        "title": "What an overruling leaves open",
        "citation": "[2026] UKSC 16",
        "handed_down": "2026-06-02",
        "scope": "2026-12-01",
        "observed": "2026-12-13",
        "limits": (
            "A purposive test of eight selected passages. An open answer records missing "
            "entailment within this model. It does not always mean the court reserved its opinion. "
            "The separate express marks address that distinction. No individual assessment or "
            "legal conclusion is generated from facts."
        ),
        "experiment": experiment,
        "sources": sources,
        "claims": claims,
        "verification": {
            "lean": tools.LEAN_VERSION,
            "commit": tools.LEAN_COMMIT,
            "export_checkers": list(tools.CHECKERS),
            "permitted_axioms": sorted(tools.AXIOMS),
            "deliberate_errors": [{"change": m[0], "proof": m[-1]} for m in MUTATIONS],
            "weakened_theorems": [{"change": m[0], "lock": m[-1]} for m in WEAKEN],
            "sha256": {
                key: sha256((HERE / key).read_bytes()).hexdigest() for key in PINS
            },
        },
    }


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--lean", help="Lean 4.36.0 executable")
    parser.add_argument(
        "--record", action="store_true", help="Record after a full replay"
    )
    args = parser.parse_args()
    if args.record and not args.lean:
        parser.error("--record requires --lean")
    data = results(args.lean)
    target = HERE / "results.json"
    if args.record:
        target.write_text(
            json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    require(
        data == read(target), "Review the source evidence, proofs or computed results"
    )
    print(
        "Liberty study verified",
        "with Lean replay" if args.lean else "against recorded results",
        f"({len(data['claims'])} claims, {data['experiment']['comparisons']:,} comparisons)",
    )


if __name__ == "__main__":
    main()
