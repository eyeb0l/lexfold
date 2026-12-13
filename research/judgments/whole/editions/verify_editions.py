"""Check the complete passage comparison. Use private local originals for a fresh extraction."""
from __future__ import annotations

from argparse import ArgumentParser
from bisect import bisect_right
from collections import Counter
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
import lzma
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
LOCATIONS = HERE.parent / "locations"
spec = spec_from_file_location("whole_locations", LOCATIONS / "verify.py")
prior = module_from_spec(spec)
spec.loader.exec_module(prior)
require, canonical = prior.require, prior.canonical

PROOF = "21b5da60a31e06938a5a9c0dd9d777dfaa89358dfc41ab94d7b95a30fd9272c5"

# Editorial readings of all the non-list discrepancies. The observation does not
# include this judgement. Every case and number below must recur in both PDF streams.
REVIEW = {
    "[2024] UKSC 3": {43: "wording", 45: "wording", 66: "wording", 71: "reference",
                      101: "reference", 110: "reference", 120: "reference"},
    "[2024] UKSC 5": {86: "mobile"},
    "[2024] UKSC 7": {83: "mobile"},
    "[2024] UKSC 9": {26: "wording"},
    "[2024] UKSC 10": {21: "wording"},
    "[2024] UKSC 11": {23: "mobile"},
    "[2024] UKSC 36": {110: "table", 378: "wording", 475: "annex"},
    "[2024] UKSC 38": {116: "wording"},
    "[2025] UKSC 8": {23: "wording"},
    "[2025] UKSC 28": {74: "wording"},
    "[2025] UKSC 29": {63: "redline"},
    "[2025] UKSC 31": {9: "wording"},
    "[2025] UKSC 33": {71: "wording", 292: "heading"},
    "[2025] UKSC 34": {19: "wording", 130: "footnote"},
    "[2026] UKSC 13": {25: "reference", 35: "wording", 90: "reference",
                       108: "reference", 120: "reference"},
    "[2026] UKSC 16": {209: "table"},
    "[2026] UKSC 24": {5: "footnote", 8: "footnote", 232: "table"},
    "[2026] UKSC 27": {23: "wording"},
    "[2026] UKSC 30": {78: "heading"},
    "[2026] UKSC 32": {104: "wording"},
    "[2026] UKSC 38": {84: "annex"},
}
BODY = {"wording", "reference"}
UNUSUAL = {
    ("[2024] UKSC 3", 111): "i ii iii iv v vi vii viii",
    ("[2024] UKSC 38", 68): "2 3",
    ("[2025] UKSC 9", 73): "1 2 3 a b c 4 5 6",
}


def frame():
    cases = prior.cohort()
    previous = prior.check(cases, prior.load(LOCATIONS / "results.json"))
    # Pin the original term searches as well as the source, protocol and reading seals.
    require(sha256((prior.STUDY / "readings.json").read_bytes()).hexdigest()
            == "944362053930f5179de49d67ea0646a7cf7ef0004116d3b79e3424467e0ec297",
            "Changed search receipts")
    papers = prior.load(prior.STUDY / "papers.json",
                        "3fad63b93c727c2bc0d78603b25620400e4df416b4fbf4bf416c7241996ebd20")
    for case in cases:
        citation = case["html"]["citation"]
        case["paper_hits"] = papers["documents"][citation]["reading"]["matches"]
    return cases, previous["records"]


def unpack(raw):
    decoder = lzma.LZMADecompressor()
    decoded = decoder.decompress(raw)
    require(decoder.eof and not decoder.unused_data, "Damaged or concatenated evidence")
    records = json.loads(decoded, object_pairs_hook=prior.unique)
    require(canonical(records) == decoded, "Non-canonical evidence")
    return records


def integer(*values):
    require(all(type(x) is int for x in values), "Non-integer coordinate")


