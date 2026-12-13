"""Account for the non-fragment citations in the archived 2025 statutory panels."""
from __future__ import annotations

from collections import Counter
from hashlib import sha256
from pathlib import Path
import re
import sys
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
ANNUAL = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))
from assets import documents, selection
from audit import LEG, SITE, ancestors, identify, load_json, name, number, read_bytes, require, words
from alignment import compact, spans

X = "{http://www.w3.org/1999/xhtml}"
HTTP = SITE.replace("https:", "http:")
KINDS = {LEG + "Citation", LEG + "ExternalLink"}
SEALS = {
    "protocol.md": "0ea301ded588b0b38fd04f8f00b078b3abd1dcce3bbdcddca155baced59b57a4",
    "follow-up.md": "571ec2ee97682b333beac360e49d27cc63ccd3b10fe406122b2ff4156df57475",
    "wording.md": "68ed38a6cd1bae703b1a042105bd27b8df711aecea914be322d5448b5288678d",
    "ranges.md": "edd611ec1d18e99e258c1d07f84998dd0b6a9e124ee7249249419675ae852cdf",
    "endpoints.md": "9f9e220bfb1da1dcc5a72bd09d1928d20b69cc5c1e1cb37cdd6f6e9236f7eeb4",
    "chapters.md": "2e41adef721ad84ebe93de8fbbcbe26b84146a1692d582e28ee06f1375b36cbf",
    "chapters.json": "8b42f0f8e6aa47c1f873a5cc3381fcdc1ba9d1f0bc9a3652100bba27dc1852b1",
    "notes.json": "1f7546acedf093e578e53c9025f197528aa10694a67b1f1b66949c39722192bb",
    "local.json": "5782f8bddc5b9a4a23728ba4eeed30342ddb45eae14b7f5afcda829199e5c07e",
    "film.json": "50e155ecf91b7c9630b7cde23184f5e5bec061ff4d82ebad7e1aa44825d94d12",
    "../evidence/manifest.json": "d1be7222211717f3f212a673cf85ed182b87f1a6b01b7bfb56614b7483cbc81c",
    "../retry/manifest.json": "232bc2286abf2cabf413ab40256d00cb70b52b347ce0bfa4fc2d71a05a24d413",
    "../../blocks/whole/manifest.json": "fd60f4e34a1f0ba7c9c6a9dda2de6e11681a81bea2b7e18dfa99034f6126926e",
    "../../blocks/limits/evidence/manifest.json": "b6dd94124f2e6d802d0576c4202ec0a62958e28f54b611c94acd86d485174062",
    "../../evidence/manifest.json": "7ef6dfcc0d19727e6b8590c769b278efcd9b557dc0edeb223cf0b0c57faafbc6",
    "../../primary/evidence/manifest.json": "83fa58a4ca6a9596d8e6388d00df3256db7d16c082d069cd6c958e95bf1ebd00",
}

# This is a descriptive grammar for this collection, not a validation service.
# Spell out the series. Do not read the year and number off a regnal citation.
SERIES = {
    "UnitedKingdomPublicGeneralAct": "ukpga", "UnitedKingdomLocalAct": "ukla",
    "WelshNationalAssemblyAct": "anaw", "NorthernIrelandOrderInCouncil": "nisi",
    "ScottishAct": "asp", "WelshParliamentAct": "asc", "WelshAssemblyMeasure": "mwa",
    "NorthernIrelandAct": "nia", "NorthernIrelandParliamentAct": "apni",
    "UnitedKingdomChurchMeasure": "ukcm", "UnitedKingdomStatutoryInstrument": "uksi",
    "ScottishStatutoryInstrument": "ssi", "WelshStatutoryInstrument": "wsi",
    "NorthernIrelandStatutoryRule": "nisr", "EuropeanUnionRegulation": "eur",
}
EU = {"EuropeanUnionRegulation": "regulation", "EuropeanEconomicCommunityRegulation": "regulation",
      "EuropeanUnionDirective": "directive", "EuropeanUnionDecision": "decision"}
