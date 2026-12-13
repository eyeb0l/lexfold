"""Check the scope of the four series against the combined primary feed for 2025."""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
import time
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import audit
from certificate import projection
from register import ATOM, FRAME, LEG, OPEN, SITE, parse, registers, register_url, require

COMBINED = "primary/2025"
SUPPLEMENT = ("ukla/2025", "ukcm/2025")
SIZES = {"ukpga": 36, "asp": 15, "nia": 6, "asc": 5, "ukla": 2, "ukcm": 4}
SEALS = {
    "protocol.md": "0bd881d75d88932ed6101bc4157fef1a03b73b7490bca787cd52288515c11edc",
    "registers/manifest.json": "7a3ca05ad63c4d6849832c48e3928c6d11cf621090494a919a26a562a3d8c015",
    "evidence/manifest.json": "83fa58a4ca6a9596d8e6388d00df3256db7d16c082d069cd6c958e95bf1ebd00",
    "../registers/manifest.json": "cc4d9298d30aa22163210dd139fac6a9e58940bb4bb578d4ec4284b5f5520abb",
    "../results.json": "fb7741ba3a81ba2ba1e079f82dce14b049db49021b5aa787948e2d12772cbaac",
}


def combined(raw, expected):
    root = ET.fromstring(raw)
    ident = register_url(COMBINED).split("?")[0].replace("https:", "http:")
    require(root.tag == ATOM+"feed" and [e.text for e in root.findall(ATOM+"id")] == [ident],
            "Wrong primary feed")
    query, = root.findall(OPEN+"Query")
    require(query.get(LEG+"type") == "primary"
            and query.get(LEG+"year") == "2025", "Wrong query")
    require(all([e.text for e in root.findall(tag)] == ["1"] for tag in (LEG+"page", LEG+"morePages", OPEN+"startIndex"))
            and root.find(ATOM+"link[@rel='next']") is None, "More than one page")
    year, = root.findall(".//"+LEG+"facetYear[@year='2025']")
    total, = root.findall(OPEN+"totalResults")
    require(total.text == year.get("total") == year.get("value")
            == str(len(expected)) == str(sum(SIZES.values())), "Total disagrees")
    facets = [(e.get("href"), e.get("value")) for e in root.findall(".//"+LEG+"facetType")]
    wanted = [(register_url(k+"/2025").replace("https:", "http:"), str(count)) for k, count in SIZES.items()]
    require(sorted(facets) == sorted(wanted), "Different series or counts")
    by_id = {}
    prefix = SITE.replace("https:", "http:")+"id/"
    for entry in root.findall(ATOM+"entry"):
        identity, = entry.findall(ATOM+"id")
        uri = identity.text or ""
        require(uri.startswith(prefix) and uri.removeprefix(prefix) not in by_id, "Unexpected or repeated identity")
        key = uri.removeprefix(prefix)
        title, = entry.findall(ATOM+"title")
        if key.startswith("asc/"):
            spans = title.findall("{*}div/{*}span")
            require([t.get("{http://www.w3.org/XML/1998/namespace}lang") for t in spans] == ["en", "cy"],
                    "Incorrect language order")
            names = [audit.words(t) for t in spans]
        else:
            names = [audit.words(title)]
        by_id[key] = names
    require(by_id == expected, "Identity or title differs between the combined and individual registers")
    return by_id


def feeds(directory):
    log = audit.load_json(directory/"manifest.json")
    require(set(log) == {COMBINED, *SUPPLEMENT}, "Missing or extra registers")
    def raw(key):
        return audit.read_bytes(directory, log[key], register_url(key), key.replace("/", "-")+".atom.gz")
    data = registers()
    data.update({key: parse(raw(key), key) for key in SUPPLEMENT})
    all_titles = {d["id"]: d["titles"] for key in (*FRAME, *SUPPLEMENT) for d in data[key]}
    combined(raw(COMBINED), all_titles)
    return [d for feed in SUPPLEMENT for d in data[feed]]


