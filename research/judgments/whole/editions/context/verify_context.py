"""Reconcile the evidence notes with the fixed comparison, offline."""
from __future__ import annotations

from argparse import ArgumentParser
from collections import Counter
from datetime import date, datetime
from hashlib import sha256
import json
from pathlib import Path
import sys

import extract
import statutes

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    import verify_editions as editions
finally:
    sys.path.pop(0)

prior, require = editions.prior, editions.require
SEAL = "2567535fdf5cf7ad630d7fbcba9ad37ad1957dbebb7726e46ddfa4f1f8ee0264"
MONTHS = ("January February March April May June July August September October November December"
          .split())


def inputs():
    cases, previous = editions.frame()
    records = editions.unpack((HERE.parent / "observations.json.xz").read_bytes())
    report = editions.verify(cases, previous, records)
    require(editions.render(report) == (HERE.parent / "results.json").read_bytes(),
            "Check the edition register")
    spans = {r["citation"]: r for r in records}
    changes = [d for d in report["differences"] if d["kind"] in editions.BODY]
    readings = [r for r in prior.load(prior.STUDY / "readings.json")["pages"]
                if r["citation"] in spans]
    return cases, spans, changes, readings


def decisions(claims, changes, sources):
    reviewed, used, counts = [], {"publication", "directions"}, Counter()
    require(len({s["url"] for s in sources.values()}) == len(sources), "Repeated source")
    for item in sources.values():
        require(item["title"] and item["pin"] and item["url"].startswith("https://")
                and item["access"] in {"receipt", "web", "indexed"}, "Source details")
    for item in claims:
        status = item["status"]
        require(status in {"match", "context", "unresolved"}
                and item["conclusion"] and item["limit"] and item["paragraphs"], "Missing decision")
        require((item["reading"] is None if status == "unresolved"
                 else item["reading"] in {"html", "pdf"}), "Check the limit on a reading")
        require(status != "match" or item["evidence"], "Missing comparison text")
        used.update(item["evidence"])
        for n in item["paragraphs"]:
            editions.integer(n)
            reviewed.append((item["citation"], n))
            counts[status] += 1
    require(used == sources.keys(), "Unknown or unused source")
    require(Counter(reviewed) == Counter((d["citation"], d["n"]) for d in changes),
            "The decisions must cover every comparison exactly once")
    return dict(counts)


def dates(cases, records):
    counts = {key: Counter() for key in ("case_page_label", "created", "modified")}
    for case in cases:
        citation = case["html"]["citation"]
        if citation not in records:
            continue
        handed = date.fromisoformat(case["article"]["handed"])
        for label, value in records[citation].items():
            if label == "case_page_label":
                d, m, y = value.split()
                stamp = date(int(y), MONTHS.index(m) + 1, int(d))
            else:
                stamp = datetime.strptime(value[2:10], "%Y%m%d").date()
            relation = "before" if stamp < handed else "after" if stamp > handed else "same_day"
            counts[label][relation] += 1
    require(all(sum(c.values()) == len(records) for c in counts.values()), "Date coverage")
    return {key: dict(items) for key, items in counts.items()}


def quotation(row, observed, condition):
    start, first, last, web_size, _, pdf_size, digest = row["passages"][22]
    stop = row["passages"][23][0]
    item, = [d for d in row["differences"] if d["n"] == 23]
    x, y = observed["offsets"]
    a, b = observed["blocks"]
    page, = observed["pages"]
    require(sha256(condition.encode()).hexdigest() == observed["condition_sha256"]
            and len(condition) == web_size - pdf_size == 175, "Different condition")
    require(start <= a < b < stop and first <= page <= last
            and item["blocks"] == [b, b] and item["pages"] == [page, page]
            and 0 <= x < x + len(condition) <= y == item["edges"][0]
            and y + item["edges"][1] == pdf_size, "Condition location")
    require(observed["removing_first"] != digest == observed["removing_second"],
            "Check which deletion reproduces the PDF")


