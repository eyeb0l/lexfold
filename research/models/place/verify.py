"""Verify the fixed study offline. Supply --lean to rebuild and challenge the proofs."""

import argparse
import json
from hashlib import sha256
from pathlib import Path

import external
import proofs
import sources
from experiments import require, run

HERE = Path(__file__).resolve().parent
FILES = (
    "Place.lean", "Claims.lean", "Locks.lean", "Replay.lean", "lean-toolchain",
    "collect.py", "experiments.py", "external.py", "proofs.py", "sources.py", "verify.py",
    "test_place.py", "studies.json", "mutations.json", "evidence/manifest.json",
    "evidence/external.json", "evidence/guidance.json.gz", "essay.md", "README.md",
)
# Each editorial example has a concrete row. This locks its encoded result.
# Whether the facts justify those inputs remains a separate editorial question.
EXAMPLES = {
    "The payer is someone else": ("D,2,1,1,0,1,10,12000,10,39", "-,-,-,1,0,0"),
    "The evidence is incomplete": ("D,2,1,1,2,1,10,12000,10,39", "?,?,?,1,0,0"),
    "The agreement crosses commencement": ("D,2,1,1,1,1,10,12000,10,39", "10,10,10,1,12000,12000"),
    "A licence outside the housing rule": ("D,2,0,1,1,1,10,12000,10,39", "x,x,x,1,0,0"),
    "The old reference survives in one place": (
        "P,1,6,1,1,1,2,1,2,3,4,1,1,1,5,1,1,4", "1,1,1,1,1,1,0"),
    "The second route hides the error": (
        "P,1,6,1,1,1,2,1,1,3,4,1,1,0,5,1,0,4", "1,1,1,1,1,1,0"),
    "The grant came second": (
        "P,1,5,1,1,1,0,1,1,2,3,1,2,0,4,1,0,5", "1,1,1,?,?,1,0"),
    "The new text starts tomorrow": (
        "P,1,6,1,1,1,2,1,2,3,4,1,1,0,5,1,0,4", "1,1,1,1,1,1,0"),
}


def publication(rows, types):
    studies = json.loads((HERE / "studies.json").read_text(encoding="utf-8"))
    require([s["draft"] for s in studies] == list(sources.DRAFT_HASHES), "Unexpected study set")
    require([c["name"] for s in studies for c in s["claims"]] == list(types),
            "Published claims and locked propositions differ")
    require([e["label"] for s in studies for e in s["examples"]] == list(EXAMPLES),
            "Every example must identify a comparison")
    for key, (query, response) in EXAMPLES.items():
        require(rows.get(query) == response, f"Example mismatch for {key}")
    essay = (HERE / "essay.md").read_text(encoding="utf-8")
    for url in [s["url"] for s in external.PDFS.values()] + [
            external.ENFORCEMENT["url"], external.READING["url"], external.READING["context_url"],
            "changes.html", "HOU-D1.html", "PLN-D1.html", "rules.html", "boundaries.html"]:
        require("](" + url in essay, f"Missing chapter reference {url}")
    return studies


def data():
    source_record = sources.check()
    types = proofs.declarations()
    tests = proofs.mutations(types)
    rows, experiments = run()
    studies = publication(rows, types)
    files = {name: sha256((HERE / name).read_bytes()).hexdigest() for name in FILES}
    return {
        "baseline": sources.BASE,
        "comparison": sources.LATER,
        "observed": "2026-12-13",
        "studies": studies,
        "verification": {
            "lean": proofs.VERSION, "commit": proofs.COMMIT, "checkers": proofs.CHECKERS,
            "permitted_axioms": proofs.AXIOMS, "claims": len(types), "comparisons": len(rows),
            "mutations": len(tests), "weaker_claims": list(proofs.WEAKEN),
            "malformed_rows": len(proofs.INVALID), "files_sha256": files,
        },
        "sources": source_record,
        "experiments": experiments,
        "examples": {label: {"query": q, "response": r} for label, (q, r) in EXAMPLES.items()},
        "propositions": types,
        "negative_controls": [{k: t[k] for k in ("claim", "change", "term", "before", "after")}
                              for t in tests],
    }, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", metavar="EXECUTABLE", help="Run the pinned Lean release")
    parser.add_argument("--record", action="store_true", help="Write results after a full run")
    args = parser.parse_args()
    if args.record and not args.lean:
        parser.error("--record requires --lean")
    record, rows = data()
    output = HERE / "results.json"
    encoded = (json.dumps(record, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    if not args.record:
        require(output.read_bytes() == encoded, "Place study differs from the frozen results")
    print(f"Checked {len(record['sources']['xml_sha256'])} archived XML files, "
          f"both drafts and {len(rows):,} Python answers.", flush=True)
    if not args.lean:
        print("The frozen record matches. Lean and fresh external checks did not run.")
        return
    proofs.run(args.lean, rows)
    if args.record:
        output.write_bytes(encoded)
    print(f"Verified {len(record['propositions'])} propositions. "
          "No live sources were requested.")


if __name__ == "__main__":
    main()
