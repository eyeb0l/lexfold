"""Re-read the paired XML. Keep the effect label, its URI and its target distinct."""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime
from hashlib import sha256
import gzip
import json
from pathlib import Path
from xml.etree import ElementTree as ET


HERE = Path(__file__).resolve().parent
CHANGES = HERE.parents[1]
SITE = "https://www.legislation.gov.uk/"
ID = "http://www.legislation.gov.uk/id/"
M = "{http://www.legislation.gov.uk/namespaces/metadata}"
L = "{http://www.legislation.gov.uk/namespaces/legislation}"
DC = "{http://purl.org/dc/elements/1.1/}"
LANG = "{http://www.w3.org/XML/1998/namespace}lang"
DATES = ("2025-01-01", "2026-12-01")
OBSERVED = "2026-12-13"

# The two input comparisons and four earlier sets of readings are held fixed.
# Their own tests check the law and data behind them. Re-read the targets below.
DIGESTS = {
    "results.json": "905677177f5098e41503c0eb524c1296525aabeca858d873cedcb9730802f27d",
    "audit.json": "6ec1c6406fff9f78cce68e00fa88809211a87a86564afbe0d893b8a32f63b907",
    "evidence/manifest.json": "798fecd93db821a4ab21b283514591a5c5e2967a6500adfb6c5ba5b7f9695639",
    "controls/manifest.json": "7341cfe351f6166d0a753128377af297d4bc115b90b15437802038363d49d4e5",
    "notices/evidence/manifest.json": "b52850e48c00b97033902db9cc5d5e51163ef7df010ae128ead4b2e72f0baacc",
    "notices/protocol.md": "ac4d45bef429702a1b5c5fc0c3bd5476f99ec0fc567d5406621402e1e2c35e29",
    "notices/commencement/readings.json": "a1324201aec93389efd0174fa65bdc648f69d05b9408d6872a643b42c5088b4a",
    "notices/contributions/readings.json": "37d6224b16710a7beff0a60c130f4a405abe318d5aefccfac1b24e9930a39557",
    "notices/planning/readings.json": "4b182c3015a9e09f4a7006a4369c7173e62c5e8ee9120e24f428b4ace57ef85a",
    "notices/procurement/readings.json": "ae1beebe4002b4348277faaf3a063e188591aabef39612e028a3df9e804314e5",
    "notices/register/readings.json": "926f8e70e97b483e5da2928241d3bdefc0825ffb64352d647fd83b7fccfe936a",
}


def check(ok, why):
    if not ok:
        raise ValueError(why)


def one(items, why):
    items = list(items)
    check(len(items) == 1, f"Expected one {why}, found {len(items)}")
    return items[0]


def lookup(root, anchor):
    return one((item for item in root.iter() if item.get("id") == anchor), anchor)


def frozen(name):
    raw = (CHANGES / name).read_bytes()
    check(sha256(raw).hexdigest() == DIGESTS[name], "Edition changed, review " + name)
    return json.loads(raw) if name.endswith(".json") else raw


def read_xml(folder, receipts, address):
    record = receipts[address]
    check(record["url"] == SITE + address + "/data.xml" and record["http"] == 200
          and not record.get("failure") and Path(record["file"]).name == record["file"],
          "Receipt for " + address)
    stamp = datetime.fromisoformat(record["observed"])
    check(stamp.utcoffset() is not None and stamp.date().isoformat() == OBSERVED, "Observation date")
    raw = gzip.decompress((CHANGES / folder / record["file"]).read_bytes())
    check(sha256(raw).hexdigest() == record["sha256"], "Capture for " + address)
    root = ET.fromstring(raw)
    meta = one(root.findall(M + "Metadata"), "metadata")
    identifier = one(meta.findall(DC + "identifier"), "edition").text
    check(root.tag == L + "Legislation" and identifier == SITE.replace("https:", "http:") + address
          and meta.findtext(DC + "language", "en") == "en", "Edition for " + address)
    return root


def snapshot(node):
    """Exact parsed subtree, disregarding attribute order and the tail outside the effect."""
    return (node.tag, tuple(sorted(node.attrib.items())), node.text,
            tuple((snapshot(child), child.tail) for child in node))


