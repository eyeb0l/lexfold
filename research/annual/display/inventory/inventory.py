"""Independent offline count of fragment destinations on whole as-enacted pages."""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
from collections import Counter, defaultdict
from html.parser import HTMLParser
from io import BytesIO, StringIO
import json
from pathlib import Path
import re
from urllib.parse import urljoin, urldefrag
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
ANNUAL = HERE.parents[1]
SITE = "https://www.legislation.gov.uk/"
CL = "{http://www.legislation.gov.uk/namespaces/legislation}"
META = "{http://www.legislation.gov.uk/namespaces/metadata}"
H = "{http://www.w3.org/1999/xhtml}"
XML = "{http://www.w3.org/XML/1998/namespace}"
SHELVES = ("blocks/whole", "blocks/limits/evidence", "display/evidence", "display/retry")
SELECTION = {"original": ("evidence", "results.json"), "extension": ("primary/evidence", "primary/results.json")}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def captured(shelf, record):
    path = ANNUAL / shelf / record["file"]
    raw = gzip.decompress(path.read_bytes())
    require(record["http"] == 200 and hashlib.sha256(raw).hexdigest() == record["sha256"],
            f"Check status and uncompressed SHA-256 for {path}")
    return raw


def frame():
    """Use prior lists for membership only. Recount every link from source bytes."""
    pages = defaultdict(list)
    for shelf in SHELVES:
        for response in read_json(ANNUAL / shelf / "manifest.json").values():
            pages[response["url"]].append((shelf, response))
    seen = set()
    for cohort, (shelf, membership) in SELECTION.items():
        records = read_json(ANNUAL / shelf / "manifest.json")
        for item in read_json(ANNUAL / membership)["documents"]:
            key = item["key"]
            url = SITE + key
            require(key not in seen and "/2025/" in key, f"Check selection {key}")
            seen.add(key)
            clml = records[key]
            require(clml["url"] == url + "/data.xml", f"XML edition differs for {key}")
            successes = [(s, r) for s, r in pages[url] if r.get("http") == 200]
            require(len(successes) == 1, f"{key} has {len(successes)} successful captures")
            location, page = successes[0]
            failed = [{"shelf": s, **r} for s, r in pages[url] if r.get("http") != 200]
            yield cohort, key, location, failed, captured(shelf, clml), captured(location, page)


def local_name(element):
    return element.tag.rsplit("}", 1)[-1]


def words(element):
    return " ".join("".join(element.itertext()).split())


def xml_inventory(root):
    """Return XML target inventory and a frequency vector for each literal Ref."""
    nodes, pointers = defaultdict(list), defaultdict(Counter)
    stats = Counter()
    primary = root.findall(CL + "Primary")
    require(len(primary) == 1 and len(primary[0].findall(CL + "Body")) == 1, "Check primary body")
    require(len(primary[0].findall(CL + "Schedules")) <= 1, "Check schedules")

    def visit(node, parent=None, area="", context="outside"):
        if parent is primary[0] and node.tag in (CL + "Body", CL + "Schedules"):
            area = local_name(node)
        if node.tag in (CL + "BlockAmendment", CL + "BlockExtract"):
            context = node.get("Context", "unspecified")
            require(context in ("main", "schedule"), f"Unclassified quoted context {context}")
            stats[local_name(node)] += 1
        if node.get("id"):
            nodes[node.get("id")].append((node, parent, area, context))
        if node.tag == CL + "InternalLink":
            if area:
                ref = node.get("Ref")
                require(ref and not ref.isspace(), "Missing Ref")
                pointers[ref][context] += 1
            else:
                stats["out_of_scope_internal"] += 1
        if node.tag in (CL + "Citation", CL + "ExternalLink", CL + "Footnote", CL + "FootnoteRef",
                        CL + "Commentary", CL + "CommentaryRef", META + "Note"):
            stats[local_name(node)] += 1
        if node.tag == CL + "P1" and area and not node.get("id"):
            stats["unlabelled_P1_" + context] += 1
        for child in node:
            visit(child, node, area, context)

    visit(root)
    return nodes, pointers, stats


