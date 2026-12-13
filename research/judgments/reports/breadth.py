"""A wider look at the candidates excluded by the strict junction grammar."""
from __future__ import annotations

from collections import Counter

from evidence import require
from grammar import FAMILIES


def table(sites, editions, forms):
    body = [s for s in sites if s.pin != "front matter"]
    complete = [s for s in body if s.mark.complete]
    neutral = [s for s in body if s.n and not s.n.missing]
    families = {}
    for family in FAMILIES:
        selection = [s for s in body if s.mark.family == family]
        parsed = [s for s in selection if s.n and not s.n.missing]
        paired = [s for s in parsed if s.mark.complete]
        families[family] = dict(markers=len(selection), complete_neutral=len(parsed), pairs=len(paired),
                                by_status=dict(sorted(Counter(s.mark.status for s in selection).items())))
    by_series = Counter(s.r.series for s in complete)
    require(set(by_series) <= set(forms) and all(v <= forms[k] for k,v in by_series.items()),
            "Series coverage")
    series = {label: dict(forms=forms[label], paired=by_series[label]) for label in sorted(forms)}
    by_year = {}
    for year in ["2024", "2025", "2026"]:
        local = [s for s in body if s.key.startswith(year)]
        by_year[year] = dict(decisions=len({s.key for s in local}),
                             markers=len(local),
                             complete_neutral=sum(bool(s.n and not s.n.missing) for s in local),
                             paired=sum(s.mark.complete for s in local))
    appendix = [s for s in complete if not s.opinion]
    distinct = Counter((s.n, s.r) for s in appendix)
    spoken = {(s.key, s.n, s.r) for s in complete if s.opinion}
    same = {(s.n, s.r) for s in appendix if (s.key, s.n, s.r) in spoken}
    counts = dict(occurrences=len(appendix), distinct=len(distinct),
                  also_in_same_judgment=len(same), spread=dict(Counter(distinct.values())))
    records = [s for s in editions if s["order"] == 1]
    return dict(html=len(editions), bodies=len({s["body"] for s in editions}), pdf=len(records),
                pairs_with_duplicates=sum(s["pairs"] for s in editions),
                incl_front=len(sites), front=len(sites)-len(body), markers=len(body),
                parsed=len(neutral), paired=len(complete), primary_reports=sum(forms.values()),
                pdf_reports=sum(s["pdf_reports"] for s in records),
                order=dict(Counter(s.mark.order for s in complete)),
                separators=dict(Counter(repr(s.mark.separator) for s in complete)),
                neutral_variants=[s.code for s in neutral if s.mark.raw != s.n.label],
                joined_words=[s.code for s in complete if s.mark.joined],
                through=[s.code for s in complete if s.through],
                headings=[s.code for s in body if s.pin.startswith("heading before")],
                matching_year=[s.code for s in body if s.n and s.n.year == s.n.num],
                by_family=families, by_series=series, by_year=by_year, annex=counts)