def target_refs(node, locator):
    # Look inside SectionRange for its two explicit endpoints. Do not infer
    # unseen intermediate numbers or equate section 2 with section 20.
    scope = one(node.findall(M + "AffectedProvisions"), "affected provisions")
    wanted = tuple(locator.split("/"))
    matches = []
    for ref in scope.iter(M + "Section"):
        url = ref.get("URI", "").replace("https://", "http://", 1)
        check(url.startswith(ID), "Malformed target URI")
        path = tuple(url[len(ID):].split("/"))
        if path[:len(wanted)] == wanted:
            matches.append(ref)
    return matches


def paired(earlier, later):
    groups = [list(root.iter(M + "UnappliedEffect")) for root in (earlier, later)]
    check(list(map(snapshot, groups[0])) == list(map(snapshot, groups[1])),
          "Different notice sequences in the two responses")
    return groups[1]


def point(root, ref):
    # Presence is a structural observation. A present paragraph may still be dotted.
    by_anchor = [n for n in root.iter() if n.get("id") == ref.get("Ref")]
    by_uri = [n for n in root.iter() if n.get("IdURI") == ref.get("URI")]
    check(by_anchor == by_uri and len(by_anchor) <= 1, "Target anchor and URI do not agree")
    return bool(by_anchor)


def title(node, field):
    return one((n.text for n in node.findall(M + field) if n.get(LANG, "en") == "en"), field)


def projection(node, locator, comparison):
    return dict(locator=locator, comparison=comparison, id=node.attrib["EffectId"],
                target=node.attrib["AffectedProvisions"], type=node.attrib["Type"],
                authority=node.attrib["AffectingURI"], provision=node.attrib["AffectingProvisions"],
                in_force=[dict(n.attrib) for n in node.iter(M + "InForce")])


def enrich(item, node, refs, doc_pair, index):
    check(node.get("URI") == ID + "effect/" + item["id"], "Different identifier in a selected effect URI")
    check(node.get("AffectedURI") == ID + "/".join(item["locator"].split("/")[:3]), "Affected instrument")
    targets = [dict(**e.attrib, earlier=point(doc_pair[0], e), later=point(doc_pair[1], e)) for e in refs]
    children = {}
    for name in ("AffectedProvisions", "AffectingProvisions", "CommencementAuthority", "CommencingProvisions"):
        children[name] = [dict(n.attrib, text="".join(n.itertext())) for e in node.iter(M + name)
                          for n in e.iter(M + "Section")]
    for name in ("AffectedProvisions", "AffectingProvisions"):
        check("".join(node.find(M + name).itertext()) == node.attrib[name], "Printed reference " + name)
    ranges = [dict(r.attrib) for r in node.find(M + "AffectedProvisions").iter(M + "SectionRange")]
    version = SITE + item["locator"] + "/"
    notes = {k: v for k, v in node.attrib.items()
             if k in {"Comments", "Notes", "AppendedCommentary", "AppliedModified",
                      "AffectingTerritorialApplication", "AffectedExtent", "AffectingEffectsExtent"}}
    return dict(**item, ordinal=index, target_title=title(node, "AffectedTitle"),
                source_title=title(node, "AffectingTitle"), effect_uri=node.attrib["URI"],
                requires_applied=node.attrib["RequiresApplied"], modified=node.attrib["Modified"],
                publisher=notes, references=children, endpoints=targets, ranges=ranges,
                url=version + DATES[1], xml_url=version + DATES[1] + "/data.xml",
                earlier_xml_url=version + DATES[0] + "/data.xml")


