"""Offline check of neighbouring definition lists and selected dated responses."""

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from repeated.census import (  # noqa: E402
    DATA, DAY, LEG, LEVELS, QUOTES, SITE, SKIP, XHTML, body, check, name, source, words,
)

LISTS = {LEG + "UnorderedList", LEG + "OrderedList"}
MARKERS = SKIP - QUOTES
INTRO = re.compile(r"In (?:this|these) (?:Act|section|subsection|Part|Chapter|Schedule|paragraph|"
                   r"sub-paragraph|regulations?|rules?|article|Order|Code) ?[—–:]", re.I)
SEED = "In this section—"


def visible(text):
    return any(c.isalnum() for c in text)


def definition(n):
    return n.tag == LEG + "UnorderedList" and n.get("Class") == "Definition"


def neighbours(parent, i):
    """One run. A bridge counts only if it leads to another definition list."""
    run, bridges, pending = [], 0, 0
    while i + 1 < len(parent) and not (parent[i].tail or "").strip():
        i += 1
        n = parent[i]
        if n.tag in MARKERS and not "".join(n.itertext()).strip():
            pending += 1
        elif definition(n):
            run.append(n)
            bridges += pending
            pending = 0
        else:
            break
    return run, bridges


def local(n, target):
    """Do not cross a quotation, another numbered provision or another list."""
    for c in n:
        if target(c):
            yield c
        elif c.tag not in SKIP and c.tag not in LEVELS and c.tag not in LISTS and len(c):
            yield from local(c, target)


def terms(run):
    return [v for d in run for item in d.findall(LEG + "ListItem") for v in labels(item)]


def labels(item):
    for t in local(item, lambda n: n.tag == LEG + "Term"):
        if visible(label := words(t)):
            yield label


def matches(n, parent, i):
    """Evaluate membership once per anchor, even for lists spanning several items."""
    run, bridges = neighbours(parent, i)
    inside = any(True for _ in local(n, definition))
    flags = {"eligible"}
    if inside:
        flags.add("inside")
    if run:
        flags.add("outside")
    if inside and run:
        flags.add("both")
    if not inside and not run:
        return flags
    ordinary = parent.tag == LEG + f"P{int(name(n)[1:]) - 1}para"
    if run:
        for test, flag in ((bridges, "bridged"), (len(run) > 1, "multiple_lists"),
                           (not ordinary, "other_parent"), (not terms(run), "no_term")):
            if test:
                flags.add(flag)
    if (not ordinary or len(n) != 2 or n[0].tag != LEG + "Pnumber"
            or n[1].tag != n.tag + "para" or not len(n[1]) or n[1][0].tag != LEG + "Text"):
        return flags
    para = n[1]
    lead = words(para[0])
    if not INTRO.fullmatch(lead) or any(c.tag in QUOTES for c in para[0].iter()):
        return flags
    if len(para) == 1 and run and "no_term" not in flags:
        flags.add("intro_outside")
        if (n.tag == LEG + "P2" and lead == SEED and i + 2 == len(parent)
                and not bridges and run[0].get("Decoration") == "none"):
            flags.add("seed_shape")
    if terms(neighbours(para, 0)[0]):
        flags.add("intro_inside")
    return flags


def positions(parent, path=()):
    """Match the address study's one-based positions across P1–P7, including quotes."""
    path += (parent,)
    for i, n in enumerate(parent):
        if n.tag in LEVELS:
            yield n, i, path
        if len(n):
            yield from positions(n, path)


def excluded(n, path):
    if any(c.tag in QUOTES for c in path):
        return "embedded"
    if not n.get("id") or not n.get("DocumentURI", "").endswith("/" + DAY):
        return "unanchored"
    marks = n.findall(LEG + "Pnumber")
    check(len(marks) == 1, "Ambiguous number on " + n.get("id"))
    if not visible(words(marks[0])):
        return "no_visible_number"
    if not visible(body(n)):
        return "no_visible_body"
    return None


def linked_notes(root, run):
    """Find the source's own notes referenced from within these lists only."""
    refs = {e.get("CommentaryRef") for d in run for e in d.iter() if e.get("CommentaryRef")}
    refs.update(c.get("Ref") for d in run for c in d.iter(LEG + "CommentaryRef"))
    cited = [c for c in root.iter(LEG + "Commentary") if c.get("id") in refs]
    check(Counter(c.get("id") for c in cited) == Counter(refs), "Missing or ambiguous commentary")
    return [words(c) for c in cited]


def subsection_notes(p1, p2, notes):
    if not notes:
        return []
    section, mark = (words(n.find(LEG + "Pnumber")) for n in (p1, p2))
    start = re.compile(r"^(?:Words? in )?s\. " + re.escape(f"{section}({mark})"), re.I)
    return [s for s in notes if start.match(s)]


