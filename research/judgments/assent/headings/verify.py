"""Verify the UKSC heading register locally, optionally against all original pages."""

from __future__ import annotations

from argparse import ArgumentParser
from collections import Counter
import csv
import json
import lzma
from pathlib import Path

from bylines import HERE, STUDY, digest, rebuild, require, sources


FINGERPRINTS = {
    STUDY / "readings.json": "944362053930f5179de49d67ea0646a7cf7ef0004116d3b79e3424467e0ec297",
    HERE / "protocol.md": "a6c76b1d8d14c00058497796eb1f6ebdec2676c29b4ae979cf50ad796bee7ef7",
    HERE / "markers.json.xz": "d0fd20dd444cc7e1801b7fbf28beb720e174b46423e57f848937afb23f202ba4",
    HERE / "later.tsv": "f26c74b3285af6a84404882b63abc0c6153d88763bc20e880ba9309724dfe76b",
}


def check_later(rows, register, locations):
    expected = [(key, b) for key, case in register.items() for b in case["bylines"][1:]]
    require(len(rows) == len(expected), "Later byline coverage")
    for row, (key, b) in zip(rows, expected):
        url = register[key]["url"]
        require(row["citation"] == key and row["url"] == url
                and row["authors"] == " | ".join(b["authors"])
                and row["heading"] == str(b["heading"]), "Later byline identity")
        pins = [int(x) for x in row["paragraphs"].split(",")]
        require(pins == sorted(set(pins)) and b["first"] <= min(pins) <= max(pins) <= b["last"],
                "Paragraph outside byline")
        blocks = ",".join(str(locations[url][n]) for n in pins)
        require(row["blocks"] == blocks and row["observation"].strip(), "Reading or block mismatch")


def counts(cases):
    rows = [b for case in cases for b in case["bylines"]]
    later = [b for case in cases for b in case["bylines"][1:]]
    return dict(
        citations=len(cases),
        editions=sum(len(c["editions"]) for c in cases),
        panel_places=sum(len(c["panel"]) for c in cases),
        five_judges=sum(len(c["panel"]) == 5 for c in cases),
        seven_judges=sum(len(c["panel"]) == 7 for c in cases),
        multiple_bylines=sum(len(c["bylines"]) > 1 for c in cases),
        judgments_with_dissent_label=sum(any(b["dissent"] for b in c["bylines"]) for c in cases),
        judgments_with_repeated_names=sum(bool(c["repeated"]) for c in cases),
        repeated_panel_places=sum(len(c["repeated"]) for c in cases),
        unassigned_panel_places=sum(len(c["unassigned"]) for c in cases),
        annex_intervals=sum(t == "annex or appendix" for c in cases for _, _, t in c["omitted"]),
        bylines=len(rows),
        joint_bylines=sum(len(b["authors"]) > 1 for b in rows),
        panel_as_joint_authors=sum(set(c["panel"]) == set(c["bylines"][0]["authors"]) for c in cases),
        court_without_names=sum(b["court"] for b in rows),
        bylines_with_agreement=sum(bool(b["agree"]) for b in rows),
        author_appearances=sum(len(b["authors"]) for b in rows),
        named_agreements=sum(len(b["agree"]) for b in rows),
        qualified_agreements=sum(len(b["qualified"]) for b in rows),
        later_bylines=len(later),
        later_concurrences=sum(b["concurring"] for b in later),
        later_dissents=sum(b["dissent"] for b in later),
        later_unlabelled=sum(not (b["dissent"] or b["concurring"]) for b in later),
        later_with_named_agreement=sum(bool(b["agree"]) for b in later),
        paragraphs=sum(b["last"] - b["first"] + 1 - len(b["gaps"]) for b in rows),
        gaps=sum(len(b["gaps"]) for b in rows),
    )


def summarise(register, markers, grouped):
    years = {str(y): counts([c for k, c in register.items() if k.startswith(f"[{y}]")])
             for y in range(2024, 2027)}
    totals = counts(list(register.values()))
    for field, value in totals.items():
        require(value == sum(year[field] for year in years.values()), "Annual sum mismatch")
    primary = [markers[c["url"]] for c in register.values()]
    styles = Counter(h[1] for page in primary for h in page["bylines"])
    sensitivity = dict(
        all_edition_bylines=sum(len(page["bylines"]) for page in markers.values()),
        multiple_urls=[k for k, c in register.items() if len(c["editions"]) > 1],
        different_normalised_bodies=[k for k, group in grouped.items()
                                     if len({row["sha256"] for row in group.values()}) > 1],
        different_paragraph_locations=[k for k, c in register.items() if c["variants"]],
    )
    return dict(total=totals, annual=years, heading_markup=dict(sorted(styles.items())),
                bylines_per_judgment={str(n): sum(len(c["bylines"]) == n for c in register.values())
                                      for n in sorted({len(c["bylines"]) for c in register.values()})},
                editions=sensitivity)


def render(data):
    return (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode()


def compare(data, recorded, what):
    require(render(data) == recorded, f"Different {what}")


def verify(originals=None, pins=False):
    for path, checksum in FINGERPRINTS.items():
        require(digest(path.read_bytes()) == checksum, f"Changed input {path.name}")
    grouped = sources(json.loads((STUDY / "readings.json").read_bytes())["pages"])
    markers = json.loads(lzma.decompress((HERE / "markers.json.xz").read_bytes()))
    if originals is not None:
        from read_html import extract
        require(extract(grouped, originals) == markers, "Changed structural markers")
    register, locations = rebuild(grouped, markers)
    with (HERE / "later.tsv").open(encoding="utf-8", newline="") as source:
        check_later(list(csv.DictReader(source, delimiter="\t")), register, locations)
    compare(register, (HERE / "register.json").read_bytes(), "byline register")
    summary = summarise(register, markers, grouped)
    compare(summary, (HERE / "results.json").read_bytes(), "summary")
    totals = summary["total"]
    expected = dict(citations=130, editions=161, panel_places=664, bylines=160,
                    author_appearances=241, named_agreements=430, paragraphs=16672)
    require(all(totals[k] == v for k, v in expected.items()), "Different source counts")
    if pins:
        from pins import crosscheck
        checked = crosscheck(grouped, register, locations, originals)
        print(f"{checked['reference']} occurrence pins, {checked['all']} across editions. "
              + (f"{checked['all_subdivisions']} subdivision labels checked against originals."
                 if originals is not None else "Paragraph and preceding-heading intervals only."))
    return totals


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--originals", type=Path, help="Existing private directory of Court HTML editions")
    parser.add_argument("--pins", action="store_true", help="Cross-check the earlier search locations")
    args = parser.parse_args()
    result = verify(args.originals, args.pins)
    print(f"{result['citations']} judgments, {result['editions']} editions, "
          f"{result['bylines']} bylines, {result['paragraphs']:,} numbered paragraphs. "
          + ("Original HTML checked." if args.originals else "Recorded markers checked."))
