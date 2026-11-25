"""Build derived graph and identify discrepancies between two observable link channels."""

from collections import Counter, defaultdict
import csv, gzip, json
from pathlib import Path
import re
from itertools import islice
from corpus import DATA

ROOT = DATA.parent


def instrument(uri):
    match = re.search(
        r"(?:https?://www\.legislation\.gov\.uk/(?:id/)?)([a-z]+/\d{4}/\d+)(?:/|$)", uri
    )
    return match[1] if match else None


def analyse():
    records = json.load(gzip.open(DATA / "corpus.json.gz"))["records"]
    ids = {r["id"] for r in records}
    summary = []
    graph = []
    tagged = set()
    named = set()
    for record in records:
        key = record["id"]
        links = defaultdict(lambda: defaultdict(set))
        counts = Counter()
        resolved = 0
        for source, method, target in record["edges"]:
            counts[method] += 1
            dest = instrument(target)
            if not dest:
                continue
            resolved += 1
            if dest == key:
                continue
            bucket = links[dest][method]
            bucket.add(source)
            if dest in ids:
                (named if method == "SampleTitle" else tagged).add((key, dest))
        for dest, methods in sorted(links.items()):
            graph.append(
                dict(
                    source=key,
                    target=dest,
                    inSample=dest in ids,
                    methods={m: sorted(s) for m, s in methods.items()},
                )
            )
        summary.append(
            dict(
                id=key,
                title=record["title"],
                field=record["field"],
                provisions=len(record["provisions"]),
                unique=len({p["uri"] for p in record["provisions"]}),
                named=counts["SampleTitle"],
                tagged=sum(counts.values()) - counts["SampleTitle"],
                unresolved=sum(counts.values()) - resolved,
                extent=record["extent"],
                sha256=record["sha256"],
                source=record["source"],
            )
        )
    out = dict(
        summary=summary,
        graph=graph,
        overlap=dict(
            both=len(named & tagged),
            namedOnly=len(named - tagged),
            taggedOnly=len(tagged - named),
        ),
    )
    (DATA / "analysis.json").write_text(
        json.dumps(out, ensure_ascii=False, separators=(",", ":"))
    )
    with (DATA / "instruments.csv").open("w") as f:
        writer = csv.DictWriter(f, fieldnames=summary[0].keys())
        writer.writeheader()
        writer.writerows(summary)
    print(out["overlap"])


if __name__ == "__main__":
    analyse()