HISTORIC = re.compile(r"(?:Geo[56]|Eliz2|Edw7|Vict|Edw8and1Geo6)/[0-9]+(?:-[0-9]+)?")
COMPONENTS = {"section", "regulation", "schedule", "part", "chapter", "article",
              "paragraph", "subsection", "contents", "welsh"}
FORMATS = {
    "", "welsh", "contents", "contents/part/N", "section/N", "section/N/N",
    "section/N/N/N", "section/N/subsection/N", "section/N/paragraph/N",
    "regulation/N", "article/N", "part/N", "part/N/chapter/N",
    "schedule", "schedule/N", "schedule/paragraph/N", "schedule/N/paragraph/N",
    "schedule/N/paragraph/N/paragraph/N", "schedule/N/part/N",
}
# Clickable punctuation extending beyond the XML. No differences are forgiven
# by a general quote-stripping or case-folding pass.
PUNCTUATION = {
    ("asc/2025/5/enacted", 34): ("", "”."),
    ("asc/2025/5/enacted/welsh", 34): ("", "”."),
    ("ukpga/2025/26/enacted", 778): ("“", ""),
    ("ukpga/2025/26/enacted", 780): ("", "”."),
    ("ukpga/2025/26/enacted", 1074): ("", "”"),
}


def sources():
    for path, digest in SEALS.items():
        require(sha256((HERE / path).read_bytes()).hexdigest() == digest, "Review " + path)
    docs = selection()
    files = {}
    for folder in [ANNUAL / "evidence", ANNUAL / "primary/evidence"]:
        for key, receipt in load_json(folder / "manifest.json").items():
            require(key not in files, "Duplicate XML capture")
            files[key] = folder, receipt
    for url, _, log, raw in documents():
        key = url.removeprefix(SITE)
        directory, receipt = files[key]
        clml = read_bytes(directory, receipt, url + "/data.xml", key.replace("/", "-") + ".xml.gz")
        require(receipt["sha256"] == docs[url]["sha256"], "Wrong XML edition")
        root = identify(clml, key, docs[url]["title"])
        page = ET.fromstring(raw)
        require(page.find(".//" + X + "base") is None, "Review relative address resolution")
        panel, = page.findall(".//*[@id='viewLegSnippet']")
        yield key, log["sha256"], receipt["sha256"], panel, root


def paths(value):
    """Return the address family, instrument identity, breadth and any issue."""
    if not value:
        return {"issue": "empty"}
    out = {"form": "root" if value.startswith("/") else "page"}
    if re.search(r"[\s\x00-\x1f]", value):
        return dict(out, issue="text in path")
    try:
        url = urlsplit(value)
    except ValueError:
        return dict(out, issue="unreadable")
    if url.scheme:
        out["form"] = "absolute"
    if url.scheme not in ("", "https") or url.netloc != ("www.legislation.gov.uk" if url.scheme else ""):
        return dict(out, issue="scheme or host")
    if not url.path.startswith("/") or not value.startswith((SITE, "/")) or value.startswith("//"):
        return dict(out, issue="unexpected relative path")
    if url.query or "?" in value or "#" in value and not url.fragment:
        return dict(out, issue="unexpected suffix")
    if url.fragment:
        out["fragment"] = url.fragment
    parts = url.path.removeprefix("/").removesuffix("/").split("/")
    if "" in parts:
        return dict(out, issue="empty segment")
    if parts[0] == "id":
        out["scheme"] = "id"
        parts.pop(0)
    elif parts[0] == "european":
        out["scheme"] = "european"
    else:
        out["scheme"] = "document"
    if len(parts) < 3:
        return dict(out, issue="missing identity")
    if parts[0] == "european" and parts[1] in EU.values():
        cut = 4
    elif parts[0] in set(SERIES.values()) | {"ukppa"}:
        cut = 4 if HISTORIC.fullmatch("/".join(parts[1:3])) else 3
    else:
        return dict(out, issue="unexpected series")
    if (len(parts) < cut or not re.fullmatch("[0-9]+", parts[cut - 1])
            or (cut == 3 or parts[0] == "european") and not re.fullmatch("[0-9]{4}", parts[cut - 2])):
        return dict(out, issue="unexpected identity")
    out["instrument"] = "/".join(parts[:cut])
    tail = parts[cut:]
    if any(re.fullmatch(r"(?:part[0-9]+|[0-9]+part)", t) for t in tail):
        return dict(out, issue="joined segments")
    shape = "/".join(t if t in COMPONENTS else "N" if re.fullmatch("[A-Za-z0-9]+", t) else "?" for t in tail)
    if shape not in FORMATS:
        return dict(out, issue="unrecognised path")
    out["scope"] = ("fragment" if url.fragment else "instrument" if shape in {"", "welsh"}
                    else "contents" if shape == "contents" else "provision")
    out["tail"] = "/".join(tail)
    return out