def label_check(cite, item, html, pdf):
    labels = item["labels"]
    require(len(labels) >= 2, "Isolated digit at a list item")
    bs, ps, marks = zip(*labels, strict=True)
    integer(*bs, *ps)
    pattern = UNUSUAL.get((cite, item["n"]))
    expected = pattern.split() if pattern else [str(i) for i in range(1, len(labels) + 1)]
    require(list(marks) == expected and sum(map(len, marks)) == pdf - html,
            "Unexplained edit in list")
    require(list(bs) == sorted(set(bs)) and list(ps) == sorted(ps)
            and item["blocks"] == [bs[0], bs[-1]] and item["pages"] == [ps[0], ps[-1]],
            "List positions changed")


def verify_case(case, previous, row):
    cite = case["html"]["citation"]
    require(row["citation"] == previous["citation"] == cite
            and all(row[key] == case[key]["sha256"] for key in ("html", "pdf")),
            "Wrong docket or original")
    spans = row["passages"]
    start, size, h, p = row["heading"]
    integer(start, size)
    require(0 < start < spans[0][0] and size > 0 and prior.HEX.fullmatch(h)
            and prior.HEX.fullmatch(p), f"Missing opinion heading in {cite}")
    pin_map = {pin["number"]: pin for pin in previous["pins"]}
    require(max(pin_map) <= len(spans), f"Pins lost at end of {cite}")
    differences = {d["n"]: d for d in row["differences"]}
    require(list(differences) == [n for n, v in enumerate(spans, 1) if len(v) == 7]
            and len(differences) == len(row["differences"]), "Missing or duplicate difference")
    review = REVIEW.get(cite, {})
    require({n for n, d in differences.items() if "labels" not in d} == set(review),
            f"Review coverage changed in {cite}")
    prev, last = 0, None
    stop = case["article"]["blocks"] + 1
    for n, span in enumerate(spans, 1):
        require(len(span) in (5, 7), "Unexpected observation")
        b, first, end, size, digest = span[:5]
        integer(b, first, end, size)
        require(prev < b < stop and 2 < first <= end <= case["pages"] and
                (last is None or last <= first <= last + 1), f"Passage order in {cite} [{n}]")
        require(size > len(str(n)) and prior.HEX.fullmatch(digest), "Invalid passage fingerprint")
        if n in pin_map:
            pin = pin_map[n]
            require((pin["block"], pin["page"]) == (b, first), f"Pin moved in {cite} [{n}]")
        prev, last = b, end
        if len(span) == 5:
            continue
        item = differences[n]
        pdf, other = span[5:]
        lead, tail = item["edges"]
        a, z = item["blocks"]
        i, j = item["pages"]
        integer(item["n"], pdf, lead, tail, a, z, i, j)
        limit = spans[n][0] if n < len(spans) else stop
        require(b <= a <= z < limit and first <= i <= j <= end, "Difference outside passage")
        require(prior.HEX.fullmatch(other) and digest != other and 0 <= tail
                and len(str(n)) <= lead and lead + tail <= min(size, pdf)
                and lead + tail < max(size, pdf), "Inconsistent difference")
        if "labels" in item:
            label_check(cite, item, size, pdf)
        require(item.get("same_inventory", False) is (review.get(n) == "table"),
                "Review table differences")
        if item.get("same_inventory"):
            require(size == pdf, "Unbalanced table")
    require(last == case["pages"], "Missing end of PDF")
    for n, early, late in row["ties"]:
        integer(n, early, late)
        require(1 <= n <= len(spans) and 0 < early < late == spans[n - 1][0], "Number tie")
    for n in row["openings"]:
        integer(n)
        require(n in differences and differences[n]["edges"][0] < 40
                and differences[n]["edges"][1] >= 32, "Unsupported opening")
    seen = set()
    for field in ("boundaries", "engine_splits"):
        positions = []
        for n, b, page, offset, *detail in row[field]:
            integer(n, b, page, offset)
            require(1 <= n <= len(spans), "Invalid boundary")
            if field == "boundaries":
                require(detail in (["pdf"], ["html"]), "Invalid boundary side")
            else:
                require(len(detail) == 2 and detail[0] in {"pdfium", "pypdf"}
                        and detail[1] in {"join", "break"}, "Invalid extraction count")
            left, low, high, length, *_ = spans[n - 1]
            right = spans[n][0] if n < len(spans) else stop
            if "labels" in differences.get(n, {}):
                length = spans[n - 1][5]
            require(left <= b < right and low <= page <= high and 0 < offset < length,
                    "Edge location")
            positions.append((n, offset))
        require(positions == sorted(set(positions)) and not seen.intersection(positions),
                "Repeated boundary")
        seen.update(positions)
    integer(row["digit_checks"])
    require(row["digit_checks"] >= len(row["digit_changes"]), "Inconsistent digit count")
    for n, x, y in row["digit_changes"]:
        integer(n, x, y)
        require(1 <= n <= len(spans) and 0 < x < spans[n - 1][3] and
                0 < y < spans[n - 1][-2], "Digit gap outside passage")
    return differences, pin_map


