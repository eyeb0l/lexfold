"""Two feasible timing tables per body and summer, with a separate restriction on pending work."""
from __future__ import annotations

import csv
from fractions import Fraction

from library import RESEARCH, read

DATA = RESEARCH / "longitudinal"
QUARTERS = ("Q3 2024", "Q3 2025")
TIMES = ("met", "extended", "late")
RESULTS = ("full", "partial", "withheld", "advice", "absent", "pending")
ARCHIVE = "National Archives"


def selected(name):
    with (DATA / name).open(encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            if row["quarter"] in QUARTERS:
                yield row


def tables():
    totals = {(r["body"], r["quarter"]): r for r in selected("panel.csv")}
    choices = {}
    for r in selected("distribution/witness.csv"):
        name, quarter, end = r["body"], r["quarter"], r["endpoint"]
        panel = totals[name, quarter]
        cells = [int(r[t + "_" + o]) for t in TIMES for o in RESULTS]
        margins = [sum(cells[j:j + 6]) for j in range(0, 18, 6)] + [sum(cells[j::6]) for j in range(6)]
        if (min(cells) < 0 or margins != [int(panel[k]) for k in (*TIMES, *RESULTS)]
                or sum(cells) != int(panel["eligible"]) or end != "lo" and cells[5]):
            raise ValueError("Check FOI table for " + name)
        for mode, n in (("broad", 2), ("full", 1)):
            if sum(cells[:n] + cells[6:6+n]) != int(panel[mode + "_" + end]):
                raise ValueError("Wrong endpoint for " + name)
        endpoints = choices.setdefault((name,quarter), {})
        if end in endpoints:
            raise ValueError("Repeated FOI return")
        endpoints[end] = cells
    if (len(choices) != 78 or choices.keys() != totals.keys() or
            any(set(v) != {"lo", "hi", "closed_lo"} for v in choices.values())):
        raise ValueError("Missing FOI return")
    return {name: [choices[name, q] for q in QUARTERS] for name in sorted({name for name, _ in totals})}


def format_result(early, late, fell, five):
    diff = (late - early) * 100
    return dict(
        rates=[f"{float(p):.2%}" for p in (early, late)],
        bars=[float(p * 250) for p in (early, late)],
        change=f"{float(diff):+.2f}".replace("-", "−"), falls=fell, five=five,
    )


def figure():
    records = tables()
    # The initial figure is readable without running a client script.
    example = next(x for x in read(DATA / "distribution/results.json") if (x["start"], x["end"]) == QUARTERS)
    default = example["examples"]["lo"]["minimum"]
    indices = list(records)
    years = [[x[i][end] for x in records.values()] for i, end in enumerate(("hi", "lo"))]
    eligible = [sum(sum(r) for r in rows) for rows in years]
    pending = [sum(r[5] for r in rows) for rows in years]
    series = []
    for mode, title in (("broad", "Full grant or partial withholding"), ("full", "Full grant")):
        entry = default[mode]
        counts = entry["counts"]
        rates = [Fraction(c,n) for c,n in zip(counts, eligible, strict=True)]
        summary = format_result(*rates, entry["falls"], entry["falls_ge_5pp"])
        series.append(dict(key=mode, title=title, counts=counts, **summary))
    if (eligible != [19786, 24027] or pending != [0, 201] or default["both_fell"] != 27
            or [s["change"] for s in series] != ["+2.25", "−1.03"]):
        raise ValueError("Check initial comparison with published data")
    cells = [year[indices.index(ARCHIVE)] for year in years]
    return dict(
        records=records, names=indices, office=ARCHIVE, terms=("Granted in full","Partly withheld",
        "Withheld in full","Advice given","Not held","Pending"), series=series, eligible=eligible,
        both=default["both_fell"], pending=pending, cells=cells, periods=QUARTERS,
    )