def challenge(n, i, path, flags, run, addresses, review):
    """Exploratory stress tests after the registered counts. No relabelling."""
    parent = path[-1]
    if addresses[n.get("DocumentURI")] == 1:
        review["unique_address"] += 1
    if "seed_shape" in flags:
        if path[-2].tag == LEG + "P1" and path[-2][-1] is parent:
            review["seed_final_in_p1"] += 1
        notes = linked_notes(path[0], run)
        if notes:
            review["seed_with_notes"] += 1
        if subsection_notes(path[-2], n, notes):
            review["seed_with_subsection_note"] += 1
        previous = "\n".join(body(c) for c in parent[:i] if c.tag == LEG + "P2").casefold()
        for item in run[0].findall(LEG + "ListItem"):
            if (re.search(r"\b(means?|includes?|ha(?:s|ve) the (?:same )?meaning)\b", body(item), re.I)
                    and any(re.search(r"(?<!\w)" + re.escape(t.casefold()) + r"(?!\w)", previous)
                            for t in labels(item))):
                review["seed_label_and_formula"] += 1
                break

    if "intro_outside" in flags:
        return "registered"
    if (len(n) == 2 and n[1].tag == n.tag + "para" and len(n[1]) == 1
            and n[1][0].tag == LEG + "Text" and body(n).endswith(("—", "–", ":"))):
        return "other_single_lead"
    if n.tag == LEG + "P2":
        return "other_p2"
    if any(definition(c) for c in parent[:i]):
        return "earlier_list"
    return "other_deeper"


def scan(root, key, counts, branches, levels, rows, review):
    addresses = Counter(n.get("DocumentURI") for n in root.iter() if n.tag in LEVELS)
    for pos, (n, i, path) in enumerate(positions(root), 1):
        if n.tag == LEG + "P1":
            continue
        counts["examined"] += 1
        if reason := excluded(n, path):
            counts[reason] += 1
            continue
        branch = name(path[1])
        check(branch in {"Primary", "Secondary", "Versions"}, "Unknown branch " + branch)
        flags = matches(n, path[-1], i)
        counts.update(flags)
        branches[branch].update(flags)
        levels[name(n)].update(flags)
        if "outside" in flags:
            run = neighbours(path[-1], i)[0]
            group = challenge(n, i, path, flags, run, addresses, review)
            review[group] += 1
            extent = next((a.get("RestrictExtent") for a in (n, *reversed(path))
                           if a.get("RestrictExtent")), "")
            rows.append([key, str(pos), n.get("id"), branch, extent, ",".join(sorted(flags)), group,
                         " ".join(body(n).split())[-90:], " | ".join(terms(run))[:90]])


def inventory():
    items = json.loads((DATA / "analysis.json").read_bytes())["summary"]
    files = {item["id"].replace("/", "-") + ".xml.gz": item for item in items}
    check(len(files) == len(items) == 61 and set(files) == {p.name for p in (DATA / "raw").glob("*.xml.gz")},
          "Expected the original 61 files")
    totals, instruments, affected, rows = Counter(), Counter(), {}, []
    branches, levels, review = defaultdict(Counter), defaultdict(Counter), Counter()
    for filename, item in sorted(files.items()):
        root = source(item, gzip.decompress((DATA / "raw" / filename).read_bytes()))
        counts, key = Counter(), item["id"]
        scan(root, key, counts, branches, levels, rows, review)
        totals.update(counts)
        instruments.update(counts.keys())
        if counts["outside"]:
            affected[key] = {k: counts[k] for k in ("eligible", "outside", "intro_outside",
                                                     "seed_shape", "intro_inside")}
    totals["outside_only"] = totals["outside"] - totals["both"]
    totals["inside_only"] = totals["inside"] - totals["both"]
    totals["neither"] = totals["eligible"] - totals["outside_only"] - totals["inside"]
    for field in ("both", "bridged", "other_parent", "multiple_lists", "no_term",
                  "unanchored", "no_visible_number", "no_visible_body"):
        totals.setdefault(field, 0)
    check(totals["examined"] == sum(totals[k] for k in ("eligible", "embedded", "unanchored",
          "no_visible_number", "no_visible_body")), "Exclusions do not reconcile")
    table = "\n".join("\t".join(row) for row in rows) + "\n"
    summary = {"edition": DAY, "files": len(files), "counts": totals, "files_with": instruments,
               "branches": branches, "levels": levels, "affected": affected, "exploratory": review,
               "outside_rows_sha256": sha256(table.encode()).hexdigest()}
    return summary, table