def compare(raw, key, records):
    # A separate event-based XML reader checks the order and relationships,
    # including failures. The Lean file covers only the four original series.
    extra, details = projection.project(raw, key)
    require(len(records) == len(extra), "Wrong link count")
    for row, (other, pair, self_link) in zip(records, projection.readings(extra), strict=True):
        require((row["index"], row["area"], row["quoted"], row["label"], row["ref"], row["matches"],
                 row["source"]["id"], row["target"]["id"], row.get("pair", {}).get("nested"),
                 row.get("self", {}).get("encloses"))
                == (other.index, other.region, other.quoted, other.label, other.ref, 1, other.source,
                    other.target.id, pair, self_link), f"Readers differ at {key} link {other.index}")
    return details["outside_scope"]


def rebuild():
    sealed = {}
    for path, seal in SEALS.items():
        sealed[path] = (HERE/path).read_bytes()
        require(sha256(sealed[path]).hexdigest() == seal, "Review "+path)
    extra = feeds(HERE/"registers")
    log = audit.load_json(HERE/"evidence/manifest.json")
    require(set(log) == {d["id"]+"/enacted" for d in extra}, "Missing or extra texts")
    docs = []
    all_rows = []
    for doc in extra:
        key = doc["id"]+"/enacted"
        raw = audit.read_bytes(HERE/"evidence", log[key], SITE+key+"/data.xml", key.replace("/", "-")+".xml.gz")
        title, = doc["titles"]
        root = audit.identify(raw, key, title)
        rows = audit.observations(root)
        outside = compare(raw, key, rows)
        all_rows.extend(rows)
        docs.append(dict(key=key, act=doc["id"], title=title, language="en", url=SITE+key, xml=log[key]["url"],
                         series=key.split("/")[0], observed=log[key]["observed"], sha256=log[key]["sha256"],
                         elsewhere=outside, counts=audit.statistics(rows), links=rows))
    counts = audit.statistics(all_rows)
    require(counts["links"] == counts["unique"] == 434 and counts["flagged"] == 0,
            "Recheck destinations and read any new flag")
    require((counts["literal"], counts["self"], counts["pair"]) == (333, 89, 52), "Check the eligibility tests")
    base = json.loads(sealed["../results.json"])
    rows = base["documents"]
    require(Counter(v["series"] for v in rows if v["language"]=="en") == Counter(
        {k:SIZES[k] for k in ("ukpga", "asp", "nia", "asc")}) and len(rows) == 67, "Changed original sample")
    original = {d["key"]: d["title"] for d in rows}
    require(original == {e["id"]+"/enacted"+("/welsh" if i else ""): name
                         for k, entries in registers().items() if k in FRAME
                         for e in entries for i, name in enumerate(e["titles"])}, "Original coverage differs")
    complete = {k: base["counts"]["all"][k]+counts[k] for k in ("links","unique","literal","self","pair","flagged")}
    require(complete["links"] == complete["unique"] == 19976, "Check combined totals")
    return dict(series=SIZES, registers=[register_url(k) for k in (COMBINED, *FRAME, *SUPPLEMENT)],
                original_texts=len(rows), supplement=counts, documents=docs, combined=complete,
                scope="Body and Schedules, 2025 primary feed as observed in December 2026. "
                      "Only the six additions have link details in this file. The separate Lean certificate "
                      "covers only the original 67 texts.", seals=SEALS)


def observe(folder):
    from collect import CLML
    from register import acquire
    require(not folder.exists(), "Choose a new directory")
    acquire(folder/"registers", (COMBINED, *SUPPLEMENT))
    docs = folder/"evidence"
    docs.mkdir()
    log = {}
    for row in feeds(folder/"registers"):
        time.sleep(5)
        key = row["id"]+"/enacted"
        log[key] = CLML.download(key, docs)
        (docs/"manifest.json").write_text(json.dumps(log, indent=2, sort_keys=True)+"\n")
        require(log[key]["http"] == 200 and not log[key].get("failure"), "Inspect "+key)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--observe", type=Path, help="Record a fresh comparison separately from the archive")
    mode.add_argument("--write", action="store_true")
    args = parser.parse_args()
    if args.observe:
        observe(args.observe)
    else:
        result = rebuild()
        output = HERE/"results.json"
        if args.write:
            output.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True)+"\n")
        require(result == audit.load_json(output), "Result changed")
        print("Primary legislation", result["combined"])
