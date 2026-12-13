"""Pair the two readings of each named judge against the Court's own pages."""
from __future__ import annotations

from library import RESEARCH, read

ROOT = RESEARCH / "judgments/assent"

HEADINGS = {
    "order": "Dismiss the appeal",
    "departure": "Keep the two precedents",
    "duty": "Enforce an existing duty",
    "remedial-effect": "An order can have remedial effect",
    "connection": "Require a link to the fiduciary role or breach",
    "causal-role": "Causal reasoning can help",
    "but-for": "Require the ordinary ‘but for’ comparison",
    "consent": "Likely consent cannot replace actual consent",
    "profit-share": "No right to half from the supposed deal alone",
    "murad": "The majority in Murad got the result wrong",
    "allowance": "Allow for work and skill",
    "rate": "The Court chose 25% as a general rate",
    "directors": "Apply the 2006 Act’s directors’ duties to SCPI’s director",
}


def evidence():
    source = read(ROOT / "issues/results.json")
    first = read(ROOT / "issues/positions.json")
    second = read(ROOT / "second/reading.json")
    differences = read(ROOT / "second/results.json")
    alternate = {i["id"]: i for i in second["issues"]}
    writers = source["writers"]
    if any(r["citation"] != source["citation"] for r in (first, second, differences)):
        raise ValueError("Comparisons must concern the same judgment")

    rows, changed = [], []
    for issue in first["issues"]:
        key = issue["id"]
        if issue["statement"] != alternate[key]["statement"]:
            raise ValueError(f"Different questions for {key}")
        panel = []
        for name in writers:
            a, b = [r["readings"][name] for r in (issue, alternate[key])]
            if a["answer"] != b["answer"]:
                changed.append((key, name))
            panel.append(dict(name=name, readings=[a, b], changed=a["answer"] != b["answer"]))
        support = source["support"][key]["panel"]
        rows.append(dict(key=key, title=HEADINGS[key], statement=issue["statement"], panel=panel,
                         yes=support.get("yes", 0), changed=any(r["changed"] for r in panel)))
    expected = [(c["id"], c["writer"]) for c in differences["disagreements"]]
    if (changed != expected or len(rows) != len(HEADINGS) or set(alternate) != set(HEADINGS)
            or differences["comparisons"] != len(rows) * len(writers)):
        raise ValueError("Unpaired opinion or missing second reading")
    return dict(rows=rows, joiners=source["joiners"], counts=source["known_joins"],
                pdf=source["pdf"]["url"], pages=source["pages"])
