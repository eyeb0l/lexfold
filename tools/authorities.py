"""Link every judgment–instrument pair in both directions."""
from __future__ import annotations

from collections import defaultdict

from evidence import mark_changes
from library import RESEARCH, read, instrument_id

METHODS = {
    "title":"Full title in HTML",
    "short":"Short name only",
    "pdf":"PDF only",
}
LOCATIONS = {
    "direct":"Provision applied",
    "conditional":"Conditional view",
    "neighbour":"Adjacent provision",
    "structure":"Structure of the award",
    "comparator":"Comparison",
    "borderline":"Disputed boundary",
    "route":"Part of the reasoning",
    "short-name":"Additional search",
}


def publish_authorities(pub, chapters):
    data = read(RESEARCH/"judgments/statutes/results.json")
    laws, cases = defaultdict(list), defaultdict(list)
    labels = dict(data["labels"], unread="Title search only")
    options = [
        ("year","Year",[(y,y if y!="2026" else "2026 to 1 Dec") for y in ("2024","2025","2026")]),
        ("role","Use in the judgment",list(labels.items())),
        ("method","How found",list(METHODS.items())),
    ]
    for r in data["records"]:
        laws[r["instrument"]].append(r)
        cases[r["case"]].append(r)
        r["index"] = instrument_id(r["instrument"])
        r["label"] = labels[r["role"]]
        terms=[r["citation"],r["name"],r["title"],r["instrument"],r["label"],r["reading"] or ""]
        for step in r["provisions"]:
            terms.extend((step["path"],step["provision"]))
            step["label"] = LOCATIONS[step["role"]]
            step["changes"]=[]
            for i, sections in enumerate(step["edits"]):
                if sections:
                    for passage in sections:
                        passage["left"],passage["right"]=mark_changes(passage["before"],passage["after"])
                    step["changes"].append(dict(first=step["texts"][i],second=step["texts"][i+1],sections=sections))
        r["search"]=" ".join(terms)
        pub.include("Legislation in judgments", "authorities.html#"+r["id"],
                    r["name"]+" · "+r["title"], r["search"], r["citation"])
    # Give the year that was actually read in context the opening position.
    rows=sorted(data["records"],key=lambda r:r["date"][:4]!="2025")
    pub.page("authorities","Legislation in judgments","authorities",current="report",
             rows=rows,options=options,data=data,chapters=chapters,methods=METHODS,
             description="Which Act did the Supreme Court apply? Read the dated legislation beside the judgment, or find a comparison and check its context.")
    return laws, cases