def directions(row, observed, topics, changes):
    passages = row["passages"]
    counted = {"html": Counter(), "pdf": Counter()}
    instructions = observed["instructions"]
    changed, visits = [], 0
    for item, review in zip(instructions, topics, strict=True):
        n, h, p = item["origin"], item["html"], item["pdf"]
        target = review["topic_at"]
        require(n == review["origin"] and review["reason"], "Misplaced topic review")
        require(1 <= n < len(passages) and passages[n-1][0] <= item["block"] < passages[n][0]
                and passages[n-1][1] <= item["page"] <= passages[n-1][2], "Reference origin")
        require(item["word"] in {"above", "below"} and len(h) == len(p) > 0,
                "Reference form")
        visits += len(h)
        if h != p:
            changed.append(n)
        for side in counted:
            numbers = item[side]
            require(all(1 <= t <= len(passages) for t in numbers), "Destination outside judgment")
            if n in numbers:
                require(target is None and item["word"] == "below", "Self-reference")
                result = "includes_self"
            else:
                require(all(t < n if item["word"] == "above" else t > n for t in numbers),
                        "Direction reversed")
                if numbers == target:
                    result = "topic_at_destination"
                else:
                    require(target == [numbers[0] + 1] and len(numbers) == 1
                            and target[0] <= len(passages), "Check topic assessment")
                    result = "topic_one_later"
            counted[side][result] += 1
    require(changed == [d["n"] for d in changes if d["citation"] == extract.ADOPTION
                        and d["kind"] == "reference"], "Changed links do not match register")
    return dict(spans=len(passages), expressions=len(instructions), destinations=visits,
                other_words=sum(observed["remaining"].values()), differing_origins=changed,
                **{k: dict(v) for k, v in counted.items()})


def alternate_pages(cases, readings, spans, variants):
    selected = {c["html"]["citation"]: c["article"]["sha256"] for c in cases}
    expected = {(r["citation"], r["receipt"]["url"]) for r in readings
                if r["sha256"] != selected[r["citation"]]}
    require(len(variants) == len(expected)
            and {(r["citation"], r["other"]) for r in variants} == expected, "Alternate coverage")
    for row in variants:
        records = spans[row["citation"]]["passages"]
        seen = set()
        for change in row["changes"]:
            n = change["n"]
            require(n not in seen and 1 <= n <= len(records), "Alternate number")
            seen.add(n)
            span = records[n - 1]
            require(change["selected"] == span[4] and change["pdf"] == span[-1]
                    and change["pages"] == span[1:3] and prior.HEX.fullmatch(change["other"]),
                    "Alternate span differs from sealed comparison")
    return dict(html_pages=len(readings), extra_pages=len(readings) - len(selected),
                multiple_pages=sum(n > 1 for n in Counter(r["citation"] for r in readings).values()),
                different_bodies=len(expected))


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--originals", type=Path, help="Private root containing observed/ and editions/")
    parser.add_argument("--emit", choices=("observations", "results"))
    args = parser.parse_args()
    if args.emit == "observations" and not args.originals:
        parser.error("Re-extraction needs --originals")
    cases, spans, changes, readings = inputs()
    sources = prior.load(HERE / "sources.json")
    condition = statutes.archive(sources)
    groups = {d["citation"] for d in changes}
    if args.originals:
        papers = prior.load(prior.STUDY / "papers.json")["documents"]
        data = extract.extract(args.originals, cases, groups, papers, readings, condition)
        require(sha256(editions.render(data)).hexdigest() == SEAL, "Private observations changed")
        if args.emit == "observations":
            sys.stdout.buffer.write(editions.render(data))
            return
    obs = prior.load(HERE / "observations.json", SEAL)
    require(set(obs["dates"]) == groups, "Incomplete dates")
    quotation(spans[extract.JR], obs["quotation"], condition)
    report = dict(judgments=len(groups), body_spans=len(changes),
                  decisions=decisions(prior.load(HERE / "claims.json"), changes, sources),
                  relative_to_hand_down=dates(cases, obs["dates"]),
                  adoption=directions(spans[extract.ADOPTION], obs["adoption"],
                                      prior.load(HERE / "targets.json"), changes),
                  dockets=alternate_pages(cases, readings, spans, obs["variants"]))
    if args.emit == "results":
        sys.stdout.buffer.write(editions.render(report))
        return
    require(editions.render(report) == (HERE / "results.json").read_bytes(), "Changed results")
    print("Checked local Court originals" if args.originals else "Checked Court projections only")
    print("Verified legislative archive and decisions", json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
