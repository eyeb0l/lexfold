"""Read selected CLML provisions. This is a closed set of structures, not a general renderer."""
from __future__ import annotations

from datetime import date, datetime
from functools import lru_cache
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
RESEARCH = HERE.parents[1]
HOST = "https://www.legislation.gov.uk/"
L = "{http://www.legislation.gov.uk/namespaces/legislation}"
H = "{http://www.w3.org/1999/xhtml}"
D = "{http://purl.org/dc/elements/1.1/}"
BASE = "2025-01-01"
LATER = "2026-12-01"
# The receipts include the capture times and the digests of the decompressed bytes.
MANIFESTS = {
    "changes/evidence": "798fecd93db821a4ab21b283514591a5c5e2967a6500adfb6c5ba5b7f9695639",
    "changes/controls": "7341cfe351f6166d0a753128377af297d4bc115b90b15437802038363d49d4e5",
    "formal/evidence": "a50f733d3c71bb72d8d6e7e96222498061babd39349354f6c798d2dc897c37d0",
    "models/clocks/evidence": "33545babf5485b59b328611317708f60d99e0bb4e5efedb25e21feaa165cd5eb",
    "models/place/evidence": "125bd895b477a28e92e15878a2a24eb927c7113be543aeea0089086ed12b8e4f",
    "models/convictions/evidence": "c22e2a5f64c1419ba084d34be8bcbf98a241a24b52af737400a15defa5ccddf3",
    "draft_review/evidence": "60ccd2790b395839468c1e60970dddc95cdadb182617c2718c4713a42a8f9747",
    "draft_review/baselines/evidence": "d72b9dd8d7965bbcdd4c060ef866407d541dd9eb811471703134a9f83a6337d3",
    "housing/evidence": "38afbbb8ff1a1e3e3f6f4eaa28d886d8bebaecafac9450a27c412e10cc7734a5",
    "annual/evidence": "7ef6dfcc0d19727e6b8590c769b278efcd9b557dc0edeb223cf0b0c57faafbc6",
}
TAX = {"uksi/1996/1654/made": "original", "uksi/1997/2491/made": "fraction_change",
       "uksi/2008/838/made": "money_change"}
TERMS = {
    "section-28-1": ("tenancy agreement",),
    "section-91-1": ("the Commission",),
    "regulation-2-1": ("the Act", "working day"),
    "section-10-6": ("working day",),
}
OPENINGS = {"article-4": ("article-4-p",), "rule-6.2": ("rule-6.2-a", "rule-6.2-b")}
INLINE = {L+t for t in ("Text", "Title", "Pnumber", "Term", "Substitution", "Addition", "Superior",
                        "Abbreviation", "Acronym", "FootnoteRef", "CommentaryRef")} | {H+"td", H+"th"}
NUMBERED = {L+"P"+str(n) for n in range(1, 5)}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def one(things, which):
    items = list(things)
    require(len(items) == 1, f"Expected one {which}, got {len(items)}")
    return items[0]


def digest(raw):
    return sha256(raw).hexdigest()


