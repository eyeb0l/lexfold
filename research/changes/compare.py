"""Compare paired, dated legislative texts offline. No inference of legal effect."""

from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date as Date, datetime
from difflib import SequenceMatcher
from hashlib import sha256
import argparse
import gzip
import json
import re
from pathlib import Path
from xml.etree import ElementTree as ET

from collect import DATES, HERE, HOST, LEG, sample

XHTML = "{http://www.w3.org/1999/xhtml}"
DC = "{http://purl.org/dc/elements/1.1/}"
DCT = "{http://purl.org/dc/terms/}"
UKM = "{http://www.legislation.gov.uk/namespaces/metadata}"
CELLS = {XHTML + "td", XHTML + "th"}
EVIDENCE = HERE / "evidence"
SERIES = ("changed", "same", "unresolved")
# A site of amendment is a narrower concept than a legal authority cited in support.
# TX-D1 would revoke three original-only instruments outside the paired-URL frame.
AMENDMENTS = {
    "HOU-D1": ["ukpga/2004/34/section/213", "ukpga/2019/4/schedule/2/paragraph/7"],
    "PLN-D1": ["ukpga/1990/9/section/8"],
    "CJ-D1": ["uksi/1998/3132/rule/6.26"],
    "DR-CON-01": ["ukpga/2015/15/section/22"],
    "DR-INF-01": ["uksi/2004/3391/regulation/11"],
    "DR-SENT-01": ["ukpga/2020/17/section/2"],
    "TX-D1": [],
}


class Incomparable(Exception):
    """Keep this locator in the denominator but make no comparison."""


def normalise(value):
    return " ".join(value.split())


def same_url(value, path):
    return value.replace("http://", "https://", 1) == HOST + path


def read_evidence(directory, key, receipt):
    """Damaged files are release failures, distinct from unavailable public sources."""
    if receipt["url"] != HOST + key + "/data.xml":
        raise ValueError(f"Manifest URL mismatch for {key}")
    for old in receipt.get("previous", []):
        if (not old.get("failure") or old["url"] != receipt["url"]
                or datetime.fromisoformat(old["observed"]) >= datetime.fromisoformat(receipt["observed"])):
            raise ValueError(f"Inconsistent request history for {key}")
    if not datetime.fromisoformat(receipt["observed"]).tzinfo:
        raise ValueError(f"Missing time zone for {key}")
    if receipt.get("failure"):
        if "file" in receipt or "sha256" in receipt:
            raise ValueError(f"Contradictory receipt for {key}")
        raise Incomparable(receipt["failure"])
    name = key.replace("/", "-") + ".xml.gz"
    if receipt["http"] != 200 or receipt["file"] != name:
        raise ValueError(f"Unexpected receipt for {key}")
    raw = gzip.decompress((directory / name).read_bytes())
    if sha256(raw).hexdigest() != receipt["sha256"]:
        raise ValueError(f"Digest mismatch for {key}")
    return ET.fromstring(raw)


def citation(key):
    chunks = key.split("/")[3:]
    return ", ".join(
        kind.capitalize() + " " + number if i == 0 else kind + " " + number
        for i, (kind, number) in enumerate(zip(chunks[::2], chunks[1::2], strict=True))
    )


def ancestry(node, parents):
    while node is not None:
        yield node
        node = parents.get(node)


