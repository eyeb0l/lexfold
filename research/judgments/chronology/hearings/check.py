"""Check hearing dates against the parent study, with optional private replay."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
PARENT = HERE.parents[1]
PUBLIC = HERE / "hearings.json"
PAPERS = "3fad63b93c727c2bc0d78603b25620400e4df416b4fbf4bf416c7241996ebd20"
READINGS = "944362053930f5179de49d67ea0646a7cf7ef0004116d3b79e3424467e0ec297"
DATA = "8c483a721c3c0f40a091f342d0c00a6d81941ed0988d6e91362a09d4c2a96c25"
MONTHS = ("January February March April May June July August September October "
          "November December").split()
KINDS = {"full", "half", "additional", "decision", "unlabelled"}

# These are manual readings. The judgment date always comes from the cover.
OUTCOMES = {
    "2024-30": dict(date="2024-04-23", scope="whole appeal", paragraph=1),
    "2025-38": dict(date="2024-11-19", scope="Daly only", paragraph=182),
    "2026-32": dict(date="2026-07-08", scope="whole decision", paragraph=14),
}
NOTES = {
    "2024-16": "Paragraph 119 records settlement on 26 April 2024 and notice to the Court on 3 May. The Court still gave judgment.",
    "2024-30": "The Court announced the outcome on 23 April. The case page lists that sitting separately as a decision hearing.",
    "2024-33": "Paragraph 89 records a request on 13 August 2024 to lodge a further note. The Court refused it.",
    "2024-42": "The cover says 15 and 16 October. Both case listings and their recording headings say 16 and 17 October. The dates remain in conflict.",
    "2025-1": "The case page gives a hearing date but has no session headings. The cover confirms the date.",
    "2025-3": "The Court resumed the hearing on 18 November after sitting on 9 October. Paragraph 35 also mentions supplemental written cases.",
    "2025-30": "Shvidler was heard on 15 January and Dalston on 16 January. The joint judgment covers both appeals.",
    "2025-38": "Paragraph 182 records an earlier outcome for Daly alone. Only his case lists the 19 November decision hearing, which supplies the date.",
    "2026-17": "The cover and HFFX listing agree on 17 to 19 June. The Atkins listing places a half day on 19 May after 17 and 18 June. Its dates are preserved in source order.",
    "2026-32": "Paragraph 14 dates the decision to 8 July, with reasons given in September. Neither listing records a separate decision hearing.",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(pairs):
    record = dict(pairs)
    require(len(record) == len(pairs), "Duplicate JSON field")
    return record


def load(path, digest=None):
    raw = path.read_bytes()
    if digest:
        require(sha256(raw).hexdigest() == digest, f"Changed file {path.name}")
    return json.loads(raw, object_pairs_hook=unique)


def day(text):
    """Parse a complete printed date without depending on the system locale."""
    number, month, year = text.split(" ")
    require(re.fullmatch(r"[1-9][0-9]?", number) and re.fullmatch(r"[0-9]{4}", year),
            "Unexpected date")
    return date(int(year), MONTHS.index(month) + 1, int(number)).isoformat()


def hearing_days(text):
    """Only expand explicitly enumerated dates in the five observed formats."""
    left, join, last = text.rpartition(" and ")
    final = day(last)
    if not join:
        return [final]
    _, month, year = last.split()
    earlier = left.split(", ")
    if len(earlier) > 1:
        require(all(n.isdigit() for n in earlier), "Ambiguous shared month")
    days = [day(f"{n} {year}" if " " in n else f"{n} {month} {year}") for n in earlier]
    days.append(final)
    require(days == sorted(set(days)), "Repeated or out-of-order cover date")
    return days


def alternatives(dates, listings, handed):
    """Retain separate components, date conflicts and later decision sittings."""
    components = {}
    decisions = {}
    for case, spans in listings.items():
        heard = set()
        for kind, start, end in spans:
            require(kind in KINDS, "Unknown hearing type")
            require(all(date.fromisoformat(d).isoformat() == d for d in (start, end)),
                    "Use ISO dates")
            require(start <= end <= handed, "Invalid listing chronology")
            if kind == "decision":
                require(case not in decisions and start == end > dates[-1],
                        "Check decision hearing")
                decisions[case] = end
            else:
                # Compare just the printed endpoints. Never fill gaps.
                heard.update([start, end])
        require(heard, "Case has no argument dates")
        components[case] = (min(heard), max(heard))
    result = []
    whole = (dates[0], dates[-1])
    combined = (min(a for a, b in components.values()), max(b for a, b in components.values()))
    seen = set()
    for case, span in components.items():
        if span != whole and span not in seen:
            kind = "component" if combined == whole else "conflict"
            result.append(dict(kind=kind, case=case, start=span[0], end=span[1]))
            seen.add(span)
        if case in decisions:
            result.append(dict(kind="decision", case=case, start=span[0], end=decisions[case]))
    return result


def derive(parent, paper, evidence, listings):
    key = parent["key"]
    require(set(evidence) == {"hearing", "handed"}, f"{key} cover fields")
    dates = hearing_days(evidence["hearing"])
    handed = day(evidence["handed"])
    require(handed == parent["handed"] and dates[-1] <= handed, f"{key} delivery")
    outcome = OUTCOMES.get(key)
    if outcome:
        require(dates[-1] <= outcome["date"] < handed, f"{key} earlier decision")
    options = alternatives(dates, listings, handed)
    for option in options:
        if option["kind"] == "decision":
            require(outcome and option["end"] == outcome["date"], f"{key} decision hearing")
    require(not options or key in NOTES, f"{key} unexplained differences")
    return dict(start=dates[0], end=dates[-1], handed=handed, dates=dates,
                evidence=evidence, pdf_sha256=paper["document"]["sha256"],
                listings=listings, alternatives=options, earlier_outcome=outcome,
                note=NOTES.get(key, ""))


def sources():
    """Join by neutral citation and URL. Allow edits to unrelated parent prose."""
    records = load(PARENT / "results.json")["records"]
    papers = load(PARENT / "papers.json", PAPERS)["documents"]
    readings = load(PARENT / "readings.json", READINGS)["pages"]
    expected = {f"{y}-{n}" for y, count in ((2024, 43), (2025, 49), (2026, 38))
                for n in range(1, count + 1)}
    require(len(records) == len(expected) and {p["key"] for p in records} == expected,
            "Missing or duplicate judgment")
    pages = {p["receipt"]["url"]: p for p in readings if p["handed"] <= "2026-12-01"}
    require(len(pages) == 161, "HTML edition count")
    for parent in records:
        year, number = parent["key"].split("-")
        citation = f"[{year}] UKSC {number}"
        paper = papers[citation]
        require(citation == parent["citation"] and paper["reading"]["citations"] == [citation],
                f"{citation} cover identity")
        require(parent["pdf"] == paper["document"]["url"], f"{citation} PDF URL")
        require(parent["html"][0].replace("/judgments/", "/") == paper["case"]["url"],
                f"{citation} lead case")
        linked = {}
        for url in parent["html"]:
            page = pages.pop(url)
            require(page["citation"] == citation and page["handed"] == parent["handed"],
                    f"{citation} HTML metadata")
            require(page["case"] not in linked, f"{citation} duplicate case")
            linked[page["case"]] = page["receipt"]
        yield parent, paper, linked
    require(not pages, "Unused HTML editions")


def reconstruct(originals=None, recorded=None):
    rows = {}
    if originals is not None:
        from originals import extract
    for parent, paper, linked in sources():
        key = parent["key"]
        if originals is None:
            row = recorded[key]
            evidence, listings = row["evidence"], row["listings"]
        else:
            evidence, listings = extract(originals, parent, paper, linked)
        require(list(listings) == list(linked), f"{key} linked case order or coverage")
        rows[key] = derive(parent, paper, evidence, listings)
    return rows


def check(originals=None):
    recorded = load(PUBLIC, DATA)
    rebuilt = reconstruct(originals, recorded)
    require(recorded.keys() == rebuilt.keys(), "Check hearing coverage")
    for key, row in rebuilt.items():
        require(row == recorded[key], f"{key} hearing record changed")
    return rebuilt


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--originals", type=Path,
                        help="Private directory containing editions/ and observed/")
    opts = parser.parse_args()
    data = check(opts.originals)
    lengths = Counter(len(row["dates"]) for row in data.values())
    print(f"{len(data)} judgments, {sum(len(r['listings']) for r in data.values())} cases, "
          f"{sum(n * count for n, count in lengths.items())} hearing dates by judgment")
    print("Judgments by number of listed days", sorted(lengths.items()))
    print("Checked private copies" if opts.originals else "Checked recorded dates offline")
