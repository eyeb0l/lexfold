"""Rebuild the published registers. --lean runs the proofs and compares every pair."""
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

from chronology import HERE, records, require
from crosscheck import make_table


MODULES = ["Timeline", "Decisions", "Observed", "Statements", "Trace"]
CLAIMS = {
    "certain":"Before the hearing ends under every within-day ordering means an earlier calendar date.",
    "possible":"Before or at close for at least one ordering means a date no later than that day.",
    "sharp":"Two shared choices of times attain the least and greatest counts simultaneously across a list.",
    "decreases":"If each citation leads back in time, so does every non-empty chain of citations.",
    "closed":"A set formed by a delivery cut-off contains every target reachable from an included source, with no cycles, under that ordering.",
    "advance":"If n days of lead cover all the pairs but one more day fails, the successful leads are precisely zero to n.",
    "counts":"92 ordered pairs, 97 occurrences and 51 sources. 29 pairs fall in the gap, 32 occurrences in 22 sources. Six target hearings started later.",
    "both_ends":"The bounds for a library at close of argument are 62 and 63 pairs and both are attained.",
    "all_paths":"Every chain in these records runs towards an earlier delivery of reasons.",
    "lead_time":"The largest uniform lead before hand-down is seven days, or nine after excluding the two updates.",
}
# Each mutation changes a definition and must flip the result at the given input.
CHANGES = [
    ("strict", " < ", " ≤ ", "tie"),
    ("inclusive", " ≤ ", " < ", "tie"),
    ("after", "last < ", "last ≤ ", "tie"),
    ("after", "p.citing.handed", "p.citing.handed + 1", "same"),
    ("enough", " ≤ ", " < ", "7 week"),
    ("unheard", "cited.first", "cited.handed", "week"),
    ("ordered", "cited.handed", "cited.first", "future"),
]
TIGHT = "theorem lead_time (k : Nat) :"
EVIDENCE = (
    "protocol.md", "uses.tsv", "html.json", "html_check.py", "chronology.py",
    "crosscheck.py", "verify.py", "hearings/hearings.json", "hearings/check.py",
    "paper/mentions.json", "paper/alternatives.json", "paper/receipts.json",
    "paper/reviews.tsv", "paper/verify_pdf.py", "../readings.json", "../papers.json",
    "../results.json",
)


def shared():
    path = HERE.parents[1] / "formal"
    sys.path.insert(0,str(path))
    try:
        spec = spec_from_file_location("formal_verifier",path/"verify.py")
        module = module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.pop(0)


def claims():
    result = []
    for module in MODULES:
        text = (HERE / (module+".lean")).read_text()
        require(not re.search(r"\b(sorry|admit|axiom|native_decide|unsafe|implemented_by)\b", text),
                "Audit the Lean source")
        for m in re.finditer(r"^theorem (\w+)\b", text, re.MULTILINE):
            result.append(dict(id=m[1], file=module+".lean", line=text.count("\n",0,m.start())+1,
                               meaning=CLAIMS[m[1]]))
    locks = re.findall(r"^example :.*? := (\w+)$",(HERE / "Statements.lean").read_text(),
                       re.MULTILINE|re.DOTALL)
    require([r["id"] for r in result] == list(CLAIMS) == locks, "Changed proof inventory")
    return result


def controls():
    source = (HERE / "Timeline.lean").read_text()
    statements = ["""import Timeline
open Lexfold.Timeline

private def sample (start ended issued : Nat) : Pair :=
  ⟨⟨1, 6, 7, 15⟩, ⟨2, start, ended, issued⟩, 1, false⟩

private def tie := sample 1 2 7
private def same := sample 5 6 15
private def week := sample 1 2 8
private def future := sample 4 5 16"""]
    for i,(name,old,new,witness) in enumerate(CHANGES):
        expr = re.search(rf"^def {name} .*?$",source,re.MULTILINE)[0]
        require(expr.count(old) == 1, f"Mutation site changed for {name}")
        variant = expr.replace(old,new).replace(f"def {name}", f"def m{i}")
        statements += [variant, f"example : {name} {witness} ≠ m{i} {witness} := by decide"]
    return "\n\n".join(statements)+"\n"


