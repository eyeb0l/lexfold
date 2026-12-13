"""Rebuild the quotation register. With --lean, replay the proofs and negative controls."""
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

from ledger import HERE, encode, extract, partition, require, results

MODULES = ("Quotation", "Statements", "Trace")
CLAIMS = {
    "lower": "Each opposing pair costs at least one mistaken classification or two referrals.",
    "attain": "On a separated panel a lookup rule can attain every point on the bound.",
    "needed": "Exact agreement classification is possible precisely when the same-block bit is recoverable.",
    "keep_block": "Keeping the source block suffices for the scope comparison on every panel.",
    "counts": "140 marks, 81 agreements with the recorded scope readings, 136 inside readings.",
    "numbers": "Without the paragraph, twice the mistakes plus referrals is at least 74. The bound is sharp.",
    "with_words": "With the marked unit, twice the mistakes plus referrals is at least 62. The bound is sharp.",
}


def shared():
    folder = HERE.parents[2]/"formal"
    sys.path.insert(0, str(folder))
    try:
        spec = spec_from_file_location("formal_verifier", folder/"verify.py")
        module = module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.pop(0)


def source(module):
    return (HERE/(module+".lean")).read_text(encoding="utf-8")


def claims(table):
    for name in MODULES:
        require(not re.search(r"\b(sorry|admit|axiom|native_decide|unsafe|implemented_by)\b", source(name)),
                "Audit Lean source " + name)
    text = source("Quotation")
    require(re.findall(r"^import .*", text, re.M) == ["import Init"], "Check imports")
    require(text.count("-- BEGIN DATA") == text.count("-- END DATA") == 1 and
            "-- BEGIN DATA\n" + table + "-- END DATA" in text, "Lean observations changed")
    found = [dict(id=m[1], file="Quotation.lean", line=text.count("\n", 0, m.start()) + 1, meaning=CLAIMS[m[1]])
             for m in re.finditer(r"^theorem (\w+)\b", text, re.M)]
    locked = re.findall(r"^example :.*? := (\w+)$", source("Statements"), re.M | re.S)
    require([r["id"] for r in found] == list(CLAIMS) == locked, "Proof inventory or statement checks")
    return found


def controls(suite, work):
    text = source("Quotation")
    # Give the more informed rule the source block instead of the paragraph.
    # Opposing pairs can now be distinguished. Their old lower bound must fail.
    old = "(r.key, r.paragraph)"
    require(text.count(old) == 1, "Feature mutation site")
    (work/"Revealed.lean").write_text(text.replace(old, "(r.key, r.sourceBlock)"))
    errors = suite.compile("Revealed", expect_error=True)
    require(len(errors) == 1 and "opposed" in errors[0]["data"] and "extended" in errors[0]["data"],
            f"Unexpected result for the revealed source block {errors}")
    # An extra premise changes the theorem's type even if its proof still works.
    site = "theorem with_words :"
    require(text.count(site) == 1, "Statement mutation site")
    (work/"Reduced.lean").write_text(text.replace(site, "theorem with_words (_known : True) :"))
    (work/"CheckReduced.lean").write_text(source("Statements").replace("import Quotation", "import Reduced"))
    require(not suite.compile("Reduced"), "Weaker version failed")
    errors = suite.compile("CheckReduced", expect_error=True)
    require(len(errors) == 1 and "with_words" in errors[0]["data"] and
            "type mismatch" in errors[0]["data"].lower(), f"Unexpected weakening diagnostic {errors}")


def replay(tools, lean, transcript):
    with TemporaryDirectory(prefix="lexfold-quotations-") as tmp:
        work = Path(tmp)
        suite = tools.Suite(lean, work)
        for name in MODULES:
            shutil.copyfile(HERE/(name+".lean"), work/(name+".lean"))
            require(not suite.compile(name), "Unexpected diagnostics in " + name)
        actual = suite.run(suite.lean, "--run", "Trace.lean").stdout
        require(actual == transcript, "The 140 observations or comparisons differ")
        controls(suite, work)
        print("All 140 traces agree. Detected the revealed source block and the weakened statement.", flush=True)
        proof = work/"proof.ndjson"
        roots = ["Lexfold.Quotation." + name for name in CLAIMS]
        with proof.open("w") as out:
            suite.run(suite.bin/"leanexport", "Quotation", "--", *roots, output=out)
        tools.inspect_export(proof, roots)
        (work/"nanoda.json").write_text(json.dumps(dict(use_stdin=False, export_file_path=str(proof),
            permitted_axioms=sorted(tools.AXIOMS), unpermitted_axiom_hard_error=True,
            num_threads=2, nat_extension=True, string_extension=True)))
        for checker, args in tools.CHECKERS.items():
            jobs = ["--jobs=1"] if checker in {"con-ron", "con-leche"} else []
            suite.run(suite.bin/checker, *jobs, *args)
            print(f"{checker} accepted all {len(roots)} statements", flush=True)


def build(lean=None):
    import crosscheck

    rows = extract()
    cells, pairs = partition(rows)
    crosscheck.check(rows, pairs)
    require({p["disagree"] for p in pairs} == {c for c, r in rows.items() if r.get("same_words_local")},
            "Recheck the relation between pairs and identical local wording")
    table, trace = encode(rows, cells)
    inventory = claims(table)
    tools = shared()
    if lean:
        replay(tools, lean, trace)
    files = ["../survey.json.gz", "../views.json", "../readings/passages.jsonl",
             "../readings/print.tsv", "../readings/second.tsv", "../panel.py", "../survey.py",
             "ledger.py", "crosscheck.py", "verify.py", "test_model.py", "../../../formal/verify.py",
             *(m + ".lean" for m in MODULES)]
    acts = sorted({r["act"] for r in rows.values()})
    files.extend("../../evidence/" + act.replace("/", "-") + "-enacted.xml.gz" for act in acts)
    return dict(**results(rows, pairs), proof=dict(
        lean=tools.LEAN_VERSION, commit=tools.LEAN_COMMIT, checkers=list(tools.CHECKERS),
        axioms=sorted(tools.AXIOMS), claims=inventory,
        controls=["Reveal the source block instead of the source paragraph.",
                  "Add an extra premise to the final theorem."],
        trace_sha256=sha256(trace.encode()).hexdigest(),
        inputs={name: sha256((HERE/name).read_bytes()).hexdigest() for name in files}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", help="Path to the pinned Lean executable")
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    if args.record and not args.lean:
        parser.error("Recording requires --lean")
    data = build(args.lean)
    text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    out = HERE/"results.json"
    if args.record:
        out.write_text(text, encoding="utf-8")
    require(text == out.read_text(encoding="utf-8"), "Changed panel, readings or proofs")
    print("Quotation register verified", "with Lean" if args.lean else "offline (Lean not run)", data["counts"])