def search_starts(case, spans):
    """Assign each earlier HTML start to its containing span and check PDF order and page."""
    blocks = [span[0] for span in spans]
    hits = Counter()
    for web, paper in zip(case["article"]["matches"], case["paper_hits"], strict=True):
        n = bisect_right(blocks, web["block"])
        require(n and spans[n - 1][1] <= paper["page"] <= spans[n - 1][2]
                and (web["family"], web["expression"]) == (paper["family"], paper["expression"]),
                "Search order or page differs")
        hits[n] += 1
    return hits


def tabulate(entries):
    kinds = Counter(e["kind"] for e in entries)
    no_gaps = [e for e in entries if e["kind"] == "same" and not e["gaps"]]
    engines = Counter()
    for entry in entries:
        engines.update(entry["splits"])
    return dict(judgments=len({e["citation"] for e in entries}), spans=len(entries),
                exact=kinds["same"], agreed_breaks=len(no_gaps),
                same_tokens=sum(not e["splits"] for e in no_gaps), list_labels=kinds["list"],
                other=len(entries) - kinds["same"] - kinds["list"],
                body=sum(kinds[k] for k in BODY), kinds=dict(sorted(kinds.items())),
                judgments_with_difference=len({e["citation"] for e in entries if e["kind"] != "same"}),
                judgments_with_body_difference=len({e["citation"] for e in entries if e["kind"] in BODY}),
                boundary_positions=sum(e["gaps"] for e in entries),
                boundary_spans=sum(e["gaps"] > 0 for e in entries),
                engine_positions=sum(engines.values()), engine_actions=dict(sorted(engines.items())),
                engine_spans=sum(bool(e["splits"]) for e in entries),
                search_starts=sum(e["hits"] for e in entries),
                search_spans=sum(e["hits"] > 0 for e in entries))


def numeric(records):
    """Count spans with digit-bounded values and keep the three readings separate."""
    keys = ("html", "pdfium", "pypdf")
    totals = Counter()
    spans = 0
    changed = []
    for row in records:
        prev = 0
        for item in row["figures"]:
            require(len(item) in (2, 5), "Malformed numeric observation")
            n = item[0]
            counts = item[1:4] if len(item) == 5 else item[1:] * 3
            integer(n, *counts)
            require(prev < n <= len(row["passages"]) and min(counts) >= 0 and max(counts) > 0,
                    "Invalid numeric position or count")
            prev = n
            spans += 1
            totals.update(dict(zip(keys, counts, strict=True)))
            if len(item) == 5:
                odd = item[4]
                require(odd in keys and len({c for k, c in zip(keys, counts) if k != odd}) == 1,
                        "Check disagreement on four-digit values")
                if odd == "html":
                    require(len(row["passages"][n - 1]) == 7, "Check numeric edition difference")
                else:
                    require(any(x[0] == n and x[4] == odd for x in row["engine_splits"]),
                            "Review numeric extraction")
                changed.append([row["citation"], *item])
    return dict(totals=dict(totals), spans=spans, disagreements=changed)


