"""Keep claim, assent, sources and dissent side by side for every judgment."""
from __future__ import annotations

from collections import Counter
from functools import cache
from itertools import product

from library import RESEARCH, ROUTES, read

BASE = RESEARCH / "judgments/whole"
ANSWERS = {"yes": "Yes", "open": "Open", "none": "None found"}
SELECTIONS = {"both": "Overrule", "added": "Other phrases only", "neither": "Neither search"}
COMPARISONS = {
    "same": "Same point",
    "distinct": "Different points",
    "part": "Partial overlap",
    "open": "Both open",
    "none": "Neither found one",
    "split": "Different answers",
}
COMMON = {
    "matched": "Same point and decision, both stand",
    "undecided": "Same point and decision, both open",
    "related": "Same point, different decisions in a line",
}
YEARS = [("2025", "2025"), ("2024", "2024"), ("2026", "2026 to 1 Dec")]
RULES = [
    ("paired", "Two yes readings",
     "Count a judgment if both readings say yes. Leave it out if both find nothing. You decide the rest."),
    ("challenged", "After a further challenge",
     "Require one of the two original examples to survive review. Reopen a shared negative wherever a later reading found a candidate."),
    ("same_point", "Both defend the same point",
     "Also require the two readings to identify the same proposition and both examples to survive review. Leave all doubtful cases to you."),
]


def index(rows, key):
    items = {r[key]: r for r in rows}
    if len(items) != len(rows):
        raise ValueError(f"Duplicate {key} in the judgment register")
    return items


@cache
def paired():
    return read(BASE / "results.json")


def chart():
    titles = {r["key"]: r["short"] for r in read(BASE.parent / "results.json")["records"]}
    titles["2024-37"] = "RMT and another v Nexus"
    series = [dict(key=r["key"], year=str(r["year"]), name=titles[r["key"]],
                   search=r["search"], rules=r["models"]) for r in paired()["records"]]
    return dict(years=YEARS, rules=RULES, cases=series)


def pdf_pins(selected, locations):
    result = []
    for number in selected:
        row = locations[number]
        result.append(dict(number=number, page=row.get("intended_page", row["page"]),
                           printed=row.get("intended_printed", row.get("printed"))))
    return result


def entry(row, old, locations, point, reviews, changes):
    left, right = row["web"]["answer"], row["paper"]["answer"]
    agreed = left == right
    finding = row["point"] or (left if agreed else "split")
    label = COMPARISONS[finding]
    by_pin = index(locations["pins"], "number")
    members = [finding, f"{left}-{right}"]
    if left == right == "yes":
        members.append("positive")
    if row["models"]["paired"] == "open":
        members.append("unresolved")
    elif row["models"]["challenged"] == "open":
        members.append("reopened")
    if point and point["overlap"] != finding:
        raise ValueError("Proposition comparison mismatch")
    if bool(point) != ("positive" in members):
        raise ValueError("Missing or unexpected proposition comparison")
    if locations["pdf"] != old["pdf"] or locations["html"] not in old["html"]:
        raise ValueError("Edition changed for " + row["key"])
    fragments = {p["fragment"] for p in by_pin.values()}
    if len(fragments) != 1:
        raise ValueError("Check the start of the web judgment")
    papers = []
    search = [row["citation"], old["topic"], old["short"], label]
    for arm, title in (("web", "Web reading"), ("paper", "PDF reading")):
        answer = row[arm]
        pins = pdf_pins(answer["pin"], by_pin)
        search.extend(answer[f] for f in ("authority", "reason", "support"))
        papers.append(dict(answer, title=title, pins=pins, page=by_pin[answer["focus"]]["page"]))
    comparison = None
    if point:
        lookup = {**by_pin, **index(point["additional"], "number")}
        comparison = dict(point, pins=pdf_pins(point["pin"], lookup))
        search.append(point["why"])
    notes = []
    for key in row["reviews"]:
        r = reviews.pop(key)
        if r["citation"] != row["citation"] or r["pdf"] != locations["pdf"]:
            raise ValueError("Review points to a different case")
        notes.append(dict(r, cited=pdf_pins(r["pin"], index(r["pins"], "number"))))
        search.extend(r.get(f, "") for f in ("authority", "reason", "support", "doubt"))
    return dict(row, name=old["short"], topic=old["topic"], label=label,
                finding="|".join(members), screen=row["search"] + ("|wide" if row["search"] != "neither" else ""),
                start=locations["html"] + fragments.pop(), pdf=locations["pdf"], readings=papers,
                earlier=old["label"], comparison=comparison, assessments=notes, changes=changes,
                search_text=" ".join(search))


def publish(pub, chapters, originals):
    source = index(originals, "key")
    locations = index(read(BASE / "locations/results.json")["records"], "citation")
    comparisons = index(read(BASE / "agreements/results.json"), "citation")
    reviews = index(read(BASE / "review/results.json")["records"], "id")
    checks = index(read(BASE / "intersection/results.json")["records"], "citation")
    editions = read(BASE / "editions/results.json")
    changes = {d["citation"] for d in editions["differences"] if d["kind"] in {"reference","wording"}}
    records = []
    pairs = Counter()
    for row in paired()["records"]:
        key, cite = row["key"], row["citation"]
        original = source.pop(key)
        item = entry(row, original, locations.pop(cite), comparisons.pop(cite, None), reviews, cite in changes)
        if compared := item["comparison"]:
            cross = checks.pop(cite)
            challenge = next(n for n in item["assessments"] if n["id"] == cross["review_id"])
            if (any(cross[k] != compared[k] for k in ("overlap", "authority")) or
                    any(cross[k] != challenge[k] for k in ("web", "paper"))):
                raise ValueError("Cross-check differs for " + cite)
            if cross["overlap"] == "same":
                selection = {
                    ("shared", "holds", "holds"): "matched",
                    ("shared", "open", "open"): "undecided",
                    ("line", "holds", "holds"): "related",
                }[cross["authority"], cross["web"], cross["paper"]]
                item["finding"] += "|" + selection
                item["test"] = COMMON[selection]
        pairs[row["web"]["answer"], row["paper"]["answer"]] += 1
        records.append(item)
        pub.include("Judgments", "readings.html#case-" + key, "Two readings of " + item["name"],
                    item["search_text"], cite + " · " + item["label"])
    if source or locations or comparisons or reviews or checks:
        raise ValueError("Unmatched judgment evidence")
    cells = [(a+"-"+b, f"Web {ANSWERS[a].lower()} · PDF {ANSWERS[b].lower()}")
             for a, b in product(ANSWERS, repeat=2) if pairs[a,b]]
    options = [
        ("year", "Year", YEARS),
        ("screen", "Search", [("wide", "Any phrase"), *SELECTIONS.items()]),
        ("finding", "Readings", [("positive", "Both say yes"), *COMPARISONS.items(), *COMMON.items(),
                                 ("unresolved", "Unresolved pair"), ("reopened", "Reopened on review"), *cells]),
    ]
    pub.page("readings", ROUTES["readings"], "judgment_readings", current="report",
             rows=records, options=options, pairs=pairs, answers=ANSWERS, labels=SELECTIONS, chapters=chapters,
             description="Read two assessments of the reasoning in each of 130 Supreme Court judgments. Follow each to the Court’s own PDF.",
             index=("Research", "Judgments", "Paired readings, counterarguments and numbered paragraphs."))