EVIDENCE = HERE / "evidence"
TRANSITION = HERE.parent / "sameday/transition/evidence"
WEB = SITE.replace("http:", "https:")
ATOM = "{http://www.w3.org/2005/Atom}"
DC = "{http://purl.org/dc/elements/1.1/}"
# Narrow filename, enclosing filename, enclosing path, last component.
PAIRS = [
    ("seed", "old", "ukpga/2003/44/section/261", "6"),
    ("shelf", "shelf-wide", "ukpga/2003/1/section/41", "2"),
    ("turnover", "turnover-wide", "ukpga/2003/1/section/60F", "2"),
    ("vehicles", "vehicles-wide", "ukpga/2003/1/section/115", "2"),
    ("weight", "weight-wide", "ukpga/1988/52/section/185/1", "c"),
    ("gb", "scope-wide", "ukpga/2003/1/section/669", "1"),
    ("ni", "scope-wide", "ukpga/2003/1/section/669", "2"),
]


def captured(directory, record, filename, url, status=200):
    observed = datetime.fromisoformat(record["observed"])
    check(record["url"] == url and record["http"] == status
          and observed.utcoffset() is not None
          and observed.astimezone(timezone.utc).date().isoformat() == "2026-12-13",
          "Wrong address, status or timestamp for " + filename)
    if not record.get("file"):
        check(status == 303 and record.get("failure") == "HTTP 303", "Missing response")
        return None
    check(record["file"] == filename + ".gz", "Different file for " + filename)
    data = gzip.decompress((directory / record["file"]).read_bytes())
    check(sha256(data).hexdigest() == record["sha256"], "Digest mismatch for " + filename)
    return ET.fromstring(data)


def target(root, uri):
    found = [(n, i, path[-1]) for n, i, path in positions(root) if n.get("DocumentURI") == uri]
    check(len(found) == 1, "Expected one numbered entry for " + uri)
    return found[0]


def projection(n):
    """Keep order, structure and attributes. Compare text across inline acronym wrappers."""
    text = words(n) if n.tag in (LEG + "Text", LEG + "Pnumber", LEG + "Term") else None
    return n.tag, n.attrib, text, [projection(c) for c in n if c.tag != LEG + "Acronym"]


def seed_html(ledger, old):
    full = WEB + "ukpga/2003/44/section/261/2022-06-27"
    thin = full.replace("/2022-", "/6/2022-")
    captured(EVIDENCE, ledger["seed.html"], "seed.html", thin, 303)
    redirect = json.loads((EVIDENCE / "redirect.json").read_bytes())
    notice = captured(EVIDENCE, redirect, "redirect.html", thin, 303)
    dest = full + "#section-261-6"
    links = [(a.get("href"), words(a)) for a in notice.iter(XHTML + "a")]
    check(redirect["location"] == dest and links == [("/" + dest.removeprefix(WEB), dest)],
          "Redirect target differs")
    page = captured(EVIDENCE, ledger["wide.html"], "wide.html", full)
    snippet, = page.findall(".//*[@id='viewLegSnippet']")
    index, = [i for i, c in enumerate(snippet) if c.find(".//*[@id='section-261-6']") is not None]
    following = snippet[index + 1]
    check(words(snippet[index]) == "(6)" + SEED and following.tag == XHTML + "ul",
          "Check the position of the rendered list")
    xml = [[t.get("id"), words(t)] for t in old.iter(LEG + "Term")]
    html = [[t.get("id"), words(t)] for t in following.iter() if t.get("class") == "LegTerm"]
    check(xml == html and len(xml) == 4 and xml[1][0] == xml[2][0]
          and [t[1] for t in xml[1:]] == ["outstanding custodial period",
          "requisite custodial period", "sentence expiry date"], "Different seed labels")
    return {"location": dest, "status_observations": [303, 303], "terms_in_list": xml}