def replay(tools, lean, transcript):
    with TemporaryDirectory(prefix="lexfold-timeline-") as tmp:
        work = Path(tmp)
        suite = tools.Suite(lean,work)
        for name in MODULES:
            shutil.copyfile(HERE/(name+".lean"),work/(name+".lean"))
            require(not suite.compile(name), f"Unexpected diagnostics in {name}")
        actual = suite.run(suite.lean, "--run", "Trace.lean").stdout
        require(actual == transcript, "Pair-by-pair date comparison failed")
        (work/"Mutations.lean").write_text(controls())
        require(not suite.compile("Mutations"), "A changed definition needs a new witness")
        observed = (HERE/"Observed.lean").read_text()
        require(observed.count(TIGHT) == 1, "Check statement to weaken")
        weaker = observed.replace(TIGHT, "theorem lead_time (k : Nat) (_positive : 0 < k) :")
        (work/"Reduced.lean").write_text(weaker)
        locks = (HERE/"Statements.lean").read_text().replace("import Observed", "import Reduced")
        (work/"CheckReduced.lean").write_text(locks)
        require(not suite.compile("Reduced"), "Restricted statement no longer holds")
        errors = suite.compile("CheckReduced", expect_error=True)
        require(len(errors) == 1 and "lead_time" in errors[0]["data"] and
                "type mismatch" in errors[0]["data"].lower(), f"Check the weakening diagnostic {errors}")
        print("All 92 traces agree. Seven mutations and a weakened statement detected.", flush=True)

        proof = work/"proof.ndjson"
        roots = ["Lexfold.Timeline."+name for name in CLAIMS]
        with proof.open("w") as out:
            suite.run(suite.bin/"leanexport", "Observed", "--", *roots, output=out)
        tools.inspect_export(proof, roots)
        (work/"nanoda.json").write_text(json.dumps(dict(use_stdin=False, export_file_path=str(proof),
            permitted_axioms=sorted(tools.AXIOMS), unpermitted_axiom_hard_error=True,
            num_threads=2, nat_extension=True, string_extension=True)))
        for checker,args in tools.CHECKERS.items():
            jobs = ["--jobs=1"] if checker in {"con-ron","con-leche"} else []
            suite.run(suite.bin/checker, *jobs, *args)
            print(f"{checker} accepted all {len(roots)} statements", flush=True)


def results(lean=None):
    tools = shared()
    evidence = records()
    source, transcript = make_table(evidence["pairs"])
    require(source == (HERE/"Decisions.lean").read_text(), "Day table differs from cover evidence")
    proofs = claims()
    controls()
    if lean:
        replay(tools, lean, transcript)
    files = [*EVIDENCE, *(name+".lean" for name in MODULES)]
    return dict(**evidence, proof=dict(
        lean=tools.LEAN_VERSION, commit=tools.LEAN_COMMIT, checkers=list(tools.CHECKERS),
        axioms=sorted(tools.AXIOMS), claims=proofs, mutations=CHANGES,
        restriction="Excluding a uniform lead of zero days changes the statement.",
        trace_sha256=sha256(transcript.encode()).hexdigest(),
        inputs={file:sha256((HERE/file).read_bytes()).hexdigest() for file in files}))


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("--lean", help="Full path to the Lean 4.36.0 executable")
    p.add_argument("--record", action="store_true")
    args = p.parse_args()
    if args.record and not args.lean:
        p.error("A recorded run requires --lean")
    data = results(args.lean)
    text = json.dumps(data, ensure_ascii=False, indent=2)+"\n"
    out = HERE/"results.json"
    if args.record:
        out.write_text(text)
    require(text == out.read_text(), "Changed readings, chronology or proof record")
    print("Chronology verified", "with Lean" if args.lean else "offline (Lean not run)", data["dates"]["all"])