def targets(root, key, date):
    """Match absolute identities. Accept concurrent branches only when explicitly linked."""
    instrument = "/".join(key.split("/")[:3])
    if (root.tag != LEG + "Legislation" or not same_url(root.get("IdURI", ""), "id/" + instrument)
            or not same_url(root.get("DocumentURI", ""), instrument + "/" + date)):
        raise Incomparable("The XML does not identify the requested instrument and date.")
    meta = root.find(UKM + "Metadata")
    if (meta is None or not same_url(meta.findtext(DC + "identifier", ""), key + "/" + date)
            or meta.findtext(DC + "language", "en") != "en"):
        raise Incomparable("The document metadata does not confirm the dated English locator.")
    # dct:valid can predate the requested day, even when the document URI is exact.
    try:
        if Date.fromisoformat(meta.findtext(DCT + "valid", "")) > Date.fromisoformat(date):
            raise Incomparable("The source version starts after the requested date.")
    except ValueError as error:
        raise Incomparable("The version date is absent or invalid.") from error
    tag = LEG + ("Schedule" if key.count("/") == 4 and "/schedule/" in key else "P1")
    parents = {child: node for node in root.iter() for child in node}
    found = [n for n in root.iter(tag) if same_url(n.get("IdURI", ""), "id/" + key)]
    if not found:
        raise Incomparable("No exact match for the requested provision identifier in the XML.")
    branches, refs, variants = {}, [], []
    for node in found:
        path = list(ancestry(node, parents))
        if any(n.tag in (LEG + "BlockAmendment", LEG + "BlockExtract") for n in path):
            raise Incomparable("A matching identifier occurs inside quoted material.")
        for part in [*path, *node.iter()]:
            if part.get("Status") in ("Prospective", "NotYetInForce"):
                raise Incomparable("The target is marked as prospective.")
            if part.get("Status") == "Repealed":
                raise Incomparable("The publisher marks the target as repealed. Check the savings.")
            if part.get("RestrictStartDate", "") > date:
                raise Incomparable(
                    f"The returned text starts on {part.get('RestrictStartDate')}, after this date."
                )
            if part.get("RestrictEndDate", "9999") < date or part.get("Match") == "false":
                raise Incomparable("The publisher marks this text as outside the requested version.")
        parent = next((n for n in path if n.get("Concurrent") == "true"), None)
        holder = next((n for n in path if n.tag == LEG + "Version"), None)
        refs.extend(ref for n in path for ref in n.get("AltVersionRefs", "").split())
        if holder is not None:
            variants.append(holder.get("id"))
        extent = parent.get("RestrictExtent") if parent is not None else ""
        if (not extent and (holder is not None or len(found) != 1)) or extent in branches:
            raise Incomparable("Multiple target versions without distinct extent labels.")
        if holder is not None and holder.get("Description") != extent:
            raise Incomparable("The alternate text and its extent label disagree.")
        uri = node.get("DocumentURI", "").replace("http://", "https://", 1)
        suffix = uri.removeprefix(HOST + key + "/")
        if suffix == uri or (suffix != date and not (
            extent and re.fullmatch(r"[a-z+]+/" + date, suffix)
        )):
            raise Incomparable("The provision URI does not match the requested date.")
        for inner in node.iter():
            if inner is not node and inner.get("AltVersionRefs"):
                raise Incomparable("The provision has a nested alternative version.")
            if inner.tag in {LEG + "IncludedDocument", LEG + "Formula", LEG + "Image"}:
                raise Incomparable("A non-textual element requires separate inspection.")
        branches[extent] = node
    if (None in variants or len(variants) != len(set(variants))
            or sorted(refs) != sorted(variants) or len(found) != len(variants) + 1):
        raise Incomparable("Linked territorial versions could not all be matched.")
    return branches


def words(node, apply, region=None):
    """Project retained deletions without erasing text that survives in another region."""
    if apply:
        extent = node.get("Extent")
        within = region is None or not extent or region in extent.split("+")
        if node.tag == LEG + "Repeal" and node.get("RetainText") == "true" and within:
            return ""
        if node.tag in {LEG + "Addition", LEG + "Substitution"} and not within:
            return ""
    if node.tag in {LEG + "FootnoteRef", LEG + "CommentaryRef"}:
        return ""
    return (node.text or "") + "".join(
        words(child, apply, region) + (child.tail or "") for child in node
    )


def projections(root, node, extent):
    """If a retained repeal is geographically limited, compare its inside and outside."""
    if not any(n.get("Extent") for n in node.iter(LEG + "Repeal")):
        return [(extent, None)]
    parents = {child: item for item in root.iter() for child in item}
    scope = next((item.get("RestrictExtent") for item in ancestry(node, parents)
                  if item.get("RestrictExtent")), "")
    places = scope.split("+")
    if not set(places) <= {"E", "W", "S", "N.I."}:
        raise Incomparable("The extent of a retained repeal cannot be partitioned.")
    scopes = {item.get("Extent") for item in node.iter() if item.get("Extent")}
    scopes |= {item.get("RestrictExtent") for item in node.iter() if item.get("RestrictExtent")}
    if not all(set(value.split("+")) <= set(places) for value in scopes):
        raise Incomparable("Conflicting extent labels on a retained repeal.")
    groups = defaultdict(list)
    for place in places:
        key = tuple(place in value.split("+") for value in sorted(scopes))
        groups[key].append(place)
    return [("+".join(group), group[0]) for group in groups.values()]


@dataclass(frozen=True)
class Block:
    extent: str
    anchor: str
    label: str
    cell: str
    text: str


