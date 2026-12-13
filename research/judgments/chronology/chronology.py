"""Compare reasons delivered by each hearing day with later, cited judgments."""
from __future__ import annotations

from collections import Counter
import csv
from datetime import date
from hashlib import sha256
from itertools import product
import sys
from urllib.parse import urlsplit

from html_check import HERE, OUTPUT, canonical, inputs, read_json, require, sequence
from hearings.check import check as hearing_check

# The previous study has its own paper.py. Use the specific PDF reader here.
sys.path.insert(0, str(HERE / 'paper'))
try:
    from verify_pdf import read_reviews, verify as pdf_check
finally:
    sys.path.pop(0)

PLAN = "14002aa46011deb17101f3bf60a978676d85203de7a59e89b6b18a99937ccdeb"
# A working crosswalk between two editorial vocabularies. It does not turn either
# reading into ground truth. The timing analysis uses neither set of labels.
ROLES = {"point":"rule", "example":"example", "context":"background", "limit":"distinction",
         "submission":"submission", "update":"history"}


def days(a, b):
    return (date.fromisoformat(a) - date.fromisoformat(b)).days


def window(start, end, published, target):
    """Return one category, preserving both kinds of ties and all later dates."""
    require(start <= end <= published, "Invalid source dates")
    if target > published:
        return "later"
    if target == published:
        return "same delivery"
    if target > end:
        return "after"
    if target >= start:
        return "hearing interval"
    return "before"


def read_uses():
    with (HERE / "uses.tsv").open(encoding="utf-8", newline="") as data:
        sheet = csv.DictReader(data, delimiter="\t")
        require(sheet.fieldnames == ["source","paragraph","target","use","reading"], "HTML columns")
        rows = list(sheet)
    for item in rows:
        require(None not in item and item["use"] in ROLES and item["reading"].strip(),
                "Invalid HTML reading")
    return rows


def compare(html, mentions, uses, reviews):
    require(set(html) == set(mentions), "Census mismatch")
    require(len(uses) == len(reviews), "Different numbers of readings")
    sites = []
    for key, doc in html.items():
        actual = sequence(doc)
        retained = [hit for hit in doc["hits"] if not hit.get("heading")]
        for ordinal, ((target, pin, annex, names), raw, ink) in enumerate(
                zip(actual, retained, mentions[key], strict=True), 1):
            require(target == ink["target"] and annex == (ink["pin"] == "annex"),
                    f"Citation disagreement {key} no. {ordinal}")
            if target not in html:
                require(int(target[:4]) < 2024 and not pin and not names, "Unknown recent case")
                continue
            require(not annex and pin == ink["pin"] and key != target,
                    f"Review dated reference {key} to {target}")
            require(len(sites) < len(uses), "Missing readings")
            use, review = uses[len(sites)], reviews[len(sites)]
            require((key, pin, target) == (use["source"], use["paragraph"], use["target"]),
                    f"Check HTML review {key} [{pin}]")
            require((key, ordinal, target, pin, ink["page"], names[0]) ==
                    (review["source"], int(review["ordinal"]), review["target"], review["pin"],
                     int(review["page"]), review["authors"]), f"Check PDF review {key} [{pin}]")
            sites.append(dict(
                source=key, target=target, pin=pin, page=ink["page"], block=raw["block"],
                ordinal=ordinal, authors=names[0], heading=names[1], identity=review["identity"],
                reading=use["reading"], use=use["use"], second=review["note"], role=review["role"],
                different=ROLES[use["use"]] != review["role"],
            ))
    require(len(sites) == len(uses), "Unused review")
    return sites


def combine(sites, dates):
    pairs = {}
    for site in sites:
        a, b = site["source"], site["target"]
        if (a,b) not in pairs:
            x, y = dates[a], dates[b]
            issued, cited = x["handed"], y["handed"]
            require(x["dates"] == sorted(set(x["dates"])) and
                    (x["dates"][0], x["dates"][-1]) == (x["start"], x["end"]),
                    f"Hearing endpoint mismatch {a}")
            pairs[a,b] = dict(
                source=a, target=b, start=x["start"], end=x["end"], handed=issued,
                cited=cited, heard=y["start"], listed=cited in x["dates"],
                timing=window(x["start"], x["end"], issued, cited),
                from_end=days(cited, x["end"]), until_reasons=days(issued, cited), sites=[])
        pairs[a,b]["sites"].append({k:v for k,v in site.items() if k not in ("source","target")})
    return list(pairs.values())


def totals(rows):
    return dict(pairs=len(rows), citing=len({r["source"] for r in rows}),
                cited=len({r["target"] for r in rows}), occurrences=sum(len(r["sites"]) for r in rows))