def compare_pairs():
    ledger = json.loads((EVIDENCE / "manifest.json").read_bytes())
    old = json.loads((TRANSITION / "manifest.json").read_bytes())["old.xml"]
    docs, pairs, archives = {}, {}, {}
    for narrow, enclosing, path, suffix in PAIRS:
        day = "2022-06-27" if narrow == "seed" else DAY
        key = path.split("/section/")[0]
        wide = SITE + path + "/" + day
        thin = SITE + path + "/" + suffix + "/" + day
        for label, uri in [(narrow, thin), (enclosing, wide)]:
            if label in docs:
                continue
            filename = label + ".xml"
            folder, record = (TRANSITION, old) if label == "old" else (EVIDENCE, ledger[filename])
            root = captured(folder, record, filename, uri.replace(SITE, WEB) + "/data.xml")
            links = [a.get("href") for a in root.iter(ATOM + "link") if a.get("rel") == "self"]
            check(root.tag == LEG + "Legislation" and root.get("DocumentURI") == SITE + key + "/" + day
                  and [n.text for n in root.iter(DC + "identifier")] == [uri]
                  and links == [uri + "/data.xml"], "Mismatched XML locator for " + label)
            docs[label] = root

        full = target(docs[enclosing], wide)[0]
        if day == DAY:
            if key not in archives:
                filename = key.replace("/", "-") + ".xml.gz"
                archives[key] = ET.fromstring(gzip.decompress((DATA / "raw" / filename).read_bytes()))
            baseline = target(archives[key], wide)[0]
            check(projection(baseline) == projection(full), "Changed enclosing passage " + wide)
        requested = target(docs[narrow], thin)[0]
        original, i, parent = target(full, thin)
        check(projection(requested) == projection(original), "Changed numbered passage " + thin)
        run = neighbours(parent, i)[0]
        narrow_lists = [n for n in docs[narrow].iter() if definition(n)]
        flags = matches(original, parent, i)
        if narrow == "seed":
            check("seed_shape" in flags, "Historical control failed")
        section, = docs[narrow].iter(LEG + "P1")
        pairs[narrow] = {
            "id": requested.get("id"), "enclosing_capture": enclosing, "classification": sorted(flags),
            "narrow_p1_text": body(section), "narrow_lists": len(narrow_lists),
            "narrow_labels": terms(narrow_lists), "following_labels_in_context": terms(run),
            "next": [a.get("href") for a in docs[narrow].iter(ATOM + "link") if a.get("rel") == "next"],
        }
        if narrow in ("seed", "gb", "ni"):
            notes = linked_notes(docs[enclosing], run)
            specific = subsection_notes(full, original, notes)
            check(notes == specific and notes, "Check the list's linked subsection notes")
            pairs[narrow]["notes_naming_subsection"] = len(specific)
    check(set(ledger) == {"seed.html", "wide.html"} | {k + ".xml" for k in docs if k != "old"},
          "Unexamined observations")
    return {"pairs": pairs, "html": seed_html(ledger, docs["old"]),
            "scope": scope_check(docs["scope-wide"], archives["ukpga/2003/1"])}


def scope_check(root, archive):
    """Two meanings under one term id. Keep the list order and introductory wording."""
    uri = SITE + "ukpga/2003/1/section/669/" + DAY
    section = target(root, uri)[0]
    archived = target(archive, uri)[0]
    items = [d.findall(LEG + "ListItem") for d in section.iter() if definition(d)]
    labels = [(t.get("id"), words(t)) for group in items for t in group[0].iter(LEG + "Term")]
    check(labels == [("term-applicable-amount", "applicable amount")] * 2, "Term identity changed")
    notes = [words(group[0]) for group in items]
    formulas = [words(group[1]).removeprefix("“couple” ") for group in items]
    data = json.loads((DATA / "definitions.json").read_bytes())
    pins = [variant["formula"] for row in data["sharedTerms"] if row["term"] == "couple"
            for variant in row["variants"] for o in variant["occurrences"]
            if o["instrument"] == "ukpga/2003/1" and o["pin"] == uri.replace(SITE, WEB)]
    check(len(pins) == 2 and sorted(formulas) == sorted(pins), "Section-level pins differ")
    return {"term_id": labels[0][0], "first_items": notes, "couple_at_section_pin": formulas,
            "whole_act_acronyms_in_section": [words(c) for c in archived.iter(LEG + "Acronym")],
            "section_acronyms": [words(c) for c in section.iter(LEG + "Acronym")]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="replace results.json and locations.tsv after review")
    parser.add_argument("--list", action="store_true", help="show outside matches as tab-separated rows")
    args = parser.parse_args()
    digest, file = (HERE / "before.sha256").read_text().split()
    check(file == "protocol.md" and sha256((HERE / file).read_bytes()).hexdigest() == digest,
          "Protocol differs from local registration")
    result, table = inventory()
    result["requests"] = compare_pairs()
    saved = HERE / "results.json"
    locations = HERE / "locations.tsv"
    rows = "instrument\tposition\tid\tbranch\tnearest_extent\tflags\tgroup\tending\tlabels\n" + table
    data = (json.dumps(result, indent=2, ensure_ascii=False, sort_keys=True) + "\n").encode()
    if args.write:
        saved.write_bytes(data)
        locations.write_bytes(rows.encode())
    else:
        check(saved.read_bytes() == data, "Results differ from saved comparison")
        check(locations.read_bytes() == rows.encode(), "Changed list locations")
    if args.list:
        print(rows, end="")
    else:
        print(json.dumps(result["counts"], sort_keys=True))


if __name__ == "__main__":
    main()
