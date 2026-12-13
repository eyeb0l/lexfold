"""One pass per retained 2025 XML file. No annual audit code or outputs are used."""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
import gzip
from hashlib import sha256
import json
from pathlib import Path
from xml.parsers import expat

HERE = Path(__file__).resolve().parent
ANNUAL = HERE.parent
LEG = "http://www.legislation.gov.uk/namespaces/legislation|"
ATOM = "http://www.w3.org/2005/Atom|"
DC = "http://purl.org/dc/elements/1.1/|"
LINK = LEG + "InternalLink"
THIS = tuple("this " + name for name in
             ("section", "subsection", "paragraph", "sub-paragraph", "schedule", "part", "chapter"))
SERIES = {"ukpga": 36, "asp": 15, "nia": 6, "asc": 5}
SITE = "https://www.legislation.gov.uk/"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def serial(x):
    return (json.dumps(x, ensure_ascii=False, indent=2) + "\n").encode()


def load(key, record, folder, ending, suffix):
    name = key.replace("/", "-") + suffix
    require(record["url"] == SITE + key + ending and record["http"] == 200 and
            record["file"] == name, "wrong source " + key)
    data = gzip.decompress((ANNUAL / folder / name).read_bytes())
    require(sha256(data).hexdigest() == record["sha256"], "changed capture " + key)
    return data


def parse(data, start, text, end):
    handler = expat.ParserCreate(namespace_separator="|")
    handler.StartElementHandler = start
    handler.CharacterDataHandler = text
    handler.EndElementHandler = end
    handler.Parse(data, True)


def frame():
    """Independently read the feed entry IDs, checking the expected sequences."""
    sources = json.loads((ANNUAL / "registers/manifest.json").read_bytes())
    keys = []
    for series, count in SERIES.items():
        key = series + "/2025"
        raw = load(key, sources[key], "registers", "/data.feed?results-count=100", ".atom.gz")
        path, fields = [], defaultdict(list)

        def start(name, _):
            path.append(name)
            if name in (ATOM + "id", LEG + "morePages", LEG + "page"):
                fields[tuple(path)].append("")

        def text(content):
            if tuple(path) in fields:
                fields[tuple(path)][-1] += content

        def end(name):
            require(path.pop() == name, "feed nesting")

        parse(raw, start, text, end)
        entries = [f"{key}/{i}" for i in range(1, count + 1)]
        ids = fields[ATOM + "feed", ATOM + "entry", ATOM + "id"]
        require(sorted(ids) == sorted("http://www.legislation.gov.uk/id/" + i for i in entries),
                "unexpected entry IDs " + key)
        for tag in ("page", "morePages"):
            require(fields[ATOM + "feed", LEG + tag] == ["1"], "unexpected pagination " + key)
        for entry in entries:
            keys.append(entry + "/enacted")
            if series == "asc":
                keys.append(entry + "/enacted/welsh")
    return keys


@dataclass(slots=True)
class Element:
    tag: str
    id: str
    opening: int
    closing: int = 0


@dataclass(slots=True)
class Row:
    index: int
    region: str
    quoted: bool
    source: str | None
    link: Element
    label: str
    ref: str
    target: Element | None = None


def project(data, key):
    stack, active, rows = [], [], []
    by_id = defaultdict(list)
    tick = body = all_links = 0
    languages = []

    def start(name, attrs):
        nonlocal tick, body, all_links
        tick += 1
        if not stack:
            require(name == LEG + "Legislation" and
                    attrs.get("DocumentURI") == "http://www.legislation.gov.uk/" + key,
                    "wrong document " + key)
        if name == DC + "language":
            languages.append("")
        if len(stack) == 2 and stack[-1].tag == LEG + "Primary" and name == LEG + "Body":
            body += 1
        element = Element(name, attrs.get("id", ""), tick)
        if element.id:
            by_id[element.id].append(element)
        if name == LINK:
            all_links += 1
            region = next((e.tag[len(LEG):] for parent, e in zip(stack, stack[1:])
                           if parent.tag == LEG + "Primary" and
                           e.tag in (LEG + "Body", LEG + "Schedules")), None)
            if region:
                require(not active, "nested links in " + key)
                quoted = any(e.tag in {LEG + "BlockAmendment", LEG + "BlockExtract"} for e in stack)
                host = next((e.id for e in reversed(stack) if e.id), None)
                row = Row(len(rows) + 1, region, quoted, host, element, "", attrs.get("Ref", ""))
                active.append(row)
                rows.append(row)
        stack.append(element)

    def text(content):
        nonlocal tick
        # Count characters, not the parser's possibly fragmented callbacks.
        tick += sum(not c.isspace() for c in content)
        if stack[-1].tag == DC + "language":
            languages[-1] += content
        if active:
            active[-1].label += content

    def end(name):
        nonlocal tick
        tick += 1
        element = stack.pop()
        element.closing = tick
        if active and element is active[-1].link:
            row = active.pop()
            row.label = " ".join(row.label.split())

    parse(data, start, text, end)
    require(body == 1 and not stack and not active, "missing body or unclosed element " + key)
    if key.startswith("asc/"):
        require(languages == ["cy" if key.endswith("/welsh") else "en"], "wrong language " + key)
    for row in rows:
        matches = by_id[row.ref]
        require(len(matches) == 1, f"{key} link {row.index} has {len(matches)} targets")
        row.target = matches[0]
    return rows, {"ticks": tick, "outside_scope": all_links - len(rows)}


def inside(outer, inner):
    return outer.opening < inner.opening and inner.closing < outer.closing


def readings(rows):
    previous = None
    for row in rows:
        adjacent = previous is not None and row.link.opening == previous.link.closing + 1
        self_label = row.label.lower() in THIS
        yield row, (inside(previous.target, row.target) if adjacent else None), (
            inside(row.target, row.link) if self_label else None)
        previous = row


def counts(rows):
    tally = Counter()
    for row, pair, self_link in readings(rows):
        tally["links"] += 1
        tally[row.region.lower()] += 1
        tally["quoted"] += row.quoted
        for name, passes in (("pair", pair), ("self", self_link)):
            if passes is not None:
                tally[name] += 1
                tally["flag_" + name] += not passes
                if row.quoted:
                    tally["quoted_" + name] += 1
                    tally["quoted_flag_" + name] += not passes
    return dict(sorted(tally.items()))


def collect():
    keys = frame()
    sources = json.loads((ANNUAL / "evidence/manifest.json").read_bytes())
    require({key for key in sources if "/2025/" in key} == set(keys), "annual scope")
    documents = {}
    for key in keys:
        record = sources[key]
        data = load(key, record, "evidence", "/data.xml", ".xml.gz")
        rows, details = project(data, key)
        documents[key] = (rows, {**details, "sha256": record["sha256"],
                                   "url": record["url"], "observed": record["observed"]})
    return documents


if __name__ == "__main__":
    documents = collect()
    totals = Counter()
    for key, (rows, _) in documents.items():
        totals.update(counts(rows))
    print(len(documents), dict(totals))
    print("Other links", sum(d["outside_scope"] for _, d in documents.values()))