def blocks(node, label, extent, *, apply=True, region=None):
    """Collect Text blocks or entire cells, once, under their nearest numbered owner."""
    def visit(part, owner, caption):
        if part.tag in (LEG + "Footnotes", LEG + "Footnote", LEG + "Commentaries"):
            return
        if region and part.get("RestrictExtent") and region not in part.get("RestrictExtent").split("+"):
            return
        if re.fullmatch(r"P[1-9]", part.tag.removeprefix(LEG)) and part.get("IdURI"):
            owner = part.get("id")
            if not owner:
                raise Incomparable("An addressable paragraph has no XML identifier.")
            number = part.find(LEG + "Pnumber")
            if number is not None and part is not node:
                signed = normalise(words(number, apply, region))
                if part.tag == LEG + "P1":
                    caption += ", paragraph " + signed
                else:
                    caption += "(" + signed + ")"
            # CLML omits the (5) parent in this branch. The enacted amendment
            # expressly calls this (5)(h). Keep the XML id in the evidence.
            if (owner, caption, extent) == ("section-133-h", "Section 133(h)", "E+W+N.I."):
                caption = "Section 133(5)(h)"
        if part.tag in CELLS:
            # Whole cell, including nested Text elements. Never count them twice.
            text = normalise(words(part, apply, region))
            if text:
                yield Block(extent, owner, caption, coordinates[part], text)
            return
        if part.tag == LEG + "Text":
            text = normalise(words(part, apply, region))
            if text:
                yield Block(extent, owner, caption, "", text)
            return
        for child in part:
            yield from visit(child, owner, caption)

    coordinates = {}
    tables = list(node.iter(XHTML + "table"))
    for i, table in enumerate(tables, 1):
        prefix = f"table {i}, " if len(tables) > 1 else ""
        for j, row in enumerate(table.iter(XHTML + "tr"), 1):
            for k, cell in enumerate((c for c in row if c.tag in CELLS), 1):
                coordinates[cell] = f"{prefix}row {j}, cell {k}"
    return list(visit(node, node.get("id"), label))


def inspect(root, key, date):
    branches = targets(root, key, date)
    main, plain, unscoped, extents = [], [], [], []
    commentary_ids = set()
    retained = 0
    for extent, node in sorted(branches.items()):
        label = citation(key)
        kept = sum(1 for n in node.iter(LEG + "Repeal") if n.get("RetainText") == "true")
        retained += kept
        for inner in node.iter():
            ref = inner.get("Ref") if inner.tag == LEG + "CommentaryRef" else inner.get("CommentaryRef")
            if ref:
                commentary_ids.add(ref)
        body = []
        for group, region in projections(root, node, extent):
            if group in extents:
                raise Incomparable("Overlapping CLML versions or territorial projections.")
            extents.append(group)
            body.extend(blocks(node, label, group, region=region))
        printed = blocks(node, label, extent, apply=False)
        if not printed or (not body and not kept):
            raise Incomparable("No comparable body text was extracted.")
        main.extend(body)
        plain.extend(printed)
        unscoped.extend(blocks(node, label, extent))
    # A cross-check, never an input to the wording comparison. A single
    # commentary can contain many cross-references, only some marked Operative.
    sources = {entry.get("URI").replace("http://", "https://", 1)
               for comment in root.iter(LEG + "Commentary")
               if comment.get("Type") == "F" and comment.get("id") in commentary_ids
               for entry in comment.iter() if entry.get("Operative") == "true" and entry.get("URI")}
    return {
        "main": main, "all_text": plain, "without_cells": [b for b in main if not b.cell],
        "ignore_extent": unscoped, "retained": retained, "extents": sorted(extents),
        "operative": sources,
    }


def stream(entries):
    return [(b.extent, b.text) for b in entries]


def grouped(entries):
    result = defaultdict(list)
    for block in entries:
        result[(block.extent, block.label, block.cell)].append(block)
    return result


def differences(first, second):
    """Match printed provision numbers, then report runs of changed Text blocks."""
    old, new = grouped(first), grouped(second)
    segments = []
    for key in dict.fromkeys([*old, *new]):
        left = old.get(key, [])
        right = new.get(key, [])
        extent, label, cell = key
        match = SequenceMatcher(None, stream(left), stream(right), autojunk=False)
        for operation, i, j, m, n in match.get_opcodes():
            if operation == "equal":
                continue
            previous, current = left[i:j], right[m:n]
            left_ids = list(dict.fromkeys(b.anchor for b in previous))
            right_ids = list(dict.fromkeys(b.anchor for b in current))
            segments.append({
                "anchor": (right_ids or left_ids)[0],
                "label": label + (", " + cell if cell else "") + (" · " + extent if extent else ""),
                "before": "\n".join(b.text for b in previous) or None,
                "after": "\n".join(b.text for b in current) or None,
                "before_ids": left_ids, "after_ids": right_ids,
                "before_blocks": [i + 1, j] if previous else None,
                "after_blocks": [m + 1, n] if current else None,
            })
    return segments


