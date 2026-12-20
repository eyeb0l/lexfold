"""Publish the paragraph directions, including competing readings and changes of speaker."""
from __future__ import annotations

from collections import Counter, defaultdict
from functools import cache

from library import ROUTES, read
from paragraphs import BASE, books, key

HERE = BASE / "follow"
LABELS = {
    "found": "Found", "near": "Partial", "miss": "Miss", "other": "Another text",
    "open": "Open", "split": "Two references joined", "local": "In this judgment",
}


def anchor(k):
    return "dir-" + k.replace(".", "-")


def cite(k):
    yy, n, source, ordinal = k.split(".")
    return f"[20{yy}] UKSC {n}", int(source), ordinal


@cache
def context():
    other = read(HERE / "whose/results.json")["rows"]
    notes = {}
    for note in read(HERE / "notes.json"):
        for k in note["keys"]:
            if k in notes:
                raise ValueError("Duplicate later check " + k)
            notes[k] = note
    return other, notes


LANGUAGES = {
    "BUL": "Bulgarian", "CES": "Czech", "DAN": "Danish", "DEU": "German", "ELL": "Greek",
    "ENG": "English", "EST": "Estonian", "FIN": "Finnish", "FRA": "French", "HRV": "Croatian",
    "HUN": "Hungarian", "ITA": "Italian", "LAV": "Latvian", "LIT": "Lithuanian", "MLT": "Maltese",
    "NLD": "Dutch", "POL": "Polish", "POR": "Portuguese", "RON": "Romanian", "SLK": "Slovak",
    "SLV": "Slovenian", "SPA": "Spanish", "SWE": "Swedish",
}


@cache
def reports():
    return read(HERE / "reports/results.json")


def editions():
    study = reports()
    if study["languages"].keys() != LANGUAGES.keys():
        raise ValueError("Check report languages")
    for key, language in sorted(LANGUAGES.items(), key=lambda row: row[1]):
        locations = study["evidence"]["reports"][key]
        facts = study["languages"][key]
        yield dict(language=language, pdf=locations["pdf"]["url"], xhtml=locations["xhtml"]["url"],
                   pages=facts["pages"], faust=facts["faust_in_30"])



def origins():
    other, notes = context()
    urls = [r[fmt] for r in editions() for fmt in ("pdf", "xhtml")]
    yield "twentyfive#language-reports", "Swiss International in 23 languages", urls
    for k in sorted(other.keys() | notes.keys()):
        citation, source, _ = cite(k)
        label = f"{citation} [{source}] · {other[k]['to'] if k in other else notes[k]['title']}"
        sources = [u for u, _, _ in other.get(k, {}).get("sources", [])]
        sources += [u for u, _ in notes.get(k, {}).get("sources", [])]
        sources.extend(item["url"] for item in reports()["direction_register"].get(k, ()))
        yield "directions#" + anchor(k), label, sources


def places(book, numbers):
    if any(not 1 <= n <= len(book["pages"]) for n in numbers):
        raise ValueError("Invalid paragraph page")
    return [(n, book["pages"][n-1][0]) for n in numbers]


def attach(judgments):
    """Give every decision a route to its first direction, usable even without script."""
    first = {}
    counts = Counter()
    for k in read(HERE / "results.json")["rows"]:
        number = key(cite(k)[0])
        first.setdefault(number, anchor(k))
        counts[number] += 1
    for row in judgments:
        number = row["key"]
        row["directions"] = (f"directions.html?case={number}#" + first[number], counts[number]) if number in first else None
    if len(counts) != 116 or sum(r["directions"][1] for r in judgments if r["directions"]) != 1378:
        raise ValueError("Missing routes to judgment references")