def shifts(rows, dates):
    """Test all combinations of the recorded alternative intervals."""
    choices = {k:[r, *r["alternatives"]] for k,r in dates.items() if r["alternatives"]}
    results = Counter()
    for picked in product(*choices.values()):
        alt = dict(zip(choices, picked, strict=True))
        first = last = moved = 0
        for row in rows:
            a = alt.get(row["source"], row)
            first += row["cited"] > a["start"]
            last += row["cited"] > a["end"]
            moved += window(a["start"], a["end"], row["handed"], row["cited"]) != row["timing"]
        results[first, last, moved] += 1
    return [dict(after_first=a, after_last=b, changed=c, configurations=n)
            for (a,b,c),n in sorted(results.items())]


def summaries(rows, dates):
    groups = {}
    for status in ["before","hearing interval","after","same delivery","later"]:
        groups[status] = totals([r for r in rows if r["timing"] == status])
    after = [r for r in rows if r["timing"] == "after"]
    short = sorted(after, key=lambda r:r["until_reasons"])
    # Remove sites and regroup. Removing a dissent must not remove another
    # justice's use of the same authority.
    checks = {}
    for name, keep in [
        ("without updates", lambda s:s["use"] != "update"),
        ("without labelled dissents", lambda s:s["heading"] != "dissenting"),
        ("without separate headings", lambda s:not s["heading"]),
        ("proposition in both readings", lambda s:s["use"] == "point" and s["role"] == "rule"),
    ]:
        reduced = [dict(r,sites=[s for s in r["sites"] if keep(s)]) for r in rows]
        reduced = [r for r in reduced if r["sites"]]
        checks[name] = dict(all=totals(reduced), after=totals([r for r in reduced if r["timing"]=="after"]),
                            least_lead=min(r["until_reasons"] for r in reduced))
    with_earlier = {k for k,v in dates.items() if v["earlier_outcome"]}
    return dict(
        all=totals(rows), intervals=groups, endpoint_tests=shifts(rows,dates),
        cited_with_earlier_outcome=sorted({r["target"] for r in rows} & with_earlier),
        citing_with_earlier_outcome=sorted({r["source"] for r in rows} & with_earlier),
        last_day_before_2024=sum(v["end"]<"2024-01-01" for v in dates.values()),
        same_hearing_day=totals([r for r in rows if r["listed"]]),
        target_argument_began_later=totals([r for r in after if r["heard"] > r["end"]]),
        from_last_day=[min(r["from_end"] for r in after), max(r["from_end"] for r in after)],
        next_day=totals([r for r in after if r["from_end"] == 1]),
        smallest_lead=[(r["source"], r["target"], r["until_reasons"]) for r in short[:2]],
        variants=checks)


def records():
    require(sha256((HERE / "protocol.md").read_bytes()).hexdigest() == PLAN, "Plan changed")
    dates = hearing_check()
    paper = pdf_check()
    html = canonical(read_json(OUTPUT))
    mentions = read_json(HERE / "paper/mentions.json")
    sites = compare(html, mentions, read_uses(), read_reviews())
    pairs = combine(sites, dates)
    cohort, pages = inputs()
    require(set(cohort) == set(dates) == set(html), "Check coverage")
    require(all(dates[k]["handed"] == v["handed"] for k,v in cohort.items()), "Changed dates")
    require(all(x["until_reasons"] > 0 for x in pairs), "Examine same-day or later citations")
    counts = Counter()
    for doc in html.values():
        counts.update(doc["hosts"])
    anchors = [(k,pin,text,href) for k,v in html.items() for pin,text,href in v["case_links"]]
    same = [(k,p,t) for k,p,t,u in anchors if urlsplit(u).path == "/uksc/"+k.replace("-", "/")]
    folds = [url for row in cohort.values() for url in row["html"]]
    forms = [hit for doc in html.values() for hit in doc["hits"]]
    sources = [key for key,doc in html.items() if doc["hosts"]]
    return dict(
        HTML=dict(copies=len(folds), texts=len({pages[u]["sha256"] for u in folds}),
                  judgments=len(html), forms=len(forms),
                  standalone=sum(bool(r.get("heading")) for r in forms),
                  annex=sum(bool(r.get("annex")) for r in forms),
                  cross_block=sum("through" in r for r in forms),
                  other=dict(Counter(v[2] for d in html.values() for v in d["variants"])),
                  links=dict(counts), linked_judgments=sources, same_path=same),
        PDF={k:v for k,v in paper.items() if k != "originals"},
        readings=dict(first=dict(Counter(s["use"] for s in sites)), second=dict(Counter(s["role"] for s in sites)),
                      differences=sum(s["different"] for s in sites),
                      headings=dict(Counter(s["heading"] or "other" for s in sites))),
        dates=summaries(pairs,dates), pairs=pairs)


if __name__ == "__main__":
    import json
    result = records()
    print(json.dumps({k:v for k,v in result.items() if k != "pairs"}, indent=2))