def identifier(node, address):
    """Cross-check structured attributes where supplied by the citation editor."""
    fields = address.get("instrument", "").split("/")
    require(len(fields) >= 3 and not address.get("issue"), "Cannot read citation identity")
    kind = node.get("Class")
    if fields[0] == "european":
        require(fields[1] == EU.get(kind), "Wrong European instrument type")
    else:
        require(fields[0] == SERIES.get(kind), "Wrong series")
    require(fields[-2] == node.get("Year") and int(fields[-1]) == int(node.get("Number", "")),
            "Year or number disagrees with address")
    ref = node.get("SectionRef")
    if ref:
        require(ref.replace("-", "/") == address["tail"], "Provision reference mismatch")


def panel_links(panel):
    counts = Counter()
    outward = []
    for node in panel.iter(X + "a"):
        href = node.get("href")
        image = node.find(X + "img")
        if href is None:
            require(node.get("class") == "LegAnchorID" and not words(node), "Unexpected marker")
            counts["marker"] += 1
        elif not href or href == "#":
            counts["empty"] += 1
        elif href.startswith("#"):
            counts["local"] += 1
        elif image is not None:
            if node.get("class") == "previewImg":
                counts["formula"] += 1
            else:
                require(node in list(panel[0]) and panel[0].get("class") == "crest"
                        and image.get("alt") == "Legislation Crest", "Unexpected linked image")
                counts["crest"] += 1
        else:
            counts["outward"] += 1
            outward.append(node)
    return counts, outward


def window(node, parents, text, bounds):
    """Identify the occurrence in its printed context independently of the href."""
    units = {LEG + "Text": "text", LEG + "Title": "heading", X + "td": "cell"}
    unit = next(a for a in ancestors(node, parents) if a.tag in units)
    kind = units[unit.tag]
    left, right = bounds
    if compact(words(unit)) == compact(words(node)):
        if kind == "heading":
            group = parents[unit]
            require(name(group) == "P1group", "Unknown heading")
            first = group.find(LEG + "P1")
            intro = first.find(".//" + LEG + "Text")
            follow = number(first)
            # A Welsh paragraph opens with (a) directly beneath its P1.
            subs = [p for p in ancestors(intro, parents) if name(p) in {"P2", "P3"}]
            for sub in reversed(subs):
                follow += "(" + number(sub) + ")"
            follow += compact(words(intro))[:40]
            require(compact(words(intro)) and text.startswith(follow, right), "Heading context")
            return "whole heading"
        require(kind == "cell" and parents[unit].tag == X + "tr", "Unlocated link")
        unit = parents[unit]
        kind = "row"
    line, positions = spans(unit)
    start, stop = positions[node]
    require(left >= start and text[left-start:left] == line[:start]
            and text.startswith(line[stop:], right) and (start or stop < len(line)), "Surrounding words")
    return kind