def register(judgments):
    raw = read(HERE / "results.json")["rows"]
    reviewed = read(HERE / "contest.json")
    comparison = read(HERE / "comparison.json")
    aid = read(HERE / "places.json")
    other, notes = context()
    titles = {r["citation"]: r["short"] for r in judgments}
    warnings = {k: codes for screen in comparison["screens"].values() for k, codes in screen["alarms"].items()}
    readings, families = [], defaultdict(list)
    neighbours = Counter(k.rsplit('.', 1)[0] for k in raw)
    mixed = {k for keys in comparison["destination"]["first"]["case"]["mixed"] for k in keys}
    for k, row in raw.items():
        citation, source, ordinal = cite(k)
        book = books()[citation]
        reverse = ordinal.startswith("r")
        code, extra, note = row["reading"]
        check = row.get("challenge")
        contest = reviewed.get(k)
        cross = other.get(k)
        if (code == "other") != bool(cross) or not (1 <= row["pages"][0] <= row["pages"][1]):
            raise ValueError("Wrong numbering scheme or page at " + k)
        tags = []
        if "previous" in row:
            tags.append("first")
        if check:
            tags += ["second", "agree" if code == check[0] else "change"]
        if contest:
            tags.append("review")
        if k in warnings:
            tags.append("warning")
        if k in mixed:
            tags.append("mixed")
        if k in notes:
            tags.append("more")
        if "pdf_address" in row:
            tags.append("editions")
        if k in aid:
            tags.append("aid")
        item = dict(
            id=anchor(k), name=titles[citation], cite=citation, case=key(citation), key=k,
            several=neighbours[k.rsplit('.', 1)[0]] > 1,
            source=source, ordinal=int(ordinal.lstrip("r")), reverse=reverse,
            pattern="supplementary" if reverse else "primary", page=row["pages"][0], end=row["pages"][1],
            points=row["direction"], address=row["address"], previous=row.get("previous"),
            targets=[] if cross else places(book, row["targets"]),
            pdf_address=row.get("pdf_address"), pdf_targets=places(book, row.get("pdf", [])),
            pdf=book["pdf"], html=book["html"], answer=code, why=note,
            extra=places(book, extra), aid=aid.get(k, []), other=cross,
            second=check, second_pins=places(book, check[1]) if check else [],
            editorial=contest, editorial_pins=places(book, contest["pins"]) if contest else [],
            alternatives=reports()["direction_register"].get(k, ()),
            later=notes.get(k), flags=tags, warning=warnings.get(k), also=[],
        )
        readings.append(item)
        if not reverse and not cross:
            families[(citation, item["points"], item["address"])].append(item)
    for siblings in families.values():
        if len(siblings) > 1:
            for r in siblings:
                r["flags"].append("repeat")
                r["also"] = [(s["id"], s["source"], s["ordinal"], LABELS[s["answer"]])
                             for s in siblings if r is not s]
    counts = Counter(tag for r in readings for tag in r["flags"])
    if (len(readings), len(families), sum(bool(r["other"]) for r in readings),
            counts["aid"], counts["second"], counts["change"], counts["mixed"],
            counts["first"], counts["editions"]) != (1378, 1151, 25, 24, 202, 9, 25, 116, 4):
        raise ValueError("Check the reference register against the study")
    return readings


def publish(pub, chapters, judgments):
    rows = register(judgments)
    cases = {r['case']: r['cite'] + ' · ' + r['name'] for r in rows}
    facets = [
        ("case", "Judgment", list(cases.items())),
        ("answer", "First reading", [(k, LABELS[k]) for k in ("found", "near", "miss", "other")]),
        ("check", "Explore", [
            ("second","Read twice"), ("change", "Changed on second reading"), ("agree","Repeated answer"),
            ("review","Editorial review"), ("warning","Number check failed"), ("mixed","Same destination, different answers"),
            ("repeat","Repeated destination"), ("editions","Different PDF number"), ("aid","Suggested pages"),
            ("first","In first study"), ("more","Further source check"),
        ]),
        ("pattern","Word order",[("primary","Number first"), ("supplementary","Direction first")]),
    ]
    for r in rows:
        if r["answer"] in ("miss", "other") or r["editorial"]:
            pub.include("Judgments", "directions.html#" + r["id"],
                        f"{r['name']} [{r['source']}] · {r['address']} {r['points']}",
                        " ".join([r["cite"], r["why"], (r["other"] or {}).get("owner", ""),
                                  (r["later"] or {}).get("body","")]), "Following a reference")
    pub.page("directions", ROUTES["directions"], "directions", current="report", chapters=chapters,
             rows=rows, labels=LABELS, options=facets,
             description="Follow the paragraph numbers in UK Supreme Court judgments. Check the first reading, try another page and see where a quotation begins and ends.",
             index=("Research", "Judgments", "Paragraph directions, page links and alternative readings in 130 Supreme Court judgments."))
