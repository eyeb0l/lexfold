"""Recompute the comparisons and dated views from the published receipts."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import date, datetime
from hashlib import sha256
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results.json"
PREFIX = "https://jcpc.uk/cases/judgments/"
# '2018 AC 843' and the first Willers citation are follow-up checks.
PROBES = ("willers", "2016 uksc 44", "sian participation", "2024 ukpc 16",
          "jardine strategic", "2025 ukpc 34", "england and wales", "england & wales",
          "2018 ac 843", "2016 uksc 43")
# Digest of the frozen inputs (including editorial readings) only. No result fields.
LOCK = "5834a71baa553d92c103414df5a6ef3bdf4322f1c7c7754b40ec67dd69ef0c3f"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fingerprint(item):
    return sha256(json.dumps(item, sort_keys=True, separators=(",", ":"),
                             ensure_ascii=False).encode()).hexdigest()


def traces(text):
    """Keep candidate starts and successive tokens along a probe, masking the rest."""
    words = re.findall(r"\w+|&", text.casefold())
    prefixes = {phrase.split()[0] for phrase in PROBES}
    pairs = {" ".join(p.split()[:2]) for p in PROBES if " " in p}
    triples = {p for p in PROBES if len(p.split()) == 3}
    out = Counter()
    for i, first in enumerate(words):
        if first in prefixes:
            pair = " ".join(words[i:i+2])
            triple = " ".join(words[i:i+3])
            key = triple if triple in triples else pair if pair in pairs else first
            out[key] += 1
    # Cross-check by searching each term separately, without the prefix walk.
    plain = " ".join(words)
    for term in PROBES:
        matches = len(re.findall(r"(?<!\S)" + re.escape(term) + r"(?!\S)", plain))
        require(matches == out[term], f"Probe disagreement for {term}")
    return dict(sorted(out.items()))


def hits(row):
    trace = row["traces"]
    possible = {" ".join(p.split()[:n]) for p in PROBES for n in range(1, 4)}
    require(trace.keys() <= possible and all(type(n) is int and n > 0 for n in trace.values()),
            "Invalid masked probe")
    return {term: trace[term] for term in PROBES if term in trace}


def check_source(row):
    require(row["http"] == 200 and row["bytes"] > 0 and
            re.fullmatch("[0-9a-f]{64}", row["sha256"]), "Bad capture")
    require(datetime.fromisoformat(row["observed"]).date() == date(2026, 12, 13),
            "Observation day changed")
    require(Path(row["file"]).name == row["file"], "Unexpected filename")


def number(cite):
    return int(cite[1:5]), int(cite.split()[-1])


def screen(pages):
    """Group repeated citations only when dates and the complete probe results agree."""
    rows = defaultdict(list)
    raw = Counter()
    for source in pages:
        check_source(source)
        slug = source["case"].lower().replace("/", "-")
        require(re.fullmatch(r"jcpc-\d{4}-\d{4}(?:-[a-z])?", slug)
                and source["url"] == PREFIX + slug and source["file"] == slug + ".html",
                "JCPC case and page mismatch")
        cite = source["citation"]
        require(re.fullmatch(r"\[202[456]\] UKPC [1-9]\d*", cite)
                and number(cite)[0] == date.fromisoformat(source["date"]).year,
                "Unexpected citation or year")
        require(re.fullmatch("[0-9a-f]{64}", source["body_sha256"])
                and source["characters"] > 0, "Invalid body receipt")
        rows[cite].append(source)
        raw.update(hits(source))
    require(len(set(r["url"] for r in pages)) == len(pages), "Repeated URL")
    by_cite, repeats, totals = {}, {}, Counter()
    for cite, group in sorted(rows.items(), key=lambda pair: number(pair[0])):
        first = group[0]
        require(all(s["date"] == first["date"] and hits(s) == hits(first) for s in group),
                f"Inconsistent repeated judgment {cite}")
        if len(group) > 1:
            repeats[cite] = dict(cases=[s["case"] for s in group],
                                 bodies=len(set(s["body_sha256"] for s in group)))
        by_cite[cite] = hits(first)
        totals.update(hits(first))
    series = {}
    for year in sorted(set(number(c)[0] for c in rows)):
        ids = {number(c)[1] for c in rows if number(c)[0] == year}
        series[str(year)] = dict(distinct=len(ids), high=max(ids),
                                 gaps=sorted(set(range(1, max(ids)+1)) - ids))
    probes = {p: dict(pages_total=raw[p], occurrences=totals[p],
                      citations=[c for c, terms in by_cite.items() if p in terms])
              for p in PROBES}
    days = [r["date"] for r in pages]
    english = {c: sum(t.get(p, 0) for p in ("england and wales", "england & wales"))
               for c, t in by_cite.items()}
    return dict(pages=len(pages), distinct=len(rows), start=min(days), end=max(days),
                series=series, repeated=repeats, probes=probes,
                england_wales=dict(citations=sum(bool(n) for n in english.values()),
                                   occurrences=sum(english.values()))), by_cite


def compare(documents, by_cite):
    """An express English direction is a reading of reasons, supplied by an editor."""
    files = {key: val for key, val in documents.items() if "direction" in val}
    require(files.keys() == {"broad", "malice", "sian", "rubis-pre", "first", "second",
                             "suisse", "rubis-full"}, "Incomplete controls")
    deltas = {}
    for key, row in files.items():
        require(type(row["direction"]) is bool and row["citation"].startswith("[20"),
                "Missing editorial choice")
        if key not in {"broad", "rubis-full"}:
            paper, html = hits(row), by_cite[row["citation"]]
            if paper != html:
                delta = {p: paper.get(p, 0)-html.get(p, 0) for p in PROBES
                         if paper.get(p) != html.get(p)}
                require(key == "second" and delta == hits(row["note1"]) == {"jardine strategic": 4},
                        f"Unexplained PDF and HTML difference at {key}")
                deltas[key] = delta
        else:
            require(row["citation"] not in by_cite, "Supplement inside screen")
    require(set(deltas) == {"second"}, "Check Jardine note against both editions")
    pair, other = files["first"], files["second"]
    shared = {field: pair[field] for field in ("date", "origin", "panel", "parties_sha256")}
    require(shared == {k: other[k] for k in shared} and len(shared["panel"]) == 5
            and pair["heard"] != other["heard"] and pair["appeal"] != other["appeal"],
            "The two covers do not make the claimed comparison")
    for key in ("aabar", "cross"):
        require(set(documents[key]["panel"]) < set(shared["panel"])
                and documents[key]["decision"] == "Refused", "Permission record mismatch")
    require(all(documents["aabar"][k] == documents["cross"][k]
                for k in ("date", "panel", "reasons_sha256")), "Different permission records")
    require(documents["aabar"]["reasons_traces"].get("jardine strategic") == 1 and
            "willers" not in documents["aabar"]["reasons_traces"], "Unexpected permission text")
    # Each rule is intentionally simple. No error rate is projected outside these cases.
    actual = {k for k, r in files.items() if r["direction"]}
    by_rule = {
        "no Board judgment": set(),
        "mentions Willers": {k for k, r in files.items() if "willers" in hits(r)},
        "names England and Wales": {k for k, r in files.items()
                                    if any(p.startswith("england ") for p in hits(r))},
        "cites [2016] UKSC 44": {k for k, r in files.items() if "2016 uksc 44" in hits(r)},
        "cites [2016] UKSC 44 or [2018] AC 843": {
            k for k, r in files.items() if {"2016 uksc 44", "2018 ac 843"} & hits(r).keys()},
    }
    errors = {key: dict(extra=sorted(found - actual), missed=sorted(actual - found))
              for key, found in by_rule.items()}
    # Test necessity and sufficiency on recorded examples only. Silence about an
    # invitation in other reasons supplies no negative label about the pleadings.
    witnesses = dict(
        direction_despite_dismissal=sorted(k for k in actual if files[k]["disposition"] == "dismiss"),
        request_without_direction=sorted(k for k, r in files.items() if
                                         r.get("party_request_identified") and k not in actual),
        request_with_direction=sorted(k for k in actual if files[k].get("party_request_identified")),
        direction_despite_uncertain_precedent=sorted(k for k in actual if
            files[k].get("binding_english_precedent") == "uncertain"))
    grouped = defaultdict(list)
    for key, doc in files.items():
        grouped[fingerprint([doc[field] for field in shared])].append(key)
    floor = sum(min(sum(k in actual for k in group), sum(k not in actual for k in group))
                for group in grouped.values())
    return dict(board_readings=list(files), express=sorted(actual), checks=errors,
                witnesses=witnesses,
                common_cover_fields=shared, least_errors_on_those_fields=floor,
                permission_panel=documents["aabar"]["panel"], pdf_minus_html=deltas)


def dated(documents, day):
    # The date is the record date, never the date of an event described retrospectively.
    day = date.fromisoformat(day).isoformat()
    chain = ["picken", "aabar", "cross", "first", "second", "return"]
    known = [k for k in chain if documents[k]["date"] <= day]
    return dict(records=known, shareholder_direction=any(
        documents[k].get("direction", False) for k in known))


def calculate(sources):
    check_source(sources["index"])
    pages, docs = sources["html"], sources["documents"]
    for item in docs.values():
        check_source(item)
        if item["file"].endswith(".pdf"):
            for pin in item["pins"]:
                require(0 < pin["page"] <= item["pages"]
                        and re.fullmatch("[0-9a-f]{64}", pin["page_sha256"]), "Bad PDF locator")
    require(docs["directions-page"]["links"] == [docs["pd"]["url"]] and
            docs["lecture-page"]["links"] == [docs["lecture"]["url"]] and
            docs["lecture-page"]["date"] == docs["lecture"]["date"],
            "Edition or publication date mismatch")
    require(docs["willers-docket"]["links"] == [docs[k]["url"] for k in ("liability", "willers")],
            "Missing Willers decision")
    require(docs["rubis-docket"]["links"] == [docs["rubis-pre"]["url"],
            PREFIX + "jcpc-2024-0031", docs["rubis-full"]["url"]], "Unexpected Rubis links")
    audit, by_cite = screen(pages)
    comparison = compare(docs, by_cite)
    views = {day: dated(docs, day) for day in ("2025-01-01", "2025-02-07", "2025-07-23",
                                                "2025-07-24", "2026-04-16")}
    return dict(screen=audit, comparison=comparison, shareholder_records=views)


def verify(record):
    require(set(record) == {"sources", "findings"}, "Wrong file format")
    findings = calculate(record["sources"])
    require(fingerprint(record["sources"]) == LOCK, "Different sources or readings")
    require(fingerprint(findings) == fingerprint(record["findings"]), "Findings changed")
    return findings


def read():
    data = json.loads(RESULTS.read_text(encoding="utf-8"))
    verify(data)
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--on", type=date.fromisoformat, help="Show the selected shareholder records on YYYY-MM-DD")
    args = parser.parse_args()
    record = read()
    docs = record["sources"]["documents"]
    if args.on:
        view = dated(docs, args.on.isoformat())
        for key in view["records"]:
            row = docs[key]
            print(row["date"], row["citation"], row["reading"], row["url"])
        print("Express English shareholder direction in those records:", view["shareholder_direction"])
    else:
        result = record["findings"]
        print(result["screen"]["pages"], "pages,", result["screen"]["distinct"], "citations,",
              sum(len(d.get("pins", [])) for d in docs.values()), "PDF locators,",
              len(result["comparison"]["checks"]), "rules and",
              len(result["shareholder_records"]), "dated views checked offline")