def align(key, i, node, link, parents):
    """Pair by order and label before examining either address."""
    tag = name(node)
    require(link.get("class") == ("LegCitation" if tag == "Citation" else None), "Mismatch in link type")
    label, shown = words(node), words(link)
    before, after = PUNCTUATION.get((key, i), ("", ""))
    require(label and "".join(shown.split()) == before + "".join(label.split()) + after,
            f"Label mismatch {key} #{i}")
    source = next((p for p in ancestors(node, parents) if p.get("DocumentURI")), None)
    require(source is not None and name(source) != "Legislation", "Missing source context")
    region, = [name(a) for a in ancestors(node, parents) if name(a) in {"Body", "Schedules", "PrimaryPrelims"}]
    output = {"index": i, "kind": tag, "label": label, "region": region,
              "source": source.get("DocumentURI").replace(HTTP, SITE)}
    if shown != label:
        output["shown"] = shown
    if node.get("id"):
        output["id"] = node.get("id")
    uri, href = node.get("URI"), link.get("href")
    require(uri and href and ("/" + uri.removeprefix(HTTP) if uri.startswith(HTTP) else uri) == href,
            f"Changed URI {key} #{i}")
    output.update(paths(href), href=href, uri=uri)
    if tag == "Citation":
        identifier(node, output)
        if node.get("SectionRef"):
            output["section_ref"] = node.get("SectionRef")
    else:
        require(node.get("Title") == link.get("title"), "Link title mismatch")
    if output.get("issue") or output.get("fragment"):
        output.update(title=node.get("Title"), line=words(parents[node]))
    return output


def profile(key, panel, root):
    counts, html = panel_links(panel)
    parents = {c: p for p in root.iter() for c in p}
    nodes = [n for n in root.iter() if n.tag in KINDS]
    require(len(nodes) == len(html), "Different outward counts in " + key)
    require(counts["local"] == len(list(root.iter(LEG + "InternalLink"))), "Check local links")
    rows = []
    if nodes:
        text, positions = spans(panel)
        for i, (node, link) in enumerate(zip(nodes, html, strict=True), 1):
            unit = window(node, parents, text, positions[link])
            rows.append(dict(align(key, i, node, link, parents), unit=unit))
    return {"key": key, "anchors": dict(counts), "rows": rows}, nodes, parents


def totals(pages):
    rows = [(d["key"], r) for d in pages for r in d["rows"]]
    counts = Counter()
    for d in pages:
        counts.update(d["anchors"])
    def report(values):
        tally = Counter(values)
        return {"distinct": len(tally), "once": sum(n == 1 for n in tally.values()),
                "repeated": sum(n > 1 for n in tally.values()), "most": max(tally.values())}
    data = {"texts": len(pages), "with_outward": sum(bool(d["rows"]) for d in pages),
            "anchors": dict(counts), "total_anchors": sum(counts.values())}
    for field in ["kind", "form", "scheme", "scope", "unit", "region"]:
        data[field] = dict(Counter(r.get(field, "unclassified") for _, r in rows))
    data["literal"] = report(r["href"] for _, r in rows)
    data["resolved"] = report(urljoin(SITE + k, r["href"]) for k, r in rows)
    data["labels"] = report(r["label"] for _, r in rows)
    data["where_label_and_href_repeat"] = report((r["label"], r["href"]) for _, r in rows)
    data["whitespace_only"] = sum("shown" in r and (k, r["index"]) not in PUNCTUATION for k, r in rows)
    data["section_refs"] = sum("section_ref" in r for _, r in rows)
    data["xml_ids"] = sum("id" in r for _, r in rows)
    data["same_instrument"] = sum(r.get("instrument") == "/".join(k.split("/")[:3]) for k, r in rows)
    data["review"] = [dict(r, key=k) for k, r in rows if r.get("issue") or r.get("fragment")]
    return data
