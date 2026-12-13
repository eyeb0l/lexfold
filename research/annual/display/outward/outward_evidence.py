"""Bind the reading notes to the recorded responses, including failed requests."""
from __future__ import annotations

from collections import Counter
from datetime import datetime
from hashlib import sha256
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

from outward import HERE, LEG, HTTP, SITE, X, load_json, read_bytes, require, words

MANIFESTS = {
    "evidence": "5f9b33a7bb8a9e3391f0c55827128b255deff1135c345ea9f7415bb7861dee9a",
    "checks": "7971f292ddc69e753b5aeae96c011a4a1260ba3dcabdde44422fca09b48a71ab",
    "addresses": "07cdf2a2a2d25e88c5e9ea7291f4143a8dc90f6fb66972a46f08fe1e27402a83",
    "alternates": "59f31e67dc15cb5a3eca4409600bf9264e7ab1b3e78191f7bcd2468ab36449df",
    "numbered": "76d4f70d065a111a0e349a6c9185b0a60b40297c9422d64a5ab18f76911d3476",
    "film": "a5e3cbfb6cae33252e56fc615d82ed56c4f7f414c20b7384ebf16b6227ba7abd",
    "endpoints": "1371209457f79be4aa13fdb4981479ea4ae7102fed9093fa462ae75eba5713ab",
    "depth": "8a41cf108f133fa8a9bfc8e6073f434bb3f5e78ff227f72e70732180f8f0a34f",
    "names": "4d4fb697c66515c657e27f88023fc313a938aec8f02e373553c9fa5d498c209f",
    "remaining": "ed935ca7b4e050b12d74eb07a7593855abcc2d2fd25063c3de75f49b2cd801c5",
}


def notes():
    source = load_json(HERE / "notes.json")
    local = load_json(HERE / "local.json")
    for group, prefix in [(source, "out"), (local, "range")]:
        require(len({r["code"] for r in group}) == len(group), "Repeated warning")
        for r in group:
            series, _, n, _ = r["key"].split("/")
            require(r["code"] == f'{prefix}-{series}-{n}-{r["index"]}', "Warning identity")
            require(r["source"] == SITE + r["key"] and r["provision"].startswith(SITE)
                    and r["suggested"].startswith(SITE) and r["suggested"] != r["href"]
                    and r["evidence"] and all(v.startswith(SITE) for v in r["evidence"]), "Check sources")
    return source, local


def load_all():
    pages, logs = {}, {}
    for folder, digest in MANIFESTS.items():
        directory = HERE / folder
        path = directory / "manifest.json"
        require(sha256(path.read_bytes()).hexdigest() == digest, "Check " + folder)
        manifest = load_json(path)
        require({p.name for p in directory.glob("*.gz")} == {r["file"] for r in manifest.values() if "file" in r},
                "Check captures in " + folder)
        for label, r in manifest.items():
            key = folder + "/" + label
            logs[key] = r
            require(datetime.fromisoformat(r["observed"]).utcoffset() is not None, "Undated response")
            require(r["url"].startswith(SITE), "Unexpected host")
            if "chain" in r:
                chain = r["chain"]
                require(chain[0]["url"] == r["url"] and chain[-1]["url"] == r["effective"]
                        and chain[-1]["http"] == r["http"] and chain[-1]["observed"] == r["observed"]
                        and all(step["url"].startswith(SITE) for step in chain)
                        and all(300 <= step["http"] < 400 for step in chain[:-1]), "Redirect mismatch")
            if r["http"] != 200:
                require("file" not in r and r["failure"] == "HTTP " + str(r["http"]), "Malformed failure")
                continue
            page = ET.fromstring(read_bytes(directory, r, r["url"], label + ".gz"))
            require(page.tag == (LEG + "Legislation" if label.endswith(".xml") else X + "html"),
                    "Unexpected document " + key)
            part = urlsplit(r.get("effective", "")).fragment
            if part:
                one(page, part)
            pages[key] = page
    return pages, logs


def one(root, identifier, phrase=""):
    items = root.findall(f'.//*[@id="{identifier}"]')
    require(len(items) == 1 and phrase in words(items[0]), "Check target " + identifier)
    return items[0]


