"""Replay the 50 readings against the frozen CLML. No network or project imports."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[4] / "data"
DAY = "2025-01-01"
SITE = "https://www.legislation.gov.uk/"
L = "{http://www.legislation.gov.uk/namespaces/legislation}"
NUMBERED = {L + "P" + str(n) for n in range(1, 8)}
EXCLUDED = {L + k for k in ("BlockAmendment", "BlockExtract", "Commentaries", "Versions",
                             "Metadata", "ExplanatoryNotes", "Footnotes")}
CSV = DATA / "instruments.csv"
RECORD = HERE / "evidence.json"
EXTRA = {
    "schedule-7A-paragraph-12": ("ListItem", "“offsite habitat” means habitat which is not onsite habitat.",
                                 "12.2.2024", "135(d)"),
    "schedule-7A-paragraph-14": ("P2", "Section 327ZA applies to the power conferred by sub-paragraph (3) "
                                 "as if a biodiversity gain plan were an “associated document” within the "
                                 "meaning of that section.", "25.4.2024", "124(3)"),
}


def require(ok, why):
    if not ok:
        raise ValueError(why)


def digest(raw):
    return sha256(raw).hexdigest()


def serial(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode()


def words(node):
    return " ".join("".join(node.itertext()).split()) if node is not None else ""


def number(node):
    return words(node.find(L + "Pnumber")) if node is not None else ""


def one(nodes, what):
    found = list(nodes)
    require(len(found) == 1, f"Expected one {what}, found {len(found)}")
    return found[0]


def catalogue():
    with CSV.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    catalog = {r["id"]: r for r in rows}
    require(len(rows) == len(catalog) == 61, "Incomplete catalogue")
    return catalog


def archive(row):
    name = row["id"]
    url = SITE + name + "/" + DAY
    raw = gzip.decompress((DATA / "raw" / (name.replace("/", "-") + ".xml.gz")).read_bytes())
    require(row["sha256"] == digest(raw), "Archive digest " + name)
    root = ET.fromstring(raw)
    require(row["source"] == url + "/data.xml" and
            root.get("DocumentURI", "").replace("http:", "https:") == url, "Edition " + name)
    return root


def body(root):
    return one((x for x in root if x.tag in {L + "Primary", L + "Secondary"}), "body")


class Book:
    def __init__(self, root):
        self.root = root
        self.parents = {c: p for p in root.iter() for c in p}
        self.ids = defaultdict(list)
        for n in root.iter():
            if n.get("id"):
                self.ids[n.get("id")].append(n)
        self.links = list(body(root).iter(L + "InternalLink"))

    def at(self, key):
        return one(self.ids.get(key, ()), "id " + key)

    def chain(self, node):
        while node in self.parents:
            node = self.parents[node]
            yield node

    def nearest(self, node, tag):
        return next((p for p in self.chain(node) if p.tag == L + tag), None)

    def run(self, link):
        return words(self.nearest(link, "Text"))

    def quotation(self, link):
        block = self.nearest(link, "BlockAmendment")
        if block is None:
            return None, ""
        for p in self.chain(link):
            if p is block:
                break
            if p.tag == L + "P1":
                return block, number(p)
        return block, ""

    def address(self, node, block=None):
        """Read printed numbers from the node outwards, stopping at the quotation boundary."""
        numbers = []
        schedule = ""
        for p in (node, *self.chain(node)):
            if p is block or p.tag == L + "Primary":
                require(block is None or p is block, "Different quotation")
                break
            require(p.tag not in EXCLUDED, "Quoted or editorial provision")
            if p.tag in NUMBERED:
                require(number(p), "Unnumbered provision")
                numbers.insert(0, number(p))
            if p.tag == L + "Schedule":
                title = words(p.find(L + "Number"))
                require(re.fullmatch(r"SCHEDULE [0-9]+[A-Z]*", title), "Schedule number " + title)
                schedule = title.split()[-1]
        else:
            raise ValueError("Outside primary text")
        require(numbers, "No printed number")
        return ("schedule-" + schedule + "-paragraph-" if schedule else "section-") + "-".join(numbers)

    def received(self, path):
        base = re.fullmatch(r"(section-\w+|schedule-\w+-paragraph-\w+)(?:-\w+)*", path)
        require(base, "Invalid printed destination " + path)
        unit = self.at(base.group(1))
        require(unit.tag == L + "P1", "Unexpected provision")
        return one((p for p in unit.iter() if p.tag in NUMBERED and self.address(p) == path), path)


def census(catalog):
    """Recompute the joint test, including the whole search frame, before reading the casebook."""
    owners = {}
    missing = []
    total = 0
    for name, record in catalog.items():
        root = archive(record)
        ids = {x.get("id") for x in root.iter() if x.get("id")}
        for key in ids:
            owners[key] = None if key in owners else name
        links = list(body(root).iter(L + "InternalLink"))
        total += len(links)
        bare = [(i, a) for i, a in enumerate(links, 1)
                if a.get("Ref") not in ids and not (a.get("URI") or a.get("IdURI"))]
        if bare:
            parents = {c: p for p in root.iter() for c in p}
            for i, link in bare:
                p = link
                run = unit = None
                while p in parents:
                    p = parents[p]
                    if p.tag == L + "Text" and run is None:
                        run = p
                    if p.tag == L + "P1":
                        unit = p
                        break
                missing.append((name, i, link.get("Ref"), words(link), words(run), number(unit)))
            del parents
    grouped = defaultdict(list)
    for row in missing:
        if host := owners.get(row[2]):
            grouped[host].append(row)
    del owners
    selected = {}
    counts = Counter()
    for host, rows in grouped.items():
        act = Book(archive(catalog[host]))
        quotes = defaultdict(list)
        for link in act.root.iter(L + "InternalLink"):
            quote, no = act.quotation(link)
            if quote is not None and (run := act.run(link)):
                quotes[link.get("Ref"), words(link), run].append((quote, no))
        for name, i, ref, label, run, no in rows:
            candidate = act.at(ref)
            leaf = number(candidate)
            if not leaf or leaf != re.sub(r"^\(([^()]+)\)$", r"\1", label):
                continue
            counts["number_matches"] += 1
            matches = quotes.get((ref, label, run), ())
            counts["also_quoted"] += bool(matches)
            block = act.nearest(candidate, "BlockAmendment")
            together = sum(b is block and owner == no and bool(owner) for b, owner in matches)
            if together:
                selected[name, i] = (host, ref, label, len(matches), together)
    summary = dict(instruments=len(catalog), links=total, bare_unique_elsewhere=sum(map(len, grouped.values())),
                   **counts, joint=len(selected))
    return summary, selected


def reconcile(selected, groups, parent):
    prior = {(r["source"], r["ordinal"]): (r["host"], r["ref"], r["label"], r["quotations"], r["both"])
             for r in parent if r["agrees"] and r["both"] > 0}
    keys = [(g["receiving_act"], x["ordinal"]) for g in groups.values() for x in g["readings"]]
    require(len(parent) == 191 and len(prior) == sum(r["agrees"] and r["both"] > 0 for r in parent)
            and selected == prior, "Parent selection differs")
    require(len(keys) == len(set(keys)) == len(selected) == 50 and set(keys) == selected.keys(),
            "Casebook coverage")


def projection(node, omit=None):
    """Keep nested list and provision structure, flatten only inside a Text or Pnumber."""
    tag = node.tag.removeprefix(L)
    if tag in ("Text", "Pnumber"):
        return [tag, words(node)]
    require(not (node.text or "").strip() and all(not (c.tail or "").strip() for c in node),
            "Unaccounted text in " + tag)
    attrs = {k: node.get(k) for k in ("Class", "Type", "Decoration", "Start") if k in node.attrib}
    return [tag, attrs, [projection(c, omit) for c in node if c is not omit]]


def compare(act, received, quoted):
    key = received.get("id")
    a, b = projection(received), projection(quoted)
    result = dict(received_sha256=digest(serial(a)), insertion_sha256=digest(serial(b)))
    if key not in EXTRA:
        require(a == b, "Changed wording or nesting at " + key)
        return result
    kind, addition, day, section = EXTRA[key]
    extra = one((z for z in received.iter(L + kind)
                 if [words(v) for v in z.iter(L + "Text")] == [addition]), "added words at " + key)
    require(projection(received, extra) == b, "Other change at " + key)
    notes = {z.get("CommentaryRef") for z in extra.iter(L + "Addition") if z.get("CommentaryRef")}
    note = one((words(act.at(n)) for n in notes if "Levelling-up and Regeneration Act 2023" in words(act.at(n))),
               "later amendment note")
    require(day in note and section in note, "Amendment date or authority at " + key)
    result.update(added=addition, note=note)
    return result


def date_mark(book, node):
    path = (node, *book.chain(node))
    require(not any(z.get("AltVersionRefs") or z.get("Status") for z in path), "Review version")
    tagged = next(z for z in path if z.get("RestrictStartDate") or z.get("RestrictEndDate"))
    start, end = tagged.get("RestrictStartDate"), tagged.get("RestrictEndDate")
    require((not start or start <= DAY) and (not end or DAY < end), "Date outside edition")
    return dict(element=tagged.tag.removeprefix(L), start=start, end=end,
                extent=next(v.get("RestrictExtent") for v in path if v.get("RestrictExtent")))


def provenance(book, node, instruction):
    """Does the editorial annotation on this number cite the exact amending instruction?"""
    ref = instruction.get("IdURI")
    require(ref, "Missing instruction URI")
    notes = {z.get("CommentaryRef") for z in node.find(L + "Pnumber").iter(L + "Addition")}
    return one((key for key in notes if any(x.get("URI") == ref
                for x in book.at(key).iter(L + "CitationSubRef"))), "amendment note citing " + ref)


def qualifications(home, rows):
    """Preserve non-textual modifications flagged on a number along either path."""
    markers = {}
    for r in rows:
        for key in (r["link_at"], r["received_id"]):
            node = home.at(key)
            for p in (node, *home.chain(node)):
                for num in [*p.findall(L + "Pnumber"), *p.findall(L + "Number")]:
                    for ref in num.iter(L + "CommentaryRef"):
                        note = home.at(ref.get("Ref"))
                        if note.get("Type") == "C":
                            markers[ref.get("Ref")] = dict(at=p.get("id"), note=words(note))
    return markers


def trace(home, donor, group, case, selected):
    i = case["ordinal"]
    host, ref, label, quotes, both = selected[group["receiving_act"], i]
    require(host == group["amending_act"] and both == 1, "Different or ambiguous insertion")
    link = home.links[i - 1]
    candidate = donor.at(ref)
    block = donor.nearest(candidate, "BlockAmendment")
    require(block is not None and link.get("Ref") == ref and words(link) == label, "Wrong occurrence")
    instruction = next(z for z in donor.chain(block) if z.get("id"))
    require(instruction.get("id") == group["instruction"], "Wrong amending provision")
    source_path = home.address(link)
    run = home.run(link)
    quote = one((x for x in block.iter(L + "InternalLink") if x.get("Ref") == ref and words(x) == label
                 and donor.run(x) == run and donor.address(x, block) == source_path), "quoted source")
    unit = home.nearest(link, "P1")
    q_unit = donor.nearest(quote, "P1")
    require(unit.get("id") == home.address(unit), "Source unit")
    source_result = compare(home, unit, q_unit)
    wanted = case["numbered_destination"]
    printed = donor.address(candidate, block)
    require(wanted == printed, f"Printed path {wanted} differs from candidate {printed}")
    target = home.received(wanted)
    require(target.tag == candidate.tag, "Different depth")
    note = provenance(home, unit, instruction)
    require(note == provenance(home, target, instruction), "Source and target amendment notes differ")
    require(target.get("IdURI") == "http://www.legislation.gov.uk/id/" + group["receiving_act"] + "/"
            + target.get("id").replace("-", "/"), "Revised identity")
    phrase = case["common_words"]
    require(phrase and phrase in words(candidate) and phrase in words(target), "Target words")
    require(case["reading"].strip() and case["role"].strip(), "Missing interpretation")
    return dict(ordinal=i, link_at=next(z.get("id") for z in home.chain(link) if z.get("id")),
                label=label, run=run, ref=ref, matching_quotations=quotes,
                candidate_numbering=printed, received_id=target.get("id"),
                source_unit=unit.get("id"), source_unit_matches="added" not in source_result,
                note_id=note, target=compare(home, target, candidate), received_mark=date_mark(home, target),
                insertion_mark=date_mark(donor, candidate))


def replay():
    catalog = catalogue()
    summary, selected = census(catalog)
    groups = json.loads((HERE / "readings.json").read_bytes())
    parent = json.loads((HERE.parent / "results.json").read_bytes())["census"]["unique_tests"]["readings"]
    reconcile(selected, groups, parent)
    evidence, instructions = {}, {}
    home = donor = previous = None
    for name, group in groups.items():
        pair = group["receiving_act"], group["amending_act"]
        if previous != pair:
            home, donor = (Book(archive(catalog[act])) for act in pair)
            previous = pair
        require(group["scope"].strip(), "Missing scope")
        for kind, act in (("received", home), ("amending", donor)):
            for anchor, phrase in group["checks"][kind].items():
                require(phrase and phrase in words(act.at(anchor)), "Context at " + anchor)
        evidence[name] = [trace(home, donor, group, case, selected) for case in group["readings"]]
        note = one({r["note_id"] for r in evidence[name]}, "shared note")
        instructions[name] = dict(receiving_act=pair[0], amending_act=pair[1],
                                  instruction=group["instruction"], note_id=note, note=words(home.at(note)),
                                  modifications=qualifications(home, evidence[name]))
    rows = [x for group in evidence.values() for x in group]
    summary.update(receiving_acts=len({a for a, _ in selected}), insertions=len(evidence),
                   source_units=len({r["source_unit"] for r in rows}),
                   candidate_ids=len({r["ref"] for r in rows}),
                   received_targets=len({r["received_id"] for r in rows}),
                   same_target=sum("added" not in r["target"] for r in rows),
                   same_source_unit=sum(r["source_unit_matches"] for r in rows),
                   different_xml_suffix=sum(r["candidate_numbering"] != r["received_id"] for r in rows))
    return dict(edition=DAY, catalogue_sha256=digest(CSV.read_bytes()),
                readings_sha256=digest((HERE / "readings.json").read_bytes()),
                totals=summary, instructions=instructions, comparisons=evidence)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true", help="write the computed evidence after all checks")
    options = parser.parse_args()
    report = replay()
    if options.record:
        RECORD.write_bytes(serial(report))
    require(RECORD.read_bytes() == serial(report), "Evidence differs")
    print(json.dumps(report["totals"], ensure_ascii=False))