class AttributeStream(HTMLParser):
    """Second tokenisation to check the XML parser's handling of the saved XHTML."""
    def __init__(self):
        super().__init__()
        self.keys = []

    def handle_starttag(self, tag, attrs):
        self.keys.extend(signature(tag, dict(attrs)))


def signature(tag, attrs):
    if "id" in attrs:
        yield ("id", attrs["id"])
    if tag == "a":
        yield ("a", attrs.get("href"), attrs.get("name"))


def page_tree(raw, key):
    root = ET.fromstring(raw)
    require(root.tag == H + "html", f"Expected XHTML for {key}")
    stream = AttributeStream()
    stream.feed(raw.decode("utf-8"))
    stream.close()
    require(stream.keys == [k for e in root.iter() for k in signature(local_name(e), e.attrib)],
            f"The HTML and XML parsers disagree for {key}")
    snippets = root.findall(".//*[@id='viewLegSnippet']")
    require(len(snippets) == 1 and "LegSnippet" in snippets[0].get("class", "").split(),
            f"Check the legislation boundary in {key}")
    intro = "/" + key.replace("/enacted", "/introduction/enacted")
    crest = [a.get("href") for p in snippets[0].iter(H + "p") if p.get("class") == "crest"
             for a in p.iter(H + "a")]
    require(crest == [intro], f"Unexpected introduction for {key}")
    languages = [m.get("content") for m in root.iter(H + "meta") if m.get("name") == "DC.language"]
    require(languages == ["cy"] if key.endswith("/welsh") else languages in ([], ["eng"]),
            f"Check DC.language for {key}")
    return root


def fragment_inventory(root, url):
    """Count every a, including targets without href and controls outside the snippet."""
    ids, names, links = defaultdict(list), Counter(), defaultdict(Counter)
    stats = Counter()
    parents = {child: node for node in root.iter() for child in node}
    order = {node: i for i, node in enumerate(root.iter(), 1)}
    require(sum(e.get("id") == "viewLegSnippet" for e in order) == 1, "No unique snippet boundary")

    def visit(node, inside=False, marginal=False, hidden=False):
        require(node.tag not in (H + "base", H + "area", H + "iframe") and XML + "base" not in node.attrib,
                "Check alternative hyperlink or base semantics")
        inside = inside or node.get("id") == "viewLegSnippet"
        region = "snippet" if inside else "surround"
        classes = node.get("class", "").split()
        marginal = marginal or node.tag == H + "tfoot" or any(
            re.match(r"Leg(?:Prelims|Footnote|Note|Commentary|Annotation)", c) for c in classes)
        style = re.sub(r"\s+", "", node.get("style", "").lower())
        hidden = (hidden or "hidden" in node.attrib or node.get("aria-hidden") == "true"
                  or "display:none" in style or "visibility:hidden" in style)
        if node.get("id"):
            ids[node.get("id")].append((node, region, hidden))
        elif "id" in node.attrib:
            stats["empty_ids"] += 1
        if node.tag == H + "a":
            href = node.get("href")
            if node.get("name"):
                names[node.get("name")] += 1
            if href is None:
                kind = "no_href"
            elif not href:
                kind = "empty_href"
            elif href == "#":
                kind = "hash_only"
            elif href.startswith("#"):
                require("%" not in href and not any(c.isspace() for c in href),
                        f"Check encoding or whitespace before comparing {href}")
                links[href[1:]][region] += 1
                kind = "fragment"
                if inside and marginal:
                    stats["marginal_fragment"] += 1
                if inside and hidden:
                    stats["hidden_fragment"] += 1
            else:
                kind = "other"
                require(href == href.strip(), f"Check whitespace in href {href!r}")
                if "#" in href:
                    require(urldefrag(urljoin(url, href)).url != url, f"Same-page URL {href}")
                    stats["other_with_hash"] += 1
                if inside:
                    if "LegCitation" in classes:
                        stats["citations"] += 1
                    elif "previewImg" in classes:
                        stats["image_previews"] += 1
                    elif parents[node].get("class") == "crest":
                        stats["crests"] += 1
                    else:
                        stats["other_in_text"] += 1
            stats[region + "_" + kind] += 1
        for child in node:
            visit(child, inside, marginal, hidden)

    visit(root)
    stats["named_anchors"] = sum(names.values())
    return ids, names, links, stats, order, parents