def compare(directory, manifest, key, owners):
    if len(owners["drafts"]) > 1:
        raise ValueError("Review the multi-draft presentation and denominator")
    row = {
        "id": key.replace("/", "-"), "draft": next(iter(owners["drafts"]), None),
        "dossiers": owners["dossiers"], "areas": owners["areas"],
        "title": "/".join(key.split("/")[:3]), "provision": citation(key),
        "before_url": HOST + key + "/" + DATES[0], "after_url": HOST + key + "/" + DATES[1],
        "status": "unresolved", "segments": [],
    }
    views, errors = [], []
    for date in DATES:
        locator = key + "/" + date
        try:
            root = read_evidence(directory, locator, manifest[locator])
            title = root.findtext(".//" + DC + "title")
            if title:
                row["title"] = normalise(title)
            views.append(inspect(root, key, date))
        except Incomparable as error:
            errors.append(f"{date}: {error}")
    if errors:
        return {**row, "reason": " ".join(errors)}
    left, right = views
    if left["extents"] != right["extents"]:
        return {**row, "reason": "The two dates do not have matching territorial versions."}
    differential = {mode: stream(left[mode]) != stream(right[mode])
                    for mode in ("main", "all_text", "without_cells", "ignore_extent")}
    segments = differences(left["main"], right["main"])
    if bool(segments) != differential["main"]:
        return {**row, "reason": "The order or paragraph alignment needs individual review."}
    row.update({
        "status": "changed" if segments else "same", "segments": segments,
        "reason": ("The compared wording differs." if segments else
                   "The compared wording matches at both dates."),
        "variants": [x for x in left["extents"] if x],
        "retained": [view["retained"] for view in views],
        "sensitivity": differential,
        "new_operative_links": sorted(right["operative"] - left["operative"]),
    })
    return row


def summary(rows):
    counts = Counter(r["status"] for r in rows)
    return {"total": len(rows), **{key: counts[key] for key in SERIES}}


def analyse(directory, *, editorial=True):
    owners = sample()
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    expected = {f"{key}/{date}" for key in owners for date in DATES}
    if set(manifest) != expected:
        raise ValueError(f"Capture set and sample differ: {sorted(expected ^ set(manifest))}")
    files = {r["file"] for r in manifest.values() if "file" in r}
    if files != {file.name for file in directory.glob("*.xml.gz")}:
        raise ValueError("Missing or orphaned CLML files")
    rows = [compare(directory, manifest, key, uses) for key, uses in owners.items()]
    if editorial:
        readings = json.loads((HERE / "readings.json").read_text(encoding="utf-8"))
        changed = {key for key, row in zip(owners, rows, strict=True) if row["status"] == "changed"}
        if set(readings) != changed:
            raise ValueError(f"Review changed readings for {sorted(changed ^ set(readings))}")
        for key, row in zip(owners, rows, strict=True):
            if key in readings:
                row["reason"] = readings[key]
    drafts = [r for r in rows if r["draft"]]
    if {r["draft"] for r in drafts} != set(AMENDMENTS):
        raise ValueError("Review the amendment sites for the new draft list")
    for key, row in zip(owners, rows, strict=True):
        row["amendment_site"] = key in AMENDMENTS.get(row["draft"], [])
    by_draft = {name: summary([r for r in drafts if r["draft"] == name]) for name in sorted(AMENDMENTS)}
    sites = [r for r in drafts if r["amendment_site"]]
    if len(sites) != sum(len(s) for s in AMENDMENTS.values()):
        raise ValueError("The cited amendment sites no longer match the drafts")
    return {"baseline": DATES[0], "comparison": DATES[1],
            "summary": summary(rows), "draft_summary": summary(drafts),
            "by_draft": by_draft, "amendment_summary": summary(sites), "rows": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, default=EVIDENCE)
    parser.add_argument("--measure-only", action="store_true",
                        help="Exclude editorial readings when measuring fresh evidence")
    parser.add_argument("--write", type=Path, help="Write derived JSON here instead of checking")
    options = parser.parse_args()
    if options.measure_only and (not options.write or options.write.resolve() == HERE / "results.json"):
        parser.error("Use --measure-only with --write and a new filename")
    results = analyse(options.evidence, editorial=not options.measure_only)
    data = json.dumps(results, ensure_ascii=False, indent=2) + "\n"
    if options.write:
        options.write.write_text(data, encoding="utf-8")
    elif data != (HERE / "results.json").read_text(encoding="utf-8"):
        raise SystemExit("Regenerated comparisons differ from results.json")
    print("Dated comparisons:", results["summary"], "Draft subset:", results["draft_summary"])


if __name__ == "__main__":
    main()