def panel(pages, label):
    return one(pages[label + ".html"], "viewLegSnippet")


def hrefs(node):
    return [(words(a), a.get("href")) for a in node.iter(X + "a") if a.get("href")]


def confirm_notes(pages, logs):
    outward, local = notes()
    # A 200 on an alternative is insufficient on its own. Where we have an
    # HTML marker, require the marker rather than just the parent document.
    tested = {r["url"] for r in logs.values() if r["http"] == 200}
    proposed = {}
    for k, r in logs.items():
        if r["http"] == 200 and k.endswith(".html"):
            proposed[r["url"]] = pages[k]
    failures = Counter(r["url"] for k, r in logs.items() if r["http"] in (404, 500)
                       and k.split("/")[0] in {"addresses", "names"})
    require(failures == Counter(r["href"] for r in outward if r["kind"] == "http"), "Failure list")
    for r in outward:
        base, _, fragment = r["suggested"].partition("#")
        if base in proposed and fragment:
            one(proposed[base], fragment)
        elif base not in tested:
            require(r["case"] in {"premium", "range", "definition"}, "Unsupported alternative "+base)

    # Match a link within its particular numbered instruction in the narrower
    # HTML view. A count over the page could accept a link in a different group.
    single = set()
    for r in outward + local:
        parts = r["provision"].removeprefix(SITE).split("/")
        require(parts[3] == "section" or parts[3:6:2] == ["schedule", "paragraph"], "Source level")
        count = 5 if parts[3] == "section" else 7
        url = SITE + "/".join(parts[:count] + ["enacted"])
        single.add(url)
        narrow = one(proposed[url], "viewLegSnippet")
        unit = one(narrow, "-".join(parts[3:-1]))
        parents = {c: n for n in narrow.iter() for c in n}
        block = parents[unit]
        if r["code"] == "out-ukcm-4-15":
            # The definitions following “In the table” are a separate list.
            siblings = list(parents[block])
            i = siblings.index(block)
            block = siblings[i+1]
            require("LegTabbedDef" in block.get("class", "").split() and
                    one(narrow, "section-21-5") in list(siblings[i+2]), "Check definition boundary")
        href = r["href"]
        if href.startswith("#"):
            href = "/" + "/".join(parts[:3] + href[1:].split("-") + ["enacted"])
        require(hrefs(block).count((r["label"], href)) == 1, "Separate view " + r["code"])
    return {"single_views": len(single), "outward": dict(Counter(r["kind"] for r in outward)),
            "distinct_outward": len({r["href"] for r in outward}), "local": len(local)}


def benefits(pages):
    scope = "nisr/2008/280/schedule/4/part/3/made"
    units = []
    for file in ["ni-part", "ni-schedule"]:
        root = pages["evidence/" + file + ".xml"]
        node, = [n for n in root.iter(LEG + "Part") if n.get("DocumentURI") == HTTP + scope]
        units.append(words(node))
    require(units[0] == units[1] and all(w in units[0] for w in [
        "WEEKLY AMOUNT OF PREMIUMS SPECIFIED IN PART 2", "Pensioner premium",
        "Severe disability premium", "Carer premium", "Enhanced disability premium"]), "Premium table")
    adjacent = hrefs(panel(pages, "evidence/uc-paragraph"))
    require(("Schedule 4", SITE + "nisr/2008/280/schedule/4") in adjacent, "Check next link")
    one(pages["checks/ni-s9.xml"], "section-9-2", "appropriate secondary percentage")


