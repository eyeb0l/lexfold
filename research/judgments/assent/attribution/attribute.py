"""Locate the two earlier screens within sets of reasons. No network or judgment text output."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
import io
import json
import lzma
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
COURT = HERE.parents[1]
sys.path[:0] = [str(HERE.parent / "headings"), str(COURT / "chronology"), str(COURT)]
try:
    import bylines
    import html_check
    import destinations
    import pins
    from bylines import digest, require
    from read_html import extract
    import screen
finally:
    del sys.path[:3]

read = html_check.read_json


def validate_inputs():
    for name, expected in read(HERE / "inputs.json").items():
        require(digest((COURT / name).read_bytes()) == expected, f"Changed input {name}")


def orders(register, readings):
    """Use the writers' coarse recommendations only when the two readings match."""
    expected = {(citation, n) for citation, case in register.items() if len(case["bylines"]) > 1
                for n, _ in enumerate(case["bylines"], 1)}
    answers = {}
    for trial in readings:
        seen = set()
        for row in trial:
            key = row["citation"], row["order"]
            require(key in expected and key not in seen, f"Unexpected disposition {key}")
            seen.add(key)
            case = register[key[0]]
            by = case["bylines"][key[1] - 1]
            require(row["authors"] == by["authors"], f"Writer mismatch {key}")
            require(any(by["first"] <= p <= by["last"] for p in row["pins"]),
                    f"No disposition evidence in opinion {key}")
            require(row["result"] in {"allow", "dismiss", "part", "mixed"}, "Revisit result codes")
            require(row["basis"] in {"express", "joined"}, "Revisit basis")
            answer = row["result"], row["basis"]
            require(answers.setdefault(key, answer) == answer, f"Reconcile disposition {key}")
        require(seen == expected, "Order coverage")
    require(len(readings) == 2, "Both order readings needed")
    return answers


def check_earlier_pins(cases):
    with (COURT / "second/decisions.tsv").open(encoding="utf-8", newline="") as source:
        raw = list(csv.DictReader(source, delimiter="\t"))
    pins = {row["citation"]:row["match_pins"] for row in raw}
    require(len(pins) == len(raw), "Duplicate word reading")
    for case in cases:
        observed = ",".join(m["family"] + "@" + m["pin"] for m in case["matches"])
        require(pins.pop(case["citation"], "") == observed, "Earlier word locations differ")
    require(not pins, "Unused word reading")


def classify(case, recommendations):
    """Heading support and an editorial reading of the outcome are different tests."""
    bylines = case["bylines"]
    require(len(recommendations) == len(bylines), "Order count")
    panel = set(case["panel"])
    require(len(panel) == len(case["panel"]) > 0, "Invalid panel")
    votes = {}
    groups = []
    for by, result in zip(bylines, recommendations):
        require(not by["qualified"] and not by["court"], "Unresolved heading")
        members = set(by["authors"] + by["agree"])
        require(members and members <= panel, "Member absent from panel")
        groups.append(members)
        for name in members:
            require(votes.setdefault(name, result) == result, "Conflicting orders for a shared judge")
    require(panel == votes.keys(), "Missing role")
    if len(bylines) == 1:
        return ["sole"]
    # Exclude a writer with different results on joined appeals from a single
    # combined outcome. No single code below is a ruling on either appeal.
    leaders = [r for r, n in Counter(votes.values()).items() if r != "mixed" and 2*n > len(panel)]
    require(len(leaders) == 1, "No clear outcome under the stated assumptions")
    classes = []
    for members, result in zip(groups, recommendations):
        if result == "mixed":
            classes.append("split")
        elif 2*len(members) > len(panel):
            require(result == leaders[0], "Heading and proposed outcome disagree")
            classes.append("majority")
        else:
            classes.append("aligned" if result == leaders[0] else "opposed")
    return classes


def locate(pin, hit, bounds, positions):
    """Check the paragraph interval and the whole opinion interval independently."""
    pins.check_pin(pin, hit, bounds, positions)
    owned = [n for n, by in enumerate(bounds, 1)
             if by["heading"] < hit["block"] <= by["text_end"]]
    require(len(owned) == 1, "Unassigned or overlapping location")
    return owned[0]


def label(by):
    return "dissenting" if by["dissent"] else "concurring" if by["concurring"] else ""


