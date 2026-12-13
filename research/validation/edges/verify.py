"""Independent offline audit of literal, numeric and European citation destinations."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[2] / "data"
L = "{http://www.legislation.gov.uk/namespaces/legislation}"
X = "{http://www.w3.org/1999/xhtml}"
SKIP = {L + n for n in ("Versions", "Commentaries", "Metadata", "ExplanatoryNotes", "Footnotes",
                        "BlockAmendment", "BlockExtract")}
INLINE = {L + "InlineAmendment", L + "InlineExtract"}
LINKS = {L + "Citation", L + "CitationSubRef", L + "InternalLink"}
CELLS = {X + "td", X + "th"}
EU = {"directive": "eudr", "decision": "eudn", "regulation": "eur"}
SITE = "https://www.legislation.gov.uk/"


def require(test, message):
    if not test:
        raise ValueError(message)


def destination(url):
    """Return path family, literal instrument key and proposed number key for this edition."""
    if re.fullmatch(r"p[0-9]+", url):
        return "bare", None, None
    uri = urlsplit(url)
    require(uri.scheme in ("http", "https") and uri.netloc == "www.legislation.gov.uk"
            and not uri.query and not uri.fragment, "Review URL " + url)
    parts = uri.path.strip("/").split("/")
    if len(parts) == 4 and parts[0] == "european" and parts[1] in EU:
        kind, year, number = parts[1:]
        require(re.fullmatch(r"[0-9]{4}", year) and re.fullmatch(r"[0-9]+", number), url)
        return kind, None, f"{EU[kind]}/{year}/{int(number)}"
    require(parts[0] == "id" and len(parts) >= 4, "Unreviewed path " + url)
    series, year, number = parts[1:4]
    if not (re.fullmatch("[a-z]+", series) and re.fullmatch("[0-9]{4}", year)
            and re.fullmatch("[0-9]+", number)):
        return "irregular", None, None
    literal = "/".join(parts[1:4])
    key = f"{series}/{year}/{int(number)}" if series in EU.values() else literal
    return "numbered", literal, key


def plain(node, omit):
    return (node.text or "") + "".join(
        ("" if c.tag in omit else plain(c, omit)) + (c.tail or "") for c in node)


def address(node):
    return node.get("IdURI", "").partition("/id/")[2]


def corpus():
    data = json.loads(gzip.decompress((DATA / "corpus.json.gz").read_bytes()))
    require(not data["missing"] and data["cutoff"] == "2025-01-01", "Wrong baseline")
    catalog = data["records"]
    lookup = {r["title"].removeprefix("The ").lower(): r["id"] for r in catalog}
    require(len(lookup) == len(set(lookup.values())) == len(catalog) == 61, "Incomplete title frame")
    rx = re.compile(r"(?<!\w)(?:" + "|".join(map(re.escape, sorted(lookup, key=len, reverse=True)))
                    + r")(?!\w)", re.I)
    return catalog, rx, lookup


def scan(record, rx, lookup):
    source = record["id"]
    path = DATA / "raw" / (source.replace("/", "-") + ".xml.gz")
    raw = gzip.decompress(path.read_bytes())
    root = ET.fromstring(raw)
    require(sha256(raw).hexdigest() == record["sha256"] and
            root.get("DocumentURI", "").replace("http:", "https:") == SITE + source + "/2025-01-01",
            "Wrong dated source " + source)
    ids = Counter(n.get("id") for n in root.iter() if n.get("id"))
    index = {child: p for p in root.iter() for child in p}
    rows, cells = [], []
    edges = Counter()
    for node in root.iter():
        if node.tag not in LINKS and node.tag != L + "Text" and node.tag not in CELLS:
            continue
        path = [node]
        while path[-1] in index:
            path.append(index[path[-1]])
        if any(n.tag in SKIP for n in path):
            continue
        pin = next((address(n) for n in path if n.tag == L + "P1"), "")
        if node.tag in CELLS:
            if any(n.tag in (L + "Body", L + "Schedules") for n in path):
                origin = pin or next((address(n) for n in path if n.get("IdURI")), source)
                for hit in rx.finditer(" ".join(plain(node, SKIP | CELLS).split())):
                    target = lookup[hit[0].lower()]
                    if target != source:
                        cells.append((source, target, origin, bool(pin), node.tag[len(X):], hit[0]))
            continue
        if not pin or any(not n.tag.startswith(L) for n in path):
            continue
        if node.tag == L + "Text":
            mixed = any(n.tag in INLINE for n in node.iter())
            for mode in ("baseline", "trimmed") if mixed else ("baseline",):
                omit = SKIP | {L + "Text"} | (INLINE if mode == "trimmed" else set())
                text = " ".join(plain(node, omit).split())
                for match in rx.finditer(text):
                    target = lookup[match[0].lower()]
                    if target == source:
                        continue
                    if mode == "baseline":
                        edges[pin, "SampleTitle", SITE + "id/" + target] += 1
                    rows.append(dict(source=source, pin=pin, method="SampleTitle", mode=mode,
                                     mixed=mixed, literal=target))
            continue
        method = node.tag[len(L):]
        url = node.get("URI") or node.get("IdURI") or node.attrib["Ref"]
        edges[pin, method, url] += 1
        kind, literal, key = destination(url)
        row = dict(source=source, pin=pin, method=method, url=url, kind=kind, literal=literal,
                   key=key, label=" ".join("".join(node.itertext()).split()))
        if method == "InternalLink":
            ref = node.attrib["Ref"]
            row.update(ref=ref, matches=ids[ref])
            require(kind in ("numbered", "bare") and (literal is None or literal == source),
                    "New internal destination " + url)
            if pin == "ukpga/2002/40/section/126" and ref == "section-332-7":
                candidate = "section-126-7"
                require(any(a.get("id") == "section-126-6-b" for a in path) and
                        row["label"] == "subsection (7)" and ids[candidate] == 1,
                        "Review the address provision")
                row["proposed_local_id"] = candidate
        else:
            require(len(urlsplit(url).path.split("/")) == 5, "Review citation path " + url)
            row.update(metadata={k: node.get(k) for k in ("Class", "Year", "Number")})
            if key:
                series, year, number = key.split("/")
                require(node.get("Year") == year and int(node.attrib["Number"]) == int(number), url)
                if series in EU.values():
                    family = next(n for n, code in EU.items() if code == series)
                    require(node.attrib["Class"].lower().endswith(family), url)
            else:
                surrounding = next(n for n in path if n.tag == L + "Text")
                row["context"] = " ".join("".join(surrounding.itertext()).split())
        rows.append(row)
    require(edges == Counter(map(tuple, record["edges"])), "Baseline occurrences differ " + source)
    return rows, cells


def group(rows, field="literal"):
    return {(r["source"], r[field]) for r in rows if r[field] and r[field] != r["source"]}


def graph(rows, frame):
    observed = defaultdict(set)
    for r in rows:
        if r["literal"] and r["literal"] != r["source"]:
            observed[r["source"], r["literal"], r["method"]].add(r["pin"])
    book = json.loads((DATA / "analysis.json").read_text())["graph"]
    require(len(book) == len(group(rows)) and all(r["inSample"] == (r["target"] in frame) for r in book),
            "Published graph or membership changed")
    expected = {(r["source"], r["target"], m): set(pins) for r in book for m, pins in r["methods"].items()}
    require(expected == observed, "Different labelled graph")


def tables(cells, baseline):
    released = json.loads((DATA / "sensitivity.json").read_text())["cell_hits"]
    expected = Counter((s["source"], s["target"], s["origin"], s["inAddressableP1"],
                        s["cell"], s["matched"]) for s in released)
    require(Counter(cells) == expected, "Check table scope")
    more = {(s, d) for s, d, *_ in cells}
    inside = {(s, d) for s, d, _, p, *_ in cells if p}
    return dict(occurrences=len(cells), pairs=len(more), new=sorted(more - baseline),
                within_p1=sum(c[3] for c in cells), new_within_p1=sorted(inside - baseline))


def recommendation(citation):
    require(citation["pin"] == "ukpga/2009/4/section/1119" and
            citation["label"] == "(EC) No 2003/361" and "Commission Recommendation" in citation["context"]
            and citation["metadata"] == {"Class": "EuropeanUnionRegulation", "Year": "19361", "Number": "2003"}
            and citation["url"] == "http://www.legislation.gov.uk/id/eur/19361/2003",
            "The exceptional record needs re-reading")
    return dict(observed=citation, proposed="CELEX:32003H0361",
                authority="https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32003H0361")


def results():
    records, rx, lookup = corpus()
    rows, cells = [], []
    for record in records:
        here, tables_here = scan(record, rx, lookup)
        rows.extend(here)
        cells.extend(tables_here)
    frame = set(lookup.values())
    original = [r for r in rows if r.get("mode") != "trimmed"]
    graph(original, frame)
    tags = [r for r in original if r["method"] != "SampleTitle"]
    names = [r for r in original if r["method"] == "SampleTitle"]
    trimmed = [r for r in rows if r["method"] == "SampleTitle" and
               (not r["mixed"] or r["mode"] == "trimmed")]
    links = [r for r in tags if r["method"] == "InternalLink"]
    citations = [r for r in tags if r["method"] == "Citation"]
    require(len(links) + len(citations) == len(tags), "Review citation sub-references")
    numbered = [r for r in citations if r["literal"]]
    alternative = [r for r in citations if r["kind"] in EU]
    irregular, = [r for r in citations if not r["key"]]
    named = group(names)
    tagged = group(numbered)
    matched = {(s, t) for s, t in tagged if t in frame}
    numbered_keys, alternate_keys = group(numbered, "key"), group(alternative, "key")
    identifiers = {k for _, k in numbered_keys}
    european = {k for _, k in alternate_keys}
    no_label = tagged - group([r for r in numbered if r["label"]])
    base = named | tagged
    numeric = named | numbered_keys
    expanded = numeric | alternate_keys
    reading = recommendation(irregular)
    proposal = expanded | {(irregular["source"], reading["proposed"])}
    tab = tables(cells, named)
    joined = defaultdict(list)
    for row in numbered + alternative:
        joined[row["source"], row["key"]].append(row)
    collisions = [dict(source=s, key=k,
                       reason="two_families" if any(r["kind"] in EU for r in items) else "padding",
                       mentions=[dict(url=r["url"], pin=r["pin"], label=r["label"]) for r in items])
                  for (s, k), items in sorted(joined.items()) if len({r["url"] for r in items}) > 1]
    local = {}
    for family in ("bare", "numbered"):
        rr = [r for r in links if r["kind"] == family]
        local[family] = dict(occurrences=len(rr), local_keys=len({(r["source"], r["ref"]) for r in rr}),
                             id_matches=Counter(str(r["matches"]) for r in rr))
    url_pins = defaultdict(Counter)
    for row in citations:
        url_pins[row["url"]][row["pin"]] += 1
    return dict(instruments=len(frame), tags=len(tags), channels=Counter(r["method"] for r in tags),
                internal=local, addressed_without_id=[r for r in links if r["literal"] and not r["matches"]],
                citation_url_pins=url_pins,
                citations=dict(occurrences=len(citations), urls=len({r["url"] for r in citations}),
                               families=Counter(r["kind"] for r in citations),
                               empty_labels=Counter(r["kind"] for r in citations if not r["label"]),
                               numbered_unlabelled_pairs=sorted(no_label),
                               numbered_targets=len({r["literal"] for r in numbered}),
                               numeric_targets=len(identifiers),
                               numbered_pairs=len(tagged), in_sample_occurrences=sum(r["literal"] in frame for r in numbered),
                               in_sample_pairs=len(matched), only_tagged=sorted(matched - named),
                               european_urls=len({r["url"] for r in alternative}),
                               european_targets=len(european), common_targets=sorted(identifiers & european),
                               raw_european_pairs=len(group(alternative, "url")),
                               european_pairs=len(alternate_keys), overlaps=sorted(numbered_keys & alternate_keys),
                               new_european=sorted(alternate_keys - numbered_keys)),
                titles=dict(occurrences=len(names), pairs=len(named), only_named=len(named - matched),
                            trimmed_occurrences=len(trimmed), trimmed_pairs=len(group(trimmed)),
                            lost_by_trimming=sorted(named - group(trimmed)),
                            mixed=sum(r["mixed"] for r in names),
                            lost_by_dropping=sorted(named - group([r for r in names if not r["mixed"]]))),
                pair_totals=dict(original=len(base), numeric=len(numeric), expanded=len(expanded),
                                 with_proposed_reading=len(proposal),
                                 original_with_cells=len(base | set(tab["new"])),
                                 proposed_with_cells=len(proposal | set(tab["new"]))),
                tables=tab, combined_paths=collisions, reading=reading)


def check(save=False):
    report = results()
    path = HERE / "results.json"
    text = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if save:
        path.write_text(text, encoding="utf-8")
    require(path.read_text(encoding="utf-8") == text, "Destination audit changed")
    return report


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--save", action="store_true", help="Replace derived evidence after review")
    print(check(cli.parse_args().save)["pair_totals"])
