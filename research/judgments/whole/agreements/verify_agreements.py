"""Check coverage and locations of the comparison. No code determines legal overlap."""
from __future__ import annotations

from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from locations import verify as locations
    from locations.locate import extract
finally:
    sys.path.pop(0)

require = locations.require
CRITERIA = "8482f4ccc47bb5a7cdf6cc36f0dbcbbbd5b99d1ae996674979c16a5ecd26d076"
FIELDS = {"citation", "case", "overlap", "authority", "why", "pin", "additional"}
# Paragraph outside both readings. Physical page and context digest obtained
# separately by passing the additional paragraph through the location check.
EXTRA = {("[2025] UKSC 33", 197):
         (65, "490f33c0e5ea845d9687d6c0d8b5f9e8fa1a13d3ab8b1a633068ab9dfbbf2133")}


def inputs():
    require(sha256((HERE / "criteria.md").read_bytes()).hexdigest() == CRITERIA,
            "Comparison criteria changed")
    cases = locations.cohort()
    data = locations.check(cases, locations.load(locations.HERE / "results.json"))
    return {case["web"]["citation"]: (case, record)
            for case, record in zip(cases, data["records"], strict=True)
            if case["web"]["answer"] == case["paper"]["answer"] == "yes"}


def originals(root, case, numbers, expected):
    """Check the named passages in both editions, including any additional references."""
    _, _, _, html, pdfium, pypdf = extract(root, dict(case, numbers=numbers))
    require(pdfium == pypdf, "PDF readers disagree")
    require([r[0] for r in html] == [r[0] for r in pdfium] == numbers, "Incomplete extraction")
    for h, p in zip(html, pdfium, strict=True):
        require(h[3] == p[4] and (p[1], p[4]) == expected[h[0]],
                f"Changed passage or page in {case['web']['citation']} [{h[0]}]")


def check(pairs, rows, root=None):
    require(type(rows) is list and all(type(r) is dict and r.keys() == FIELDS for r in rows),
            "Expected comparison records")
    require([r["citation"] for r in rows] == list(pairs), "Expected all and only common positives in order")
    used = set()
    for row in rows:
        cite = row["citation"]
        case, record = pairs[cite]
        require(row["overlap"] in ("same", "part", "distinct", "unclear") and
                row["authority"] in ("shared", "line", "different", "unclear"),
                f"Unknown comparison in {cite}")
        for field in ("case", "why"):
            value = row[field]
            require(type(value) is str and value.strip() == value and value and "\n" not in value,
                    f"Invalid {field} in {cite}")
        numbers = row["pin"]
        require(type(numbers) is list and all(type(n) is int and n > 0 for n in numbers)
                and numbers == sorted(set(numbers))
                and {case["web"]["focus"], case["paper"]["focus"]} <= set(numbers),
                f"Expected ordered pinpoints including both focuses in {cite}")
        expected = {p["number"]: (p["page"], p["witness"]) for p in record["pins"]}
        additional = []
        for n in numbers:
            if n not in expected:
                require((cite, n) in EXTRA, f"Unverified new reference in {cite} [{n}]")
                used.add((cite, n))
                expected[n] = EXTRA[cite, n]
                additional.append(dict(number=n, page=expected[n][0]))
        require(locations.canonical(row["additional"]) == locations.canonical(additional),
                f"Check additional references in {cite}")
        if root is not None:
            originals(root, case, numbers, expected)
    require(used == EXTRA.keys(), "Missing additional reference")
    require(len({row["why"] for row in rows}) == len(rows), "Repeated explanation")
    return Counter((r["overlap"], r["authority"]) for r in rows)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--originals", type=Path, help="Private directory containing observed/ and editions/")
    args = parser.parse_args()
    rows = locations.load(HERE / "results.json")
    counts = check(inputs(), rows, args.originals)
    print(len(rows), "judgments,", sum(len(r["pin"]) for r in rows), "paragraphs,",
          "with archived originals" if args.originals else "registers only")
    for (point, authority), count in sorted(counts.items()):
        print(point, authority, count)


if __name__ == "__main__":
    main()