def word_hits(row, edition, bounds, positions, original):
    """Do not substitute a PDF page for an HTML paragraph or discard duplicate words."""
    require(row["citation"] == edition["citation"], "Wrong word edition")
    for n, (hit, mark) in enumerate(zip(edition["matches"], row["matches"], strict=True), 1):
        require((hit["expression"], hit["family"]) == (mark["expression"], mark["family"]),
                "Word disagreement")
        pin = mark["family"] + "@" + mark["pin"]
        opinion = locate(pin, hit, bounds, positions)
        if original is not None:
            pins.check_pin(pin, hit, bounds, positions, original)
        require(mark["selected"] == (n in row["evidence"]), "Changed selection")
        yield dict(kind="word", ordinal=n, block=hit["block"], pin=mark["pin"],
                   opinion=opinion, item=mark["family"], group=row["group"],
                   selected=int(mark["selected"]), timing="", first="", second="")


def cited_hits(row, document, bounds, positions, pairs, is_primary):
    retained = [hit for hit in document["hits"] if not hit.get("heading")]
    expected = {s["ordinal"]:(pair, s) for pair in pairs for s in pair["sites"]}
    require(len(expected) == sum(len(pair["sites"]) for pair in pairs), "Duplicate site ordinal")
    for n, hit in enumerate(retained, 1):
        if not hit.get("pin"):
            require(n not in expected, "Missing citation location")
            continue
        require(n in expected and "through" not in hit and not hit.get("annex"), "Unexpected citation")
        pair, site = expected.pop(n)
        target = "[{}] UKSC {}".format(*pair["target"].split("-"))
        require(hit["form"] == target and hit["pin"] == site["pin"], "Wrong citation or paragraph")
        require(pair["source"] == row["key"] == document["key"], "Source mismatch")
        require(not is_primary or site["block"] == hit["block"], "Wrong citation block")
        pin = site["pin"].replace("heading before ", "h")
        opinion = locate("cite@" + pin, dict(family="cite", block=hit["block"]), bounds, positions)
        by = bounds[opinion-1]
        require(hit["byline"] == by["heading"], "Different attribution in citation study")
        expected_names = [re.sub(r"^(Lord |Lady |Sir Declan )", "", name) for name in by["authors"]]
        require(re.split(r", | and ", site["authors"]) == expected_names, "Wrong named author")
        require(site["heading"] == label(by), "Different heading label")
        yield dict(kind="citation", ordinal=n, block=hit["block"], pin=pin,
                   opinion=opinion, item=pair["target"], group="", selected="",
                   timing=pair["timing"], first=site["use"], second=site["role"])
    require(not expected, "Missing citation")


def private_lines(folder, edition):
    raw = (folder / edition["receipt"]["file"]).read_bytes()
    require(digest(raw) == edition["receipt"]["sha256"], "Wrong private HTML")
    data, lines = screen.projection(raw)
    require(data == {k:v for k,v in edition.items() if k != "receipt"}, "Changed word search")
    return lines


def attach(originals=None):
    validate_inputs()
    grouped = bylines.sources(read(COURT / "readings.json")["pages"])
    markers = json.loads(lzma.decompress((HERE.parent / "headings/markers.json.xz").read_bytes()))
    if originals:
        require(extract(grouped, originals) == markers, "Changed heading projection")
    register, locations = bylines.rebuild(grouped, markers)
    require(register == read(HERE.parent / "headings/register.json"), "Different heading map")
    decisions = orders(register, [read(HERE.parent / name) for name in ("blue.json", "green.json")])
    html = read(COURT / "chronology/html.json")
    if originals:
        require(html_check.project(originals) == html, "Changed citation register")
    html_check.canonical(html)
    pairs = defaultdict(list)
    for pair in read(COURT / "chronology/results.json")["pairs"]:
        pairs[pair["source"]].append(pair)
    cases = read(COURT / "results.json")["records"]
    require([r["citation"] for r in cases] == list(register), "Different case order")
    check_earlier_pins(cases)
    require(set(pairs) <= {r["key"] for r in cases}, "Unassigned citing judgment")
    records = {r["key"]:r for r in cases}
    notes = destinations.evidence(HERE / "readings.tsv")
    counters = Counter()
    rows = []
    for case in cases:
        key, citation = case["key"], case["citation"]
        item = register[citation]
        require(case["html"] == item["editions"], "Edition order")
        recommendations = [decisions.get((citation,n), (None,None))[0]
                           for n in range(1, len(item["bylines"])+1)]
        roles = classify(item, recommendations)
        counters.update({"cases":1, **{"opinions_"+role:n for role,n in Counter(roles).items()}})
        for url in item["editions"]:
            primary = url == item["url"]
            edition = grouped[citation][url]
            positions = locations[url]
            bounds = item["variants"].get(url, item)["bylines"]
            lines = private_lines(originals, edition) if originals else None
            words = list(word_hits(case, edition, bounds, positions, lines))
            cites = list(cited_hits(case, html[edition["sha256"]], bounds, positions, pairs.get(key, []), primary))
            counters.update(dict(editions=1, word_copies=len(words), citation_copies=len(cites)))
            assigned = []
            for hit in words + cites:
                number = hit["opinion"]
                by = bounds[number-1]
                assigned.append(dict(source=key, **hit, support=roles[number-1],
                                     label=label(by), byline=by["heading"],
                                     authors=" | ".join(by["authors"]), url=item["url"]))
            if originals:
                destinations.original_sites(assigned[len(words):], lines, positions, bounds, notes, records)
            if primary:
                baseline = assigned
                rows.extend(assigned)
            else:
                require(assigned == baseline, "Check attribution across alternative editions")
    destinations.attach(rows, records, register, locations, notes)
    counters["without_word_hits"] = len(cases) - len({r["source"] for r in rows if r["kind"] == "word"})
    counters["without_citing_sites"] = len(cases) - len(pairs)
    counters["without_either"] = len(cases) - len({r["source"] for r in rows})
    return rows, dict(counters)


