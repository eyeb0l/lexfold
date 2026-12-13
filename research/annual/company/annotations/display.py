"""Step 1 and Step 4 references in Part 5. Compare like versions at two document sizes."""
from collections import Counter
from html.parser import HTMLParser

from documents import BASE, DAY, FA, body, lines, manifest_record, node, one, require, words, xml

SCHEDULE = FA + "/schedule/2/"
PART = SCHEDULE + "part/5/"
PART_ID = "schedule-2-part-5"
# The numbers name local captures in index/display. A dash in the results means no HTML tested.
VERSIONS = (
    ("enacted", "switch", 3),
    ("2025-03-20", "applicable", 1),
    ("2025-11-25", "switch/evidence/before-switch", None),
    ("2025-11-26", "switch/evidence/date-switch", 6),
    ("2026-03-17", "index/display/7", 4),
    ("2026-03-18", "switch/evidence/assent-switch", 5),
    (DAY, "current", 2),
)


class PartPage(HTMLParser):
    """All target ids are counted across the page. Source anchors are limited to Part 5."""
    def __init__(self, data):
        super().__init__()
        self.ids, self.names = Counter(), Counter()
        self.inside = False
        self.links, self.notes, self.content = [], [], []
        self.anchor = None
        self.feed(data.decode("utf-8"))
        self.close()
        require(self.ids[PART_ID] == 1 and not self.inside and self.anchor is None, "Part 5 boundaries")
        self.text = " ".join("".join(self.content).split())

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids[attrs["id"]] += 1
        if tag == "a" and "name" in attrs:
            self.names[attrs["name"]] += 1
        if attrs.get("id") == PART_ID:
            self.inside = True
        if attrs.get("id") == "schedule-2-part-6" or "contentFooter" in attrs.get("class", "").split():
            self.inside = False
        if self.inside and tag == "a" and "href" in attrs:
            require(self.anchor is None, "Nested link")
            self.anchor = (attrs["href"], attrs.get("class"), [])

    def handle_data(self, data):
        if self.inside:
            self.content.append(data)
        if self.anchor is not None:
            self.anchor[2].append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self.anchor is not None:
            href, css, label = self.anchor
            bucket = self.notes if css in ("LegCitation", "LegCommentaryLink") or href.startswith(
                "#reference-key-") else self.links
            bucket.append((" ".join("".join(label).split()), href))
            self.anchor = None


def page(number, url):
    name = f"index/display/{number}.html"
    record = manifest_record(name, url)
    require(record["effective"] == BASE + url, "Unexpected HTML destination")
    return PartPage(body(name, record))


def refs(part):
    return [(n.get("Ref"), words(n)) for n in part.iter("InternalLink")]


def original_links(schedule):
    part = node(schedule, PART_ID)
    quoted = set(one(node(schedule, "schedule-2-paragraph-1").findall("./P1para/BlockAmendment"),
                     "Paragraph 1 quotation").iter())
    parents = {c: p for p in part.iter() for c in p}
    rows = []
    for n in part.iter("InternalLink"):
        source = n
        while not source.get("id"):
            source = parents[source]
        ref = n.get("Ref")
        target = node(schedule, ref)
        rows.append(dict(source=source.get("id"), label=words(n), ref=ref, quoted=target in quoted,
                         target_tag=target.tag))
    return rows


def check_page(data, old, rows, version, whole=False):
    for sub in ("3", "4"):
        assertion = words(node(old, "schedule-2-paragraph-21-" + sub).find("P2para/Text"))
        require(assertion in data.text, "Step reference missing from delivery")
    require(not data.names.keys() & {href[1:] for _, href in data.links + data.notes if href.startswith("#")},
            "Recheck named targets")
    if version >= "2026-03-18" and version != "enacted":
        require(not data.links and len(data.notes) == 12, "Later links")
        for mark in old.iter("Commentary"):
            key = mark.get("id")
            forward, back = "commentary-" + key, "reference-" + key
            require(data.ids[forward] == 1 and all(sum(h == "#" + k for _, h in data.notes) == 1
                    for k in (forward, back)), "Missing editorial link")
            require(data.ids[back] == (0 if "para. 24A" in words(mark) else 1), "Return target")
        return {"body_anchors": 0, "editorial_anchors": len(data.notes)}
    require(len(data.links) == len(rows) and not data.notes, "Earlier links")
    counts = Counter()
    for (label, href), row in zip(data.links, rows):
        ref = row["ref"]
        expected = "#" + ref
        if not whole and row["quoted"]:
            expected = ""
        elif not whole and ref.startswith("schedule-2-part-"):
            expected = "/" + SCHEDULE + "part/" + ref.split("-")[-1] + "/" + version
        require((label, href) == (row["label"], expected), "Link or order differs at " + ref)
        category = "empty" if not href else "page" if href.startswith("/") else f"ids_{data.ids[ref]}"
        counts[category] += 1
        if version == "2025-03-20":
            scope = "schedule" if whole else "part"
            row[scope + "_href"] = href
            row[scope + "_target_count"] = data.ids[ref] if href.startswith("#") else None
    return {"body_anchors": len(data.links), **counts}


def compare(d):
    rows = original_links(d["tabled"])
    expected = [(r["ref"], r["label"]) for r in rows]
    require(len(rows) == 81 and sum(r["quoted"] for r in rows) == 61, "Reference universe")
    results = {}
    for version, key, number in VERSIONS:
        root = d[key] if key in d else xml(key, PART + version)
        part = node(root, PART_ID)
        original = version == "enacted" or version < "2026-03-18"
        template = node(d["switch" if original else "current"], PART_ID)
        require(lines(part) == lines(template), "Text differs within version group")
        require(refs(part) == (expected if original else []), "Part link sequence")
        results[version] = {"xml_internal": len(refs(part))}
        if number:
            results[version]["part_html"] = check_page(page(number, PART + version), root, rows, version)

    outside = []
    for i, (version, key) in enumerate((("2025-03-20", "applicable"), (DAY, "current"))):
        schedule = xml(f"index/display/{10 + i}", SCHEDULE + version)
        part = node(schedule, PART_ID)
        single = node(d[key], PART_ID)
        require(refs(part) == refs(single) and lines(part) == lines(single), "Part and Schedule differ")
        if i == 0:
            require(original_links(schedule) == [{k: v for k, v in r.items() if not k.startswith("part_")}
                                                for r in rows], "Quotation targets")
        inside = set(part.iter("InternalLink"))
        outside.append([(n.get("Ref"), words(n)) for n in schedule.iter("InternalLink") if n not in inside])
        results[version]["whole_html"] = check_page(page(8 + i, SCHEDULE + version), schedule, rows,
                                                    version, whole=True)
    require(outside[0] == outside[1] and len(outside[0]) == 368, "Outside-Part control")
    return {"versions": results, "unchanged_other_Ref_label_pairs": len(outside[0]), "links": rows}
