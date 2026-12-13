"""Check the published chronology, optionally rebuilding every Lean proof and replay."""

import csv
import json
import re
import sys
from argparse import ArgumentParser

# Avoid leaving caches in the other studies when importing the shared checker.
sys.dont_write_bytecode = True
import calendars
import proofs
import sources
from proofs import HERE, require
from sources import digest

PINS = (
    "lean-toolchain",
    "Rules.lean",
    "Claims.lean",
    "Locks.lean",
    "Replay.lean",
    "Witnesses.lean",
    "studies.json",
    "essay.md",
    "mutations.json",
    "capture.py",
    "sources.py",
    "calendars.py",
    "proofs.py",
    "verify.py",
    "evidence/manifest.json",
    "evidence/publications.json",
    "../../work/verify_rules.py",
    "../../information/test_refactors.py",
    "../../formal/verify.py",
)


def studies(data, comparison):
    examples = json.loads((HERE / "studies.json").read_bytes())
    records = {r["trigger_date"]: r for r in csv.DictReader(data.decode("ascii").splitlines())}
    types = proofs.declarations()
    require([s["draft"] for s in examples] == list(sources.DRAFTS), "Check study order")
    require(
        [c["name"] for s in examples for c in s["claims"]]
        == [proofs.PREFIX + key for key in types],
        "Claim and theorem inventory differs",
    )
    for s in examples:
        s["draft_text_sha256"] = sources.DRAFTS[s["draft"]][1]
        for claim in s["claims"]:
            item = types[claim["name"].removeprefix(proofs.PREFIX)]
            claim.update(line=item["line"], lean=item["lean"])
        for case in s["examples"]:
            trigger, checks = case.pop("check")
            require(
                checks and all(records[trigger][name] == value for name, value in checks.items()),
                f"Example no longer matches: {case['label']}",
            )
    period = comparison["periods"][0]
    require(
        period["starts"] == 365
        and 365 - period["claim_after_post"]["0"] == 112
        and 365 - period["late_with_40_elapsed"]["0"] == 82
        and 365 - period["ew_only_early_by"]["0"] == 224,
        "Recheck the published counts for 2025",
    )
    text = (HERE / "essay.md").read_text(encoding="utf-8")
    links = set(re.findall(r"\]\(([^)]+)\)", text))
    for url in (
        "downloads/clock-dates.csv",
        "downloads/Clocks.lean",
        "downloads/clocks.json",
        "CJ-D1.html",
        "DR-INF-01.html",
        "changes.html",
    ):
        require(url in links, "Missing reader link " + url)
    for key, url in sources.PUBLISHERS.items():
        if key in sources.PAGES:
            url += "#page=" + str(sources.PAGES[key][0])
        elif key.endswith(".xhtml"):
            url = url.removesuffix("/data.xml")
        require(
            any(link.split("#")[0] == url or link == url for link in links),
            "Missing publication link " + url,
        )
    return examples


def evidence():
    runner = proofs.tools()
    report, holiday_sets, notices, direction = sources.check()
    comparison, rows, data = calendars.compare(holiday_sets, notices, direction)
    tests = json.loads((HERE / "mutations.json").read_bytes())
    require(
        len(tests) == 6 and all(t["before"] != t["after"] for t in tests), "Missing counterexample"
    )
    for name in ("Rules.lean", "Claims.lean", "Locks.lean", "Witnesses.lean"):
        require(
            not re.search(
                r"\b(sorry|admit|axiom|native_decide|unsafe)\b",
                (HERE / name).read_text(encoding="utf-8"),
            ),
            "Review proof declarations in " + name,
        )
    result = {
        "studies": studies(data, comparison),
        "baseline": sources.DATES[0],
        "comparison_date": sources.DATES[1],
        "lean": runner.LEAN_VERSION,
        "commit": runner.LEAN_COMMIT,
        "checkers": list(runner.CHECKERS),
        "axioms": sorted(runner.AXIOMS),
        "sources": report,
        "comparisons": comparison,
        "verification": {
            "claims": len(proofs.declarations()),
            "replay_rows": len(rows),
            "malformed_rows": len(proofs.INVALID),
            "weaker_claims": list(proofs.WEAKEN),
        },
        "counterexamples": [
            {k: m[k] for k in ("change", "claim", "term", "before", "after")} for m in tests
        ],
        "sha256": {name: digest((HERE / name).read_bytes()) for name in PINS},
    }
    return result, rows, data


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument(
        "--lean", metavar="EXECUTABLE", help="Use the complete Lean 4.36.0 distribution"
    )
    parser.add_argument("--record", action="store_true", help="Re-pin after a full successful run")
    args = parser.parse_args()
    if args.record and not args.lean:
        parser.error("--record requires --lean")
    result, rows, data = evidence()
    body = (json.dumps(result, indent=2, ensure_ascii=False) + "\n").encode()
    output = HERE / "results.json"
    dates = HERE / "dates.csv"
    if args.lean:
        proofs.run(args.lean, rows)
    if args.record:
        output.write_bytes(body)
        dates.write_bytes(data)
    require(dates.read_bytes() == data, "Dated comparisons differ from the edition")
    require(output.read_bytes() == body, "Study differs from the recorded run")
    scope = "including fresh Lean replay" if args.lean else "against recorded proofs"
    print(
        f"Clocks checked {scope}. {len(rows):,} comparison rows and {len(data.splitlines()) - 1} dates."
    )


if __name__ == "__main__":
    main()