def chapter_names(pages):
    for stem in ["ipa-contents", "ipa-contents-2025"]:
        root = pages["checks/" + stem + ".xml"]
        chapters = [n.get("ContentRef") for n in root.iter(LEG + "ContentsChapter")]
        require(chapters == [f"part-{part}-chapter-{i}" for part, n in [(2, 3), (6, 3), (8, 2), (9, 2)]
                             for i in range(1, n+1)], "Check chapter list")
    one(pages["checks/ipa-part.xml"], "part-9-chapter-1", "Miscellaneous")
    one(panel(pages, "remaining/4"), "part-1")
    one(panel(pages, "alternates/4"), "part-7")
    one(panel(pages, "alternates/5"), "part-9-chapter-1")
    require(any(h == "/ukpga/2016/25/part/1" for _, h in hrefs(pages["addresses/9.html"])), "Part 1 link")
    for path, fragment in [("addresses/9.html", "pt_1"), ("alternates/12.html", "sec_3__subsec_4")]:
        require(not any(n.get("id") == fragment or n.get("name") == fragment for n in pages[path].iter()),
                "Now has marker " + fragment)
    dpa = pages["checks/dpa-s3.xml"]
    one(dpa, "section-3-4", "Processing")
    one(dpa, "section-3-9", "The data protection legislation")
    one(pages["alternates/12.html"], "section-3-4", "(4)")
    one(pages["alternates/12.html"], "section-3-9", "(9)")
    for i, side in [(3, "II"), (7, "A1"), (8, "A1-chapter-1"), (9, "A1-chapter-3"),
                    (10, "A1-chapter-4"), (11, "A1-chapter-6")]:
        tag = "schedule-7-part-" + side
        one(pages["addresses/13.xml"], tag)
        one(panel(pages, "alternates/" + str(i)), tag)


def planning(pages):
    one(pages["numbered/7.xml"], "section-205-4-a", "sewerage")
    one(pages["numbered/8.xml"], "section-206-4-a", "acquiring, holding")
    for i, mark, words_in_panel in [(3, "205", "including heat networks"), (4, "206", "in relation to land"),
                                    (5, "36C", "Variation of consents"), (6, "37C", "Correction of errors")]:
        node = panel(pages, f"numbered/{i}")
        one(node, "section-" + mark)
        require(words_in_panel in words(node), "Check destination "+mark)
    entries = {n.get("ContentRef") for n in pages["numbered/11.xml"].iter()}
    require("section-36C" in entries and "section-37C" not in entries, "Check earlier electricity contents")
    one(pages["numbered/9.xml"], "section-36C", "to be varied")


def paired(pages):
    source = panel(pages, "film/1")
    links = Counter(h for _, h in hrefs(source))
    require(links[SITE + "ukpga/2009/4/section/1179FC"] == 17
            and not any("1179DJ" in h for h in links), "Standalone section destinations")
    for i in (6, 7):
        require(hrefs(panel(pages, f"film/{i}")) == hrefs(source), "Referred fragment page changed")
    for i, section, subject, first in [(2, "1179DJ", "film or television programme", 3),
                                       (3, "1179FC", "video game", 8)]:
        old = pages[f"film/{i + 2}.xml"]
        require(old.get("DocumentURI") == HTTP + "ukpga/2009/4/2025-03-19", "Prior edition")
        for level in ("2", "2-a", "2-b", "3", "3-a", "3-b", "6", "7", "8"):
            one(old, f"section-{section}-{level}")
        one(old, f"section-{section}-2", subject)
        later = panel(pages, f"film/{i}")
        evidence = [int(h.rsplit("/", 1)[1]) for _, h in hrefs(later) if h.startswith("/id/ukpga/2025/8/section/27/")]
        require([n for n in evidence if n not in (14, 15)] == list(range(first, first + 4)),
                "The target's amendment notes changed")
        require(evidence.count(14) == 4 and evidence.count(15) == 1, "Check qualifications")
    one(pages["depth/4.xml"], "section-25-1", "statutory periodic tenancy")
    one(pages["depth/4.xml"], "section-25-2", "Ground 16")
    one(pages["endpoints/6.xml"], "section-95-6")
    one(pages["endpoints/6.xml"], "section-95-8")


def verify():
    pages, logs = load_all()
    data = confirm_notes(pages, logs)
    benefits(pages)
    chapter_names(pages)
    planning(pages)
    paired(pages)
    data["responses"] = dict(Counter(str(r["http"]) for r in logs.values()))
    data["with_redirect"] = sum(len(r.get("chain", [])) > 1 for r in logs.values())
    return data