def screen(rows, receipts, expected):
    """Enumerate both response sets, preserving duplicates and publisher order."""
    check(len(rows) == 125 and len(receipts) == 250, "Selection size")
    pairs, notices, appearances = {}, [], []
    for row in rows:
        before, after = row["before_url"], row["after_url"]
        key = after.removeprefix(SITE).rsplit("/", 1)[0]
        addresses = [f"{key}/{edition}" for edition in DATES]
        check(key not in pairs and [SITE + part for part in addresses] == [before, after], "Pairing " + key)
        pair = [read_xml("evidence", receipts, part) for part in addresses]
        pairs[key] = pair
        for node in paired(*pair):
            appearances.append((key, node))
            if refs := target_refs(node, key):
                base = projection(node, key, row["status"])
                idx = len(notices)
                check(idx < len(expected) and base == expected[idx], f"Effect {idx + 1} differs from the audit")
                notices.append(enrich(base, node, refs, pair, idx + 1))
    check(len(notices) == len(expected) == len({e["id"] for e in notices}) == 23, "Incomplete or repeated target")
    return notices, pairs, appearances


def counts(notices):
    states = Counter()
    for entry in notices:
        flags = entry["in_force"]
        prospective = any(f.get("Prospective") == "true" for f in flags)
        dated = any("Date" in f for f in flags)
        states["both" if dated and prospective else "dated_only" if dated else
               "prospective_only" if prospective else "neither"] += 1
    refs = [ref for e in notices for ref in e["endpoints"]]
    locations = {e["locator"]: e["comparison"] for e in notices}
    return dict(notices=len(notices), targets=len(locations), target_comparisons=dict(Counter(locations.values())),
                instructions_from=len({e["authority"] for e in notices}),
                prospective=states["prospective_only"] + states["both"],
                dated=states["dated_only"] + states["both"], dated_and_prospective=states["both"],
                modified_after_baseline=sum(e["modified"][:10] > DATES[0] for e in notices),
                requires_applied=dict(Counter(e["requires_applied"] for e in notices)),
                explicit_unapplied=sum(any(f.get("Applied") == "false" for f in e["in_force"]) for e in notices),
                endpoint_visits=len(refs), distinct_endpoints=len({ref["URI"] for ref in refs}),
                earlier_endpoints=len({ref["URI"] for ref in refs if ref["earlier"]}),
                later_endpoints=len({ref["URI"] for ref in refs if ref["later"]}))


def background(appearances):
    """A control outside the 23. Never assign a legal outcome to excluded entries."""
    occurrences = Counter()
    identifiers = defaultdict(set)
    documents = defaultdict(list)
    effects = {}
    for locator, node in appearances:
        key, uri = node.attrib["EffectId"], node.attrib["URI"]
        occurrences[locator] += 1
        identifiers[key].add(uri)
        documents[uri].append(locator)
        if uri in effects:
            check(snapshot(node) == snapshot(effects[uri]), "Same URI on different notices")
        effects[uri] = node
    # These include distinct URIs with the same identifier. Retain both.
    repeats = []
    for key, uris in sorted(identifiers.items()):
        if len(uris) > 1:
            versions = [effects[u] for u in sorted(uris)]
            check(len(uris) == 2 and all(v.get("AffectedProvisions") == "Table of Contents"
                  and v.get("AffectedURI") == ID + "uksi/2013/376" for v in versions),
                  "Recheck duplicate identifiers")
            check(documents[versions[0].get("URI")] == documents[versions[1].get("URI")],
                  "Different captures for duplicate identifiers")
            repeats.append(dict(id=key, target=versions[0].get("AffectedProvisions"),
                                locators=sorted(documents[versions[0].get("URI")]),
                                records=[{k: v.attrib[k] for k in ("URI", "Row", "Modified")} for v in versions]))
    stamped = {u: n.get("Modified")[:10] for u, n in effects.items() if n.get("Modified")}
    after = [dict(uri=u, modified=stamp, target=effects[u].get("AffectedProvisions"),
                  locators=sorted(documents[u])) for u, stamp in sorted(stamped.items()) if stamp > DATES[1]]
    return dict(with_notices=len(occurrences), appearances=sum(occurrences.values()),
                effect_ids=len(identifiers), effect_uris=len(effects),
                uri_suffix_differs=sum(u.rsplit("/", 1)[1] != n.get("EffectId") for u, n in effects.items()),
                stamped_uris=len(stamped), uri_dates_after_baseline=sum(v > DATES[0] for v in stamped.values()),
                late=after, repeated_ids=repeats)