def fingerprint(rows):
    return digest(json.dumps(rows, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode())


@lru_cache(maxsize=None)
def manifest(folder):
    data = (RESEARCH / folder / "manifest.json").read_bytes()
    require(digest(data) == MANIFESTS[folder], "Check receipts for " + folder)
    return json.loads(data)


def receipt(key):
    if key == "uksi/2001/24/made":
        folder = "housing/evidence"
        data = manifest(folder)
        r = one((r for r in data["sources"] if r["url"] == HOST + key), key)
        return folder, dict(url=r["url"] + "/data.xml", observed=data["retrieved_utc"],
                            file=r["snapshot"], sha256=r["sha256_xml"])
    # Prefer the paired study where several studies kept the same edition.
    for folder in MANIFESTS:
        entry = TAX.get(key, key) if folder == "formal/evidence" else key
        if entry in manifest(folder):
            return folder, manifest(folder)[entry]
    raise ValueError("No receipt for " + key)


def checked_body(key, record, raw):
    url = HOST + key
    observed = record["observed"]
    # The three as-made tax receipts record a day only. Never manufacture a time.
    valid_time = (date.fromisoformat(observed).isoformat() == observed if key in TAX
                  else datetime.fromisoformat(observed).utcoffset() is not None)
    require(record["url"] == url + "/data.xml" and record.get("http", 200) == 200
            and not record.get("failure") and valid_time,
            "Wrong receipt for " + key)
    require(digest(raw) == record["sha256"], "XML changed for " + key)
    root = ET.fromstring(raw)
    identity = one(root.iter(D+"identifier"), "edition identifier").text
    bits = key.split("/")
    whole = "/".join(bits[:3] + [bits[-1]])
    require(root.tag == L+"Legislation" and identity == url.replace("https:", "http:")
            and root.get("DocumentURI") == "http://www.legislation.gov.uk/" + whole, "Wrong edition " + key)
    if bits[-1] not in {"made", "enacted"}:
        check_date(root, bits[-1])
    return root


@lru_cache(maxsize=None)
def source(key):
    folder, record = receipt(key)
    require("failure" not in record and "file" in record, "Unavailable source " + key)
    filename = record["file"]
    require(filename == Path(filename).name and filename.endswith(".xml.gz"), "Unexpected capture " + key)
    raw = gzip.decompress((RESEARCH / folder / filename).read_bytes())
    return checked_body(key, record, raw)


def check_date(node, day):
    when = date.fromisoformat(day)
    start, end = node.get("RestrictStartDate"), node.get("RestrictEndDate")
    require((not start or date.fromisoformat(start) <= when) and (not end or when < date.fromisoformat(end))
            and node.get("Status") not in {"Prospective", "Repealed"} and node.get("Match") != "false",
            f"Check applicability at {day}")


def locate(root, anchor):
    return one((e for e in root.iter() if e.get("id") == anchor), anchor)


def fold(value):
    return " ".join(value.split())


def words(node):
    # Inline markup may split a word or separate punctuation from the preceding word.
    require(all(e.tag in INLINE for e in node.iter()), "Unexpected inline markup")
    value = fold("".join(node.itertext()))
    require(value, "Empty reading")
    return value


def row(number, text, depth=0, kind="paragraph", **extra):
    return dict(kind=kind, number=number, text=text, depth=depth, **extra)


def table(tabular):
    table = one(tabular.findall(H+"table"), "table")
    head = one(table.findall(H+"thead/"+H+"tr"), "table header")
    require([c.tag for c in head] == [H+"th"]*2, "Wrong header cells")
    labels = [words(c) for c in head]
    require(labels == ["Method of service", "Deemed date of service"], "Different rule 6.26 columns")
    yield row("", labels[1], kind="table-head", label=labels[0])
    entries = table.findall(H+"tbody/"+H+"tr")
    require(len(entries) == 6, "Expected all six methods")
    for index, tr in enumerate(entries, 1):
        require([c.tag for c in tr] == [H+"td"]*2, "Wrong service cells")
        number, method = words(tr[0]).split(" ", 1)
        require(number == f"{index}." and method, "Misnumbered service row")
        paragraphs = tr[1].findall(L+"Para/"+L+"Text")
        require(len(paragraphs) == len(tr[1]) == 2, "Missing branch of service row")
        cell = "\n".join(words(p) for p in paragraphs)
        require(fold(cell) == fold(" ".join("".join(el.itertext()) for el in tr[1])), "Changed service text")
        yield row(number, cell, kind="table-row", label=method)


def definitions(items, selected):
    require(items.get("Class") == "Definition", "Wrong list")
    candidates = items.findall(L+"ListItem")
    if selected:
        chosen = []
        for term in selected:
            matches = (i for i in candidates if fold("".join(i.itertext())).startswith("“" + term + "”"))
            chosen.append(one(matches, term))
        require(chosen == [i for i in candidates if i in chosen], "Definition order")
    else:
        chosen = candidates
    for item in chosen:
        require(len(item) == 1 and item[0].tag == L+"Para" and len(item[0]) == 1
                and item[0][0].tag == L+"Text", "Definition has further limbs")
        yield words(item[0][0])


def paragraphs(node, depth=0, prefix="", *, title=None, opening=False, terms=()):
    """Emit each level in order. A hanging conclusion belongs to its parent."""
    anchor = node.get("id")
    external_list = anchor == "section-213-10"
    require(node.tag in NUMBERED and len(node) == (3 if external_list else 2) and node[0].tag == L+"Pnumber"
            and node[1].tag == node.tag + "para" and len(node[1]), f"Unexpected provision {anchor}")
    if external_list:
        require(node[2].tag == L+"UnorderedList", "Check the definitions in section 213(10)")
    is_main = node.tag == L+"P1"
    marker = words(node[0])
    require(bool(re.fullmatch(r"[A-Za-z0-9.]+", marker)), "Unexpected number")
    number = marker if is_main else prefix + "(" + marker + ")"
    body = list(node[1]) + list(node[2:])
    starts_nested = body[0].tag in NUMBERED
    if title:
        yield row(number if starts_nested else "", title, kind="heading")
        if starts_nested:
            number = ""
    if opening:
        require(body[0].tag == L+"Text" and all(n.tag in NUMBERED for n in body[1:]), "Wrong opening")
    if terms:
        require([n.tag for n in body] == [L+"Text", L+"UnorderedList"], "Definition preamble")
    for part in body[:1] if opening else body:
        if part.tag == L+"Text":
            value = words(part)
            if re.fullmatch(r"[. ]+", value):
                require(anchor in {"section-8-4-b", "section-8-6-b"}, "Unknown omission")
                value = "…"
            yield row(number, value, depth)
        elif part.tag in NUMBERED:
            extra = 0 if starts_nested and is_main else 1
            yield from paragraphs(part, depth + extra, prefix=number)
        elif part.tag == L+"UnorderedList":
            for definition in definitions(part, terms):
                yield row("", definition, depth+1)
        elif part.tag == L+"Tabular" and anchor == "rule-6.26":
            yield from table(part)
        else:
            raise ValueError(f"Review {anchor} before rendering {part.tag}")
        number = ""


def rows_for(root, anchors, version=BASE):
    parents = {e: p for p in root.iter() for e in p}
    nodes = [locate(root, a) for a in anchors]
    require(nodes and [e for e in root.iter() if e in nodes] == nodes, "Out of order or repeated anchors")
    result = []
    for node, anchor in zip(nodes, anchors):
        ancestor = parents[node]
        path = []
        while ancestor in parents:
            path.append(ancestor)
            ancestor = parents[ancestor]
        require(any(x.tag in (L+"Body", L+"Schedules") for x in path), "Outside operative structure")
        if version not in ("made", "enacted"):
            for el in [root, *path, *node.iter()]:
                check_date(el, version)
        owner = next((x for x in path if x in nodes), None)
        if owner is not None:
            require(anchor in OPENINGS.get(owner.get("id"), ()), "Overlapping extracts")
        if anchor in OPENINGS:
            require(tuple(x.get("id") for x in nodes if x in node[1]) == OPENINGS[anchor], "Missing limbs")
        title = None
        group = parents[node]
        if group.tag == L+"P1group" and group.find(L+"P1") is node and group.find(L+"Title") is not None:
            title = words(group.find(L+"Title"))
        prefix = ""
        if anchor == "regulation-4-1":
            # The preceding regulation is a separate provision. Show the parent number here.
            parent = one((el for el in path if el.tag == L+"P1"), "regulation 4")
            prefix = words(parent[0])
            require(prefix == "4", "Wrong regulation")
        result.extend(paragraphs(node, int(owner is not None), prefix, title=title,
                                 opening=anchor in OPENINGS, terms=TERMS.get(anchor, ())))
    return result


def extract(entry):
    key, ids = entry["source"], entry["anchors"]
    version = key.split("/")[-1]
    require(version in (BASE, "made"), "Outside baseline")
    root = source(key)
    _, rec = receipt(key)
    rows = rows_for(root, ids, version)
    title = one({fold(t.text) for t in root.iter(D+"title")}, "distinct title").replace(")(", ") (")
    url = HOST + key
    if key == "ukpga/2019/4/" + BASE:
        url = HOST + "ukpga/2019/4/schedule/2/" + BASE + "#" + ids[0]
    return dict(role=entry["role"], title=title, pin=entry["pin"],
                version="As made" if version == "made" else "1 January 2025",
                url=url, xml_url=rec["url"], xml_sha256=rec["sha256"], sha256=fingerprint(rows),
                anchors=ids, note=entry["note"], rows=rows)