def repeated(nodes, number, parents):
    """Test the actual shape of duplicates without assuming two matches are adjacent."""
    if len(nodes) == 2:
        outer, inner = nodes
        # The Welsh number has one further language wrapper inside the repeated spans.
        plain = not len(inner) or (len(inner) == 1 and inner[0].tag == H + "span"
                                  and inner[0].attrib == {XML + "lang": "cy"} and not len(inner[0]))
        if (outer.tag == inner.tag == H + "span" and parents[inner] is outer and len(outer) == 1
                and plain and number and words(outer) == words(inner) == number):
            return "one_number", []
    headings = []
    for node in nodes:
        if node.tag != H + "a" or node.get("class") != "LegAnchorID" or "href" in node.attrib or words(node):
            return "other_multiple", []
        siblings = list(parents[node])
        following = siblings[siblings.index(node) + 1:][:1]
        if not following or local_name(following[0]) not in ("h2", "h3", "h4", "h5", "h6"):
            return "other_multiple", []
        headings.append(following[0])
    if (any(c.startswith("LegP1Container") for c in headings[0].get("class", "").split())
            and all("LegP2GroupTitle" in h.get("class", "").split() for h in headings[1:])):
        first = " ".join(words(c) for c in headings[0])
        return "several_headings", [first] + [words(h) for h in headings[1:]]
    return "other_multiple", []


def heading_index(html):
    """A separate descriptive control for *targets* lacking ids. Do not repair links."""
    strict, amended = defaultdict(list), defaultdict(list)
    for element in html.find(".//*[@id='viewLegSnippet']").iter():
        if not re.fullmatch(r"h[1-6]", local_name(element)):
            continue
        numbers = [c for c in element if any(k.startswith("LegP1No") for k in c.get("class", "").split())]
        titles = [c for c in element if any(k.startswith("LegP1GroupTitle") for k in c.get("class", "").split())]
        if len(numbers) == len(titles) == 1:
            number = re.sub("^[“‘]", "", words(numbers[0]))
            title = words(titles[0])
            strict[number, title].append(element)
            if "Amend" in numbers[0].get("class", ""):
                amended[number.removesuffix("."), title].append(element)
    return strict, amended


def check_heading(parent, number, index, order, parents):
    title = parent.find(CL + "Title") if parent is not None and parent.tag == CL + "P1group" else None
    if title is None or not number:
        return "", "", "", ""
    pair = number, words(title)
    raw, amended = [lookup.get(pair, []) for lookup in index]
    anchored = 0
    for heading in amended:
        siblings = list(parents[heading])
        i = siblings.index(heading)
        anchored += bool(any(e.get("id") or e.get("name") for e in heading.iter())
                         or (i and siblings[i - 1].tag == H + "a"))
    return len(raw), len(amended), " ".join(str(order[h]) for h in amended), anchored


