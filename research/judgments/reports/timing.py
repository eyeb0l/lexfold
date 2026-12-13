"""When does the second identifier first appear in another observed judgment?"""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date

from evidence import STUDY, read, require
from grouping import DIRECTIONS, chronology_peers


def available(group, current, days):
    site = days[current.key]
    peers = sorted((s for s in group if s.code != current.code), key=lambda s: (days[s.key], s.code))
    if not peers:
        return "never", ""
    first = peers[0]
    if days[first.key] < site:
        return "earlier", first.code
    if days[first.key] > site:
        return "later", first.code
    local = [s for s in peers if s.key == current.key]
    if local:
        return "same judgment", local[0].code
    return "same day", first.code


def chronology(sites, choices, pairs):
    by_key = {entry["key"]: entry for entry in choices.values()}
    eligible, markers, pool = {}, defaultdict(list), defaultdict(list)
    days = {k: row["handed"] for k, row in by_key.items()}
    for site in sites:
        if site.mark.complete:
            pool[site.n.label].append(site)
        if site.n and site.n.court == "UKSC" and site.pin != "front matter":
            markers[site.key].append(site)
            if site.opinion and site.n.label in choices:
                eligible[site.code] = site
    passages, collapsed = [], []
    for pair in pairs:
        src, dest = pair["source"], pair["target"]
        when = pair["timing"]
        target = by_key[dest]["citation"]
        require(days[src] == pair["handed"] and days[dest] == pair["cited"]
                and (date.fromisoformat(days[src])-date.fromisoformat(days[dest])).days == pair["until_reasons"],
                "Differing judgment dates")
        computed = ("before" if days[dest] < pair["start"] else
                    "after" if days[dest] > pair["end"] else "hearing interval")
        require(computed == when, "Hearing interval changed")
        decisions = []
        for location in pair["sites"]:
            pos = location["ordinal"]
            require(1 <= pos <= len(markers[src]), "Citation ordinal outside judgment")
            site = markers[src][pos-1]
            require(eligible.pop(site.code, None) == site and site.pin == location["pin"]
                    and site.n.label == target and site.block == location["block"]
                    and site.page == location["page"], "Chronology mismatch at " + site.code)
            seen, where = available(pool[target], site, days)
            decisions.append(site.mark.complete)
            passages.append(dict(code=site.code, source=src, target=dest, pin=site.pin, page=site.page,
                                 ordinal=pos, timing=when, until_reasons=pair["until_reasons"],
                                 paired=site.mark.complete, report=site.r.label if site.mark.complete else "",
                                 first_other=seen, at=where))
        collapsed.append((when, any(decisions)))
    require(not eligible and len(passages) == 97 and len(collapsed) == 92, "Passage coverage")
    results = {}
    for period in ("before", "hearing interval", "after"):
        group = [r for r in passages if r["timing"] == period]
        ps = [paired for when, paired in collapsed if when == period]
        absent = [r for r in group if not r["paired"]]
        results[period] = dict(sites=len(group), paired=len(group)-len(absent), edges=len(ps), edges_paired=sum(ps),
                               papers=len({r["source"] for r in group}),
                               with_pair=len({r["source"] for r in group if r["paired"]}),
                               missing=dict(Counter(r["first_other"] for r in absent)))
    return results, passages


def timing(sites, choices):
    pairs = read(STUDY / "chronology/results.json")["pairs"]
    summary, passages = chronology(sites, choices, pairs)
    dates = {row["key"]: row["handed"] for row in choices.values()}
    rows = [s for s in sites if s.mark.complete]
    counts, records = {}, []
    for direction in DIRECTIONS:
        counts[direction], entries = chronology_peers(rows, direction, dates)
        records.extend(entries)
    years = dict(neutral_after=[s.code for s in rows if s.n.year > dates[s.key][:4]],
                 report_after=[s.code for s in rows if s.r.year[1:5] > dates[s.key][:4]],
                 report_before_neutral=[s.code for s in rows if s.r.year[1:5] < s.n.year],
                 year_difference=dict(sorted(Counter(int(s.r.year[1:5])-int(s.n.year) for s in rows).items())))
    return dict(chronology=summary, peers=counts, years=years), passages, records
