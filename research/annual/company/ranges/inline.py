"""Inspect numbered alternatives for references in inline substitutions."""
from __future__ import annotations

from collections import Counter
import csv
import gzip
import json

from sources import BLOCK, HERE, LEG, PARA, ancestors, number, read, require, words


ALIGNMENT = HERE / "../../display/alignment.json.gz"


def aligned():
    pages = json.loads(gzip.decompress(ALIGNMENT.read_bytes()))["documents"]
    require(len(pages) == 73, "Display sample")
    return {p["key"]: p for p in pages}


def earlier():
    study = HERE.parents[1]
    cases = {}
    for path, group, find in [
        ("results.json", "flags", lambda r: r["key"]),
        ("blocks/results.json", "rows", lambda r: r["uri"].split(".uk/")[-1]),
        ("blocks/limits/comparisons.json", "rows", lambda r: r["act"] + "/enacted"),
        ("display/outward/local.json", "", lambda r: r["key"]),
    ]:
        data = json.loads((study / path).read_text())
        for record in data[group] if group else data:
            key = (find(record), record["index"])
            require(key not in cases, "Overlap in earlier selections")
            cases[key] = path
    require(len(cases) == 267, "Check earlier sample")
    return cases


def home(node, parents):
    return next((a for a in ancestors(node, parents) if a.tag in BLOCK), None)


def exterior(node, parents):
    chain = [node, *ancestors(node, parents)]
    outer = max((i for i, n in enumerate(chain) if n.tag in BLOCK), default=-1)
    outside = chain[outer + 1:]
    target = next((n for n in outside if n.tag == LEG + "P1"), None)
    passage = next((n for n in outside if n.tag in PARA and n.get("id")), None)
    return target, passage


def around(paragraph):
    if paragraph is None:
        return None
    clause = paragraph.find("./" + paragraph.tag + "para/" + LEG + "Text")
    return words(clause) if clause is not None else None


def path(node, parents):
    labels = []
    for n in (node, *ancestors(node, parents)):
        if n.tag in BLOCK:
            break
        if n.tag in PARA:
            labels.append([n.tag.removeprefix(LEG), number(n)])
    return labels[::-1]


def printed(n):
    if n.tag in PARA:
        return number(n)
    # Parts, Chapters and Schedules. A ListItem can be numbered implicitly.
    explicit = n.find(LEG + "Number")
    return words(explicit).lower() if explicit is not None else None


def locate(n, parents):
    first, para = exterior(n, parents)
    labels = path(n, parents)
    return dict(node=n.get("id"), tag=n.tag.removeprefix(LEG), number=printed(n), path=labels,
                host=first.get("id") if first is not None else None,
                provision=para.get("id") if para is not None else None,
                instruction=around(para), beginning=words(n)[:144])


def inspect(edition, view, previous):
    parents = edition.parents
    require(len(edition.local) == len(view["rows"]), "Check internal sequence")
    for mark, index in edition.local.items():
        chain = list(ancestors(mark, parents))
        if not any(a.tag == LEG + "InlineAmendment" for a in chain):
            continue
        target = edition.identifiers[mark.get("Ref")]
        shown = view["rows"][index - 1]
        require((index, words(mark), target.get("id")) == (shown["index"], shown["label"], shown["ref"]),
                "Display alignment for inline reference")
        src, _ = exterior(mark, parents)
        block = home(mark, parents)
        dest = home(target, parents)
        host = src.get("id") if src is not None else None
        record = dict(edition=edition.key, index=index, label=words(mark), host=host,
                      source=shown["source_page"], text=shown["line"],
                      inside=block is not None, to_block=dest is not None,
                      target=locate(target, parents), earlier=previous.get((edition.key, index)))
        if block is None and src is not None and printed(target):
            alternatives = []
            for node in src.iter(target.tag):
                quote = home(node, parents)
                if (quote is None or quote is dest or printed(node) != printed(target)
                        or exterior(node, parents)[0] is not src):
                    continue
                alternatives.append(locate(node, parents))
            record["alternatives"] = alternatives
        yield record


def counts(rows):
    primary = [r for r in rows if not r["inside"]]
    candidates = [r for r in primary if r.get("alternatives")]
    return dict(total=len(rows), outer=len(primary), in_blocks=len(rows) - len(primary),
                into_blocks=sum(r["to_block"] for r in primary),
                numbered=sum(bool(r["target"]["number"]) for r in primary),
                alternatives=len(candidates), into_other_host=sum(r["host"] != r["target"]["host"] for r in candidates),
                alternative_sizes=dict(Counter(str(len(r["alternatives"])) for r in candidates)),
                findings=dict(Counter(r["finding"] for r in candidates)),
                previous=dict(Counter(r["earlier"] for r in candidates if r["earlier"])))


def annotate(rows):
    judgements = {}
    for group in csv.DictReader(read("inline-readings.tsv").decode().splitlines(), delimiter="\t"):
        for index in group["links"].split():
            key = group["edition"], int(index)
            require(key not in judgements and group["finding"] in {"match", "alternative"}, "Inline reading")
            judgements[key] = group
    for r in rows:
        if r.get("alternatives"):
            group = judgements.pop((r["edition"], r["index"]))
            r.update(finding=group["finding"], grounds=group["grounds"])
    require(not judgements, "Unused alternatives")
    return counts(rows)