def compare(key, xml, html):
    """Index destinations independently of the text, labels and order of the pointers."""
    xn, refs, xstats = xml_inventory(xml)
    ids, names, links, hstats, order, parents = fragment_inventory(html, SITE + key)
    rows, headings = [], []
    # Expand the inventory to unreferenced, labelled P1s as a test of the pattern.
    candidates = set(refs) | set(links) | {
        ref for ref, entries in xn.items() if any(e.tag == CL + "P1" and area for e, _, area, _ in entries)}
    insensitive = {re.sub("[^a-z0-9]", "", k.casefold()) for k in ids}
    id_text = "\n".join(ids)
    index = heading_index(html)
    for ref in sorted(candidates):
        items = xn.get(ref, [])
        xnode, parent, area, context = items[0] if len(items) == 1 else (None, None, "", "")
        xtype = local_name(xnode) if xnode is not None else ""
        number = xnode.find(CL + "Pnumber") if xnode is not None else None
        number = words(number) if number is not None else ""
        hits = ids.get(ref, [])
        nodes = [n for n, _, _ in hits]
        if len(nodes) <= 1:
            shape = "single" if nodes else "missing"
        else:
            shape, titles = repeated(nodes, number, parents)
            if titles:
                headings.append({"key": key, "id": ref, "pointers": links[ref]["snippet"], "headings": titles})
        row = dict(key=key, id=ref, xml_ids=len(items), type=xtype, area=area, context=context,
                   parent=local_name(parent) if parent is not None else "", number=number,
                   from_main=refs[ref]["main"], from_schedule=refs[ref]["schedule"],
                   from_outside=refs[ref]["outside"], xml=sum(refs[ref].values()),
                   snippet=links[ref]["snippet"], surround=links[ref]["surround"],
                   html_ids=len(nodes), names=names[ref], shape=shape,
                   outside_ids=sum(region != "snippet" for _, region, _ in hits),
                   hidden_ids=sum(hidden for _, _, hidden in hits),
                   positions=" ".join(str(order[e]) for e in nodes),
                   kinds=" | ".join(local_name(e) + "." + ".".join(e.get("class", "").split()) for e in nodes))
        # Candidate tests only. Never substitute a near match for the literal id.
        digits_found = bool(re.fullmatch(r"p[0-9]+", ref)) and ref[1:] in id_text
        row["near"] = int(not nodes and (re.sub("[^a-z0-9]", "", ref.casefold()) in insensitive
                                         or ref in id_text or digits_found))
        control = ("", "", "", "")
        if not nodes and xtype == "P1":
            control = check_heading(parent, number, index, order, parents)
        row["strict_heads"], row["amend_heads"], row["head_positions"], row["anchored_heads"] = control
        rows.append(row)
    return rows, headings, xstats, hstats


def summarise(rows):
    targeted = [r for r in rows if r["xml"]]
    totals = Counter({k: 0 for k in ("unequal_identifiers", "xml_excess", "html_excess")})
    for r in rows:
        if r["xml"] != r["snippet"]:
            totals["unequal_identifiers"] += 1
            totals["xml_excess"] += max(0, r["xml"] - r["snippet"])
            totals["html_excess"] += max(0, r["snippet"] - r["xml"])
        if r["surround"]:
            totals["surround_distinct"] += 1
            totals["surround_to_xml"] += r["surround"] if r["xml"] else 0
            totals["surround_not_single"] += r["surround"] if r["html_ids"] != 1 else 0
        if r["type"] == "P1" and r["area"]:
            group = "P1_" + r["context"] + "_" + r["shape"]
            totals[group] += 1
            totals[group + "_targeted"] += int(bool(r["xml"]))
            totals[group + "_pointers"] += r["xml"]
            totals[group + "_near"] += r["near"]
            if r["shape"] == "missing":
                totals["strict_heads_" + str(r["strict_heads"])] += 1
                totals["amend_heads_" + str(r["amend_heads"])] += 1
                totals["anchored_heads"] += r["anchored_heads"] or 0
    for r in targeted:
        n = r["xml"]
        totals["xml"] += n
        totals["distinct"] += 1
        totals["xml_not_single"] += int(r["xml_ids"] != 1)
        totals["hidden_or_outside"] += int(bool(r["hidden_ids"] or r["outside_ids"]))
        totals["named_fallback"] += int(not r["html_ids"] and bool(r["names"]))
        for label in (r["shape"], "matches_" + str(r["html_ids"])):
            totals[label] += n
            totals[label + "_distinct"] += 1
        totals["from_quote"] += r["from_main"] + r["from_schedule"]
        totals["from_outside"] += r["from_outside"]
        for label in ("from_main", "from_schedule", "from_outside"):
            totals[r["shape"] + "_" + label] += r[label]
    return totals


