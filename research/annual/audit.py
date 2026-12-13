"""Read the 2025 CLML captures without resolving any link against the live web.

The unit for a label or self-reference check is an InternalLink element. The
unit for the nesting check is an ordered pair. A row for the second link
records the first link's index in the same document. We do not change the XML.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET

from register import HERE, FRAME, LEG, SITE, registers, require

DC = "{http://purl.org/dc/elements/1.1/}"
LINK = LEG + "InternalLink"
RUN = {LEG + "BlockAmendment", LEG + "BlockExtract"}
NUMBERED = {f"P{n}" for n in range(1, 8)}
REGIONS = ("Body", "Schedules")
DIVISIONS = {"Schedule", "Part", "Chapter"}

# A bare Roman word may be indistinguishable from ordinary prose. In this
# diagnostic a bare token must contain at least one decimal digit.
ATOM = r"[A-Za-z0-9]*[0-9][A-Za-z0-9]*"
BRACKETED = re.compile(r"\(([A-Za-z0-9]+)\)")
PREFIXED = re.compile(
    rf"(?:sections?|subsections?|paragraphs?|sub-paragraphs?|regulations?) "
    rf"(?:\(([A-Za-z0-9]+)\)|({ATOM}))", re.I,
)
SELF = re.compile(r"this (?:section|subsection|paragraph|sub-paragraph|schedule|part|chapter)", re.I)
REGISTRY = HERE / "evidence"
SEALS = {
    "protocol.md": "49f3a6ea345270790543b85665ae6948440b54ff0d29216783b1470b1783587d",
    "follow-up.md": "12a798ea45f69667f2f044790084b9d4663ce6f1f98b03c24f29e388a9ca128c",
    "registers/manifest.json": "cc4d9298d30aa22163210dd139fac6a9e58940bb4bb578d4ec4284b5f5520abb",
    "evidence/manifest.json": "7ef6dfcc0d19727e6b8590c769b278efcd9b557dc0edeb223cf0b0c57faafbc6",
    "editions/manifest.json": "9ab26e670fc31be157ba0ef9b5357d5b2b18a9ef54e5d4c334cf196e8c183aa3",
    "bills/manifest.json": "d77ddbad595f6fee7a4c2bd982948f25cf2bf7fbf96f7b436127b23a1592708c",
    "rendered/manifest.json": "f6e05451cbdeaad72dedea14471bebf799b95d24943bc07ef0c437ada049d004",
}


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_bytes(folder, receipt, url, filename):
    require(receipt["http"] == 200 and receipt["url"] == url
            and receipt["file"] == filename and not receipt.get("failure"), "Wrong response for " + url)
    require(datetime.fromisoformat(receipt["observed"]).utcoffset() is not None, "Undated " + url)
    raw = gzip.decompress((folder / filename).read_bytes())
    require(sha256(raw).hexdigest() == receipt["sha256"], "Digest mismatch for " + filename)
    return raw


def identify(raw, key, title):
    root = ET.fromstring(raw)
    expected = SITE.replace("https:", "http:") + key
    require(root.tag == LEG + "Legislation" and root.get("DocumentURI") == expected
            and root.findtext(".//" + DC + "identifier") == expected
            and root.findtext(".//" + DC + "title") == title, "Unexpected document " + key)
    require(root.find(LEG + "Primary/" + LEG + "Body") is not None, "Missing body " + key)
    if key.startswith("asc/"):
        require(root.findtext(".//" + DC + "language") == ("cy" if key.endswith("/welsh") else "en"),
                "Missing or wrong Senedd language")
    return root


def collection():
    for name, digest in SEALS.items():
        require(sha256((HERE/name).read_bytes()).hexdigest() == digest, "Recheck " + name)
    feeds = registers()
    catalogue = [(entry["id"] + "/enacted" + ("/welsh" if i else ""), name)
                 for f in FRAME for entry in feeds[f] for i, name in enumerate(entry["titles"])]
    log = load_json(REGISTRY / "manifest.json")
    require(set(log) == set(s for s, _ in catalogue) | {"asp/2010/15/enacted"}, "Edition coverage changed")
    for key, title in catalogue:
        row = log[key]
        raw = read_bytes(REGISTRY, row, SITE + key + "/data.xml", key.replace("/", "-") + ".xml.gz")
        yield key, title, row, identify(raw, key, title)


def words(elem):
    return " ".join("".join(elem.itertext()).split()) if elem is not None else ""


def name(elem):
    return elem.tag.removeprefix(LEG)


def ancestors(elem, parents):
    while elem in parents:
        elem = parents[elem]
        yield elem


def number(elem):
    kind = name(elem)
    if kind in NUMBERED:
        return words(elem.find(LEG+"Pnumber"))
    if kind in DIVISIONS:
        return words(elem.find(LEG+"Number"))
    return ""


def label_test(label, destination):
    """Report the comparison even if a superficially matching address is wrong."""
    kind = name(destination)
    target = number(destination)
    if not target:
        return None
    if kind in NUMBERED:
        enclosed = BRACKETED.fullmatch(label)
        prefixed = PREFIXED.fullmatch(label)
        if enclosed:
            form, literal = "bracketed", enclosed[1]
        elif re.fullmatch("[0-9]+", label):
            form, literal = "decimal", label
        elif re.fullmatch(ATOM, label):
            form, literal = "mixed", label
        elif prefixed:
            form, literal = "prefixed", prefixed[1] or prefixed[2]
        else:
            return None
    elif kind in DIVISIONS:
        printed = re.fullmatch(rf"{kind} ({ATOM})", target, re.I)
        extracted = re.fullmatch(rf"(?:{kind}s? )?({ATOM})", label, re.I)
        if not printed or not extracted:
            return None
        form, literal, target = "division", extracted[1], printed[1]
    else:
        return None
    return {"kind": form, "token": literal, "agrees": literal == target}


def location(line):
    """Identify both the inner XML unit and its closest public address."""
    identity = next((n.get("id") for n in line if n.get("id")), None)
    public = next((n.get("DocumentURI") for n in line if n.get("id") and n.get("DocumentURI")), None)
    return {"id": identity, "address": public.replace("http://www.", "https://www.") if public else None}


def snippet(parent, focus, width=76):
    # Locate this occurrence even when an identical label occurs twice in the
    # same parent. A sentinel won't occur in XML 1.0 text.
    pieces = [parent.text or ""]
    for child in parent:
        pieces.extend(["\0" if child is focus else "".join(child.itertext()), child.tail or ""])
    left, right = " ".join("".join(pieces).split()).split("\0")
    return ("…" if len(left) > width else "") + left[-width:], right[:width] + ("…" if len(right) > width else "")


def observations(root):
    """Resolve IDs against the whole capture, not just numbered articles."""
    by_id = defaultdict(list)
    parents, adjacent = {}, {}
    for parent in root.iter():
        if parent.get("id"):
            by_id[parent.get("id")].append(parent)
        prior = None
        for child in parent:
            parents[child] = parent
            if (child.tag == LINK and prior is not None and prior.tag == LINK
                    and not (prior.tail or "").strip()):
                adjacent[child] = prior
            prior = child
    owner = {}
    events = []
    for link in root.iter(LINK):
        trail = list(ancestors(link, parents))
        area = next((name(n) for n in trail if name(n) in REGIONS and name(parents[n]) == "Primary"), None)
        if not area:
            continue
        seq = len(events) + 1
        owner[link] = seq
        ref, label = link.get("Ref"), words(link)
        matched = by_id.get(ref, [])
        left, right = snippet(parents[link], link)
        record = dict(index=seq, area=area, quoted=any(p.tag in RUN for p in trail),
                      source=location(trail), left=left, label=label, right=right,
                      ref=ref, matches=len(matched), attributes={k:v for k,v in link.attrib.items() if k!="Ref"})
        events.append(record)
        if len(matched) != 1:
            continue
        target = matched[0]
        destination = list(ancestors(target, parents))
        record["target"] = dict(location([target, *destination]), kind=name(target), number=number(target))
        uris = [attr for attr in ("IdURI", "DocumentURI") if link.get(attr) is not None]
        if uris:
            record["addresses_agree"] = all(link.get(k) == target.get(k) for k in uris)
        comparison = label_test(label, target)
        if comparison:
            record["literal"] = comparison
        if SELF.fullmatch(label):
            same_kind = next((x for x in trail if x.tag == target.tag), None)
            record["self"] = dict(encloses=target in trail, nearest=same_kind is target,
                                  local=same_kind.get("id") if same_kind is not None else None)
        if link in adjacent:
            previous = adjacent[link]
            options = by_id.get(previous.get("Ref"), [])
            if len(options) == 1:
                record["pair"] = dict(previous=owner[previous], nested=options[0] in destination)
    return events


def issues(row):
    if row["matches"] == 0:
        yield "missing"
    elif row["matches"] > 1:
        yield "ambiguous"
    if row.get("addresses_agree") is False:
        yield "address"
    if row.get("literal", {}).get("agrees") is False:
        yield "label"
    if row.get("self", {}).get("encloses") is False:
        yield "self"
    if row.get("pair", {}).get("nested") is False:
        yield "pair"


def statistics(rows):
    counts = Counter()
    for row in rows:
        counts["links"] += 1
        counts[row["area"].lower()] += 1
        counts["quoted" if row["quoted"] else "outside"] += 1
        counts["unique"] += row["matches"] == 1
        counts["with_uris"] += "addresses_agree" in row
        counts["uri_attributes"] += len(row["attributes"])
        if "literal" in row:
            counts["literal"] += 1
            counts["literal_"+row["literal"]["kind"]] += 1
        if "self" in row:
            counts["self"] += 1
            counts["not_nearest"] += not row["self"]["nearest"]
        if "pair" in row:
            counts["pair"] += 1
        counts["flagged"] += bool(list(issues(row)))
        for issue in issues(row):
            counts["flag_"+issue] += 1
    return dict(sorted(counts.items()))


def study():
    texts, records = [], {}
    for key, title, receipt, root in collection():
        rows = observations(root)
        records[key] = rows
        texts.append({"key": key, "title": title, "act": key.split("/enacted")[0],
                      "series": key.split("/")[0], "language": "cy" if key.endswith("/welsh") else "en",
                      "url": SITE + key, "xml": receipt["url"], "sha256": receipt["sha256"],
                      "observed": receipt["observed"], "counts": statistics(rows)})
    all_rows = [r for rows in records.values() for r in rows]
    totals = {}
    for cohort in ["all", "quoted", "outside", *[k.split("/")[0] for k in FRAME]]:
        subset = [row for key, rows in records.items() for row in rows
                  if cohort == "all" or key.startswith(cohort+"/")
                  or (cohort == "quoted" and row["quoted"]) or (cohort == "outside" and not row["quoted"])]
        totals[cohort] = statistics(subset)
    return {"documents": texts, "counts": totals,
            "targets": dict(sorted(Counter(r["target"]["kind"] for r in all_rows if "target" in r).items())),
            "attributes": dict(sorted(Counter(" ".join(sorted(r["attributes"])) or "Ref alone"
                                              for r in all_rows).items())),
            "unchecked_patterns": dict(sorted(Counter(
                ("unnumbered list target" if r.get("target",{}).get("kind") == "ListItem" else r["label"].casefold())
                for r in all_rows if "literal" not in r and "self" not in r).items())),
            "flags": [dict(key=key, issues=list(issues(r)), **r) for key, rows in records.items()
                      for r in rows if list(issues(r))]}, records