def project(cases, previous, records):
    require(len(cases) == len(previous) == len(records), "Missing judgment")
    entries, changes, breaks, digit_changes, ties, headings, openings = [], [], [], [], [], [], []
    for case, old, row in zip(cases, previous, records, strict=True):
        differences, pins = verify_case(case, old, row)
        cite = row["citation"]
        if row["heading"][2] != row["heading"][3]:
            headings.append(cite)
        ties.extend([cite, *item] for item in row["ties"])
        openings.extend([cite, n] for n in row["openings"])
        gaps = Counter(item[0] for item in row["boundaries"])
        hits = search_starts(case, row["passages"])
        splits = {}
        for n, _, _, _, name, action in row["engine_splits"]:
            splits.setdefault(n, Counter())[f"{name}_{action}"] += 1
        for n, span in enumerate(row["passages"], 1):
            item = differences.get(n)
            kind = REVIEW.get(cite, {}).get(n, "list" if item else "same")
            by = pins.get(n, {}).get("by")
            entry = dict(citation=cite, n=n, by=by, kind=kind, gaps=gaps[n],
                         splits=splits.get(n, {}), hits=hits[n],
                         paper_focus=n == old["paper_focus"], web_focus=n == old["web_focus"])
            entries.append(entry)
            if item:
                trim = sum(item["edges"])
                changes.append(dict(citation=cite, n=n, by=by, kind=kind, blocks=item["blocks"],
                                    pages=item["pages"], lengths=[span[3] - trim, span[5] - trim],
                                    labels=len(item.get("labels", [])), search_starts=hits[n]))
        breaks.extend([cite, *item] for item in row["boundaries"])
        digit_changes.extend([cite, *item] for item in row["digit_changes"])
    groups = {"all": entries, "selected": [e for e in entries if e["by"]],
              "outside": [e for e in entries if not e["by"]]}
    for key in ("both", "paper", "web"):
        groups[key] = [e for e in entries if e["by"] == key]
    for key in ("paper_focus", "web_focus"):
        groups[key] = [e for e in entries if e[key]]
    groups["focus"] = [e for e in entries if e["paper_focus"] or e["web_focus"]]
    groups["search"] = [e for e in entries if e["hits"]]
    for year in prior.YEARS:
        for key in ("all", "selected"):
            groups[f"{year}_{key}"] = [e for e in groups[key] if e["citation"].startswith(f"[{year}]")]
    return dict(observations_sha256=prior.digest(records), pages=sum(c["pages"] for c in cases),
                groups={k: tabulate(g) for k, g in groups.items()},
                labels=sum(d["labels"] for d in changes), ties=ties, changed_openings=openings,
                heading_case=headings, differences=changes, boundaries=breaks,
                digit_checks=sum(r["digit_checks"] for r in records), digit_changes=digit_changes,
                four_digit_runs=numeric(records))


def verify(cases, previous, records):
    report = project(cases, previous, records)
    require(report["observations_sha256"] == PROOF, "Source observations changed")
    return report


def render(report):
    return (json.dumps(report, indent=2) + "\n").encode()


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--originals", type=Path, help="Local root with observed/ and editions/")
    parser.add_argument("--emit", choices=("results", "observations"), help="Print a rebuilt file")
    args = parser.parse_args()
    if args.emit == "observations" and not args.originals:
        parser.error("Regenerating source observations requires --originals")
    cases, previous = frame()
    if args.originals:
        from source import extract
        data = [extract(args.originals, case, prior, old)
                for case, old in zip(cases, previous, strict=True)]
        report = verify(cases, previous, data)
        if args.emit == "observations":
            sys.stdout.buffer.write(lzma.compress(canonical(data)))
            return
    records = unpack((HERE / "observations.json.xz").read_bytes())
    if args.originals:
        require(canonical(data) == canonical(records), "Private replay differs")
    report = verify(cases, previous, records)
    if args.emit == "results":
        sys.stdout.buffer.write(render(report))
        return
    require(render(report) == (HERE / "results.json").read_bytes(), "Published result changed")
    print("Matched local originals and projection" if args.originals else "Checked projection only")
    for key in ("selected", "outside", "all"):
        print(key, json.dumps(report["groups"][key], sort_keys=True))


if __name__ == "__main__":
    main()