def tsv(rows):
    buf = StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(rows[0]), delimiter="\t", lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue().encode("utf-8")


def build():
    pages, rows, headings, failures = [], [], [], []
    groups = defaultdict(Counter)
    for cohort, key, shelf, failed, raw_xml, raw_page in frame():
        failures.extend(failed)
        language = "cy" if key.endswith("/welsh") else "en"
        xml = ET.fromstring(raw_xml)
        require(xml.get("DocumentURI", "").replace("http:", "https:") == SITE + key
                and xml.get(XML + "lang", "en") == language, f"Check XML identity for {key}")
        page = page_tree(raw_page, key)
        result, titles, xs, hs = compare(key, xml, page)
        rows.extend(result)
        headings.extend(titles)
        counts = summarise(result)
        counts.update(xs)
        counts.update(hs)
        for k in ("BlockExtract", "Footnote", "FootnoteRef", "Commentary", "CommentaryRef",
                  "out_of_scope_internal", "marginal_fragment", "hidden_fragment", "snippet_empty_href",
                  "snippet_hash_only", "surround_empty_href", "surround_no_href"):
            counts.setdefault(k, 0)
        counts["texts"] = 1
        counts["without_marks"] = int(not counts["xml"])
        counts["with_missing"] = int(bool(counts["missing"]))
        counts["with_multiple"] = int(bool(counts["one_number"] + counts["several_headings"] + counts["other_multiple"]))
        counts["other_totals_differ"] = int(hs["citations"] != xs["Citation"] or hs["other_in_text"] != xs["ExternalLink"])
        for group in ("all", cohort, "Welsh" if language == "cy" else key.split("/")[0]):
            groups[group].update(counts)
        columns = ("xml distinct from_quote from_outside missing missing_distinct single single_distinct "
                   "one_number one_number_distinct several_headings several_headings_distinct other_multiple "
                   "snippet_fragment unequal_identifiers xml_excess html_excess surround_fragment "
                   "surround_hash_only snippet_other surround_other snippet_no_href").split()
        pages.append(dict(key=key, cohort=cohort, language=language, shelf=shelf,
                          **{col: counts[col] for col in columns}))
    require([(groups[g]["texts"], groups[g]["xml"]) for g in SELECTION] == [(67, 19542), (6, 434)],
            "Recheck membership and denominators")
    require(len({p["key"].split("/enacted")[0] for p in pages}) == 68, "Recheck enactment count")
    report = dict(groups=dict(groups), failed_requests=failures, repeated_headings=headings)
    return {"summary.json": (json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode(),
            "pages.tsv": tsv(pages), "destinations.tsv.gz": tsv(rows)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="replace the three local outputs")
    args = parser.parse_args()
    for name, raw in build().items():
        path = HERE / name
        if args.write:
            if name.endswith(".gz"):
                stream = BytesIO()
                with gzip.GzipFile(fileobj=stream, mode="wb", compresslevel=9, mtime=0) as handle:
                    handle.write(raw)
                path.write_bytes(stream.getvalue())
            else:
                path.write_bytes(raw)
        saved = path.read_bytes()
        require((gzip.decompress(saved) if name.endswith(".gz") else saved) == raw, f"Results differ in {name}")
    print("Recounted 73 pages and 19,976 XML marks. All three outputs match.")


if __name__ == "__main__":
    main()