def word_counts(rows):
    """Retain the original editorial choices. Count hits, selected sites and judgments separately."""
    decisions = [r for r in rows if r["group"] == "decision"]
    chosen = [r for r in decisions if r["selected"]]
    return dict(hits=len(rows), cases=len({r["source"] for r in rows}),
                hits_in_decision=len(decisions), in_decision=len({r["source"] for r in decisions}),
                selected_hits=len(chosen), direct=len({r["source"] for r in chosen}),
                disputed_hits=sum(r["group"] in {"same","agreement"} and r["selected"] for r in rows))


def citation_counts(rows):
    return dict(passages=len(rows), pairs=len({(r["source"], r["item"]) for r in rows}),
                citing=len({r["source"] for r in rows}), cited=len({r["item"] for r in rows}),
                both_proposition=sum(r["first"] == "point" and r["second"] == "rule" for r in rows))


def counts(rows):
    words = [r for r in rows if r["kind"] == "word"]
    cites = [r for r in rows if r["kind"] == "citation"]
    return dict(broad=word_counts(words), narrow=word_counts([r for r in words if r["item"] == "overrule"]),
                citations=citation_counts(cites), after=citation_counts([r for r in cites if r["timing"] == "after"]))


def summary(rows, census):
    policies = {
        "all":lambda r: True,
        "first":lambda r: r["opinion"] == 1,
        "unlabelled":lambda r: not r["label"],
        "heading_majority":lambda r: r["support"] in {"sole","majority"},
        "aligned_outcome":lambda r: r["support"] in {"sole","majority","aligned"},
        "without_dissent_label":lambda r: r["label"] != "dissenting",
    }
    by_role = {role:counts([r for r in rows if r["support"] == role])
               for role in ("sole", "majority", "aligned", "opposed", "split")}
    filters = {name:counts([r for r in rows if keep(r)]) for name, keep in policies.items()}
    annual = {year:counts([r for r in rows if r["source"][:4] == year])
              for year in ("2024","2025","2026")}
    groups = defaultdict(set)
    for r in rows:
        if r["kind"] == "citation":
            groups[(r["source"],r["item"])].add(r["opinion"])
    multiple = sorted([a, b] for (a,b), roles in groups.items() if len(roles)>1)
    return dict(census=census, by_role=by_role, filters=filters, annual=annual,
                citing_pairs_in_several_opinions=multiple, destination=destinations.summary(rows))


def products(rows, census):
    output = io.StringIO()
    fields = [k for k in rows[0] if k != "url"] + ["url"]
    table = csv.DictWriter(output, fieldnames=fields, delimiter="\t", lineterminator="\n")
    table.writeheader()
    table.writerows(rows)
    stats = summary(rows, census)
    return {"passages.tsv":output.getvalue(), "results.json":json.dumps(stats, indent=2)+"\n"}


def verify(contents, write=False):
    for name, value in contents.items():
        if write:
            (HERE / name).write_bytes(value.encode())
        else:
            require((HERE / name).read_bytes() == value.encode(), f"Different {name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--originals", type=Path, help="Private snapshot of the 161 HTML files")
    parser.add_argument("--write", action="store_true", help="Rebuild the two products")
    args = parser.parse_args()
    rows, census = attach(args.originals)
    verify(products(rows, census), args.write)
    print("Checked original editions." if args.originals else "Checked text-free registers.")
    print(f"{census['cases']} cases, {census['editions']} editions, {len(rows)} sites. "
          f"Across editions: {census['word_copies']} word hits, {census['citation_copies']} citations.")
