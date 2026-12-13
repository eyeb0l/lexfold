"""Read dated local captures. No transport, HTML rendering or PDF extraction."""
from collections import Counter
import gzip
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
BASE = "https://www.legislation.gov.uk/"
IDENTITY = BASE.replace("https:", "http:")
ID = IDENTITY + "id/"
LEG = "{http://www.legislation.gov.uk/namespaces/legislation}"
CTA, FA, NEW = "ukpga/2009/4", "ukpga/2024/3", "ukpga/2026/11"
DAY = "2026-12-01"
DATES = {"prior": "2025-03-19", "assent": "2025-03-20", "later": DAY}
# Paths are relative to company/, not to the invoking shell.
XML = {
    **{key: (f"evidence/{key}", f"{CTA}/part/14A/{day}") for key, day in DATES.items()},
    "insert": ("evidence/insert", FA + "/schedule/2/paragraph/1/enacted"),
    "ca": ("index/comment/2", f"{CTA}/section/1179CA/{DAY}"),
    "march": ("index/comment/6", f"{CTA}/section/1179CA/2026-03-18"),
    "s32": ("index/comment/3", NEW + "/section/32/enacted"),
    "para": ("index/comment/4", f"{FA}/schedule/2/paragraph/24A/{DAY}"),
    "other": ("index/comment/5", f"{CTA}/schedule/2/{DAY}"),
    **{key: ("procedure/transitions/" + key, f"{FA}/schedule/2/part/5/{day}")
       for key, day in (("switch", "enacted"), ("applicable", DATES["assent"]), ("current", DAY))},
    "lowfilm": ("index/support/lowfilm", "uksi/2024/1009/made"),
    "omission": ("index/support/omission", "uksi/2024/286/made"),
    "sch1": ("index/support/sch1", FA + "/schedule/1/enacted"),
    **{f"s{n}": (f"index/support/s{n}", f"{act}/section/{n}/enacted")
       for n, act in ((14, "ukpga/2024/12"), (15, "ukpga/2024/12"), (31, NEW), (33, NEW))},
    **{part: (f"index/{folder}/P{part}", f"{CTA}/part/{part}/{DAY}")
       for part, folder in (("15", "support"), ("15A", "correction"), ("15B", "support"))},
    "tabled": ("procedure/transitions/tabled", FA + "/schedule/2/enacted"),
    "act": ("../evidence/ukpga-2025-8-enacted", "ukpga/2025/8/enacted"),
}


def require(test, message):
    if not test:
        raise ValueError(message)


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "Repeated manifest key")
    return result


def one(items, what):
    items = list(items)
    require(len(items) == 1, f"{what}: expected one, found {len(items)}")
    return items[0]


def node(root, key):
    return one(root.iterfind(f".//*[@id='{key}']"), key)


def words(element):
    return " ".join("".join(element.itertext()).split())


def lines(element):
    """Numbered and text units, preserving order and punctuation across inline tags."""
    tags = {"Title", "Pnumber", "Text", "{http://www.w3.org/1999/xhtml}th",
            "{http://www.w3.org/1999/xhtml}td"}
    return [(n.tag, words(n)) for n in element.iter() if n.tag in tags]


def manifest_record(name, url):
    path = HERE.parent / name
    manifest = json.loads((path.parent / "manifest.json").read_bytes(), object_pairs_hook=unique)
    key = "ukpga/2025/8/enacted" if path.name == "ukpga-2025-8-enacted.xml" else path.name
    record = manifest[key]
    require(record["url"] == BASE + url, "Wrong request for " + name)
    return record


def body(name, record):
    require(record["http"] == 200 and record["file"] == Path(name).name + ".gz",
            "Wrong response for " + name)
    data = gzip.decompress((HERE.parent / (name + ".gz")).read_bytes())
    require(sha256(data).hexdigest() == record["sha256"], "Changed response for " + name)
    return data


def xml(name, url):
    name += ".xml"
    record = manifest_record(name, url + "/data.xml")
    root = ET.fromstring(body(name, record))
    act, version = "/".join(url.split("/")[:3]), url.split("/")[-1]
    require(root.tag == LEG + "Legislation" and root.get("IdURI") == ID + act
            and root.get("DocumentURI") == IDENTITY + act + "/" + version
            and root.findtext(".//{http://purl.org/dc/elements/1.1/}identifier") == IDENTITY + url,
            "Wrong instrument, version or fragment for " + name)
    # Strip only the legislation namespace. Do not mistake metadata for provisions.
    for n in root.iter():
        n.tag = n.tag.removeprefix(LEG)
    return root


def documents():
    result = {key: xml(*item) for key, item in XML.items()}
    name = "index/correction/slip.pdf"
    url = "uksi/2024/1009/pdfs/uksics_20241009_en_001.pdf"
    require(body(name, manifest_record(name, url)).startswith(b"%PDF-"), "Correction slip")
    return result


class Page(HTMLParser):
    """Preserve all ids, but take words and citations only from the named commentary."""
    def __init__(self, data, key):
        super().__init__()
        self.ids = Counter()
        self.key = "commentary-" + key
        self.inside = self.in_text = False
        self.parts, self.links = [], []
        self.feed(data.decode("utf-8"))
        self.close()
        require(self.ids[self.key] == 1 and self.parts, "Missing or repeated HTML note")
        self.text = " ".join("".join(self.parts).split())

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids[attrs["id"]] += 1
        if tag == "div" and attrs.get("id") == self.key:
            self.inside = True
        if self.inside and tag == "span" and "LegCommentaryText" in attrs.get("class", "").split():
            self.in_text = True
        if self.in_text and tag == "a":
            self.links.append(attrs["href"])

    def handle_endtag(self, tag):
        if tag == "span":
            self.in_text = False
        if tag == "div":
            self.inside = False

    def handle_data(self, data):
        if self.in_text:
            self.parts.append(data)


def delivery(name, start, finish, note, *, missing=False):
    """Check every saved hop. A fragment in a URL is not evidence of an HTML target."""
    record = manifest_record(name, start)
    chain = [(r["http"], r["url"]) for r in record["chain"]]
    route = [(303, BASE + start)] if start.startswith("id/") else []
    if "#" in finish:
        route.append((303, BASE + start.removeprefix("id/")))
    route.append((404 if missing else 200, BASE + finish))
    require(chain == route and (record["http"], record["effective"]) == route[-1],
            "Unexpected route for " + name)
    if missing:
        require("file" not in record and record.get("failure") == "HTTP 404", "Expected recorded 404")
        return
    page = Page(body(name, record), note.get("id"))
    require(page.text == words(note), "HTML and XML note differ for " + name)
    expected = [n.get("URI").removeprefix(IDENTITY[:-1]) for n in note.iter()
                if n.tag in ("Citation", "CitationSubRef")]
    require(page.links == expected, "HTML citation list differs for " + name)
    if "#" in finish:
        require(page.ids[finish.split("#", 1)[1]] == 1, "HTML fragment missing or repeated")
    return page
