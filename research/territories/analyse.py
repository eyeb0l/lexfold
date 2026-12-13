"""Inventory alternate versions in the frozen Lexfold documents.

This is a separate extraction. The main-text graph keeps its original perimeter.
Run at the repository root. No third-party packages and no network access.
"""

from __future__ import annotations

import gzip
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / "data"
DATE = "2025-01-01"
NAMESPACE = "{http://www.legislation.gov.uk/namespaces/legislation}"
COUNTRIES = ("E", "W", "S", "NI")
KINDS = {"P1group", "P1", "Schedule"}


def tag(node):
    return node.tag.removeprefix(NAMESPACE)


def normal(text):
    return " ".join(text.split())


def address(node):
    """The group carries the version pointer. Its section carries the URI."""
    if tag(node) == "P1group":
        sections = node.findall(NAMESPACE + "P1")
        if len(sections) != 1:
            raise ValueError("Expected exactly one addressed section per group")
        node = sections[0]
    return node


def descendants(node, path):
    path = node.get("IdURI", path)
    if node.get("AltVersionRefs"):
        yield node, path.split("/id/")[-1]
    for child in node:
        yield from descendants(child, path)


def members(label):
    """Parse only the explicit territory codes used for these alternatives."""
    parts = label.replace("N.I.", "NI").split("+")
    if len(set(parts)) != len(parts) or not set(parts) <= set(COUNTRIES):
        raise ValueError(f"Unexpected extent label {label!r}")
    return parts


def visible(node):
    # Exclude marker elements, but keep punctuation and all following tails.
    def walk(part):
        yield part.text or ""
        for child in part:
            if tag(child) not in {"CommentaryRef", "FootnoteRef", "MarginNoteRef"}:
                yield from walk(child)
            yield child.tail or ""

    return normal("".join(walk(node)))


def blocks(node):
    """Project displayed text in source order, preserving block boundaries.

    Count an outer block only once. Numbers, labels and table cells count. No
    attempt to execute an amending instruction or to reconstruct annotation text.
    """
    if tag(node) in {"Title", "Number", "Pnumber", "Text", "AppendText"} or (
        node.tag
        in {"{http://www.w3.org/1999/xhtml}td", "{http://www.w3.org/1999/xhtml}th"}
    ):
        text = visible(node)
        if text:
            yield text
        return
    for child in node:
        yield from blocks(child)


def branch(node, ref, instrument):
    anchor = address(node)
    label = node.attrib["RestrictExtent"]
    uri = urlsplit(anchor.attrib["DocumentURI"])
    path = urlsplit(anchor.attrib["IdURI"]).path.removeprefix("/id/")
    if (
        uri.hostname != "www.legislation.gov.uk"
        or not uri.path.startswith(f"/{instrument}/")
        or not uri.path.endswith("/" + DATE)
        or not path.startswith(instrument + "/")
    ):
        raise ValueError(f"Unexpected address {uri}")
    text = list(blocks(node))
    if not text:
        raise ValueError(f"Unobserved text in {uri.path}")
    title = node.find(NAMESPACE + "Title")
    return {
        "ref": ref,
        "label": label,
        "countries": members(label),
        "path": path,
        "url": "https://www.legislation.gov.uk" + uri.path,
        "start": node.get("RestrictStartDate"),
        "end": node.get("RestrictEndDate"),
        "title": visible(title) if title is not None else "",
        "refs": node.get("AltVersionRefs", "").split(),
        "blocks": text,
        "text_digest": sha256("\n".join(text).encode()).hexdigest(),
    }


def route(versions, territory):
    """Return the count classification only. A candidate is never a legal answer."""
    count = sum(territory in version["countries"] for version in versions)
    if count == 0:
        return "none"
    return "one" if count == 1 else "several"


def scan(root, instrument):
    versions = root.findall(f"{NAMESPACE}Versions/{NAMESPACE}Version")
    by_ref = {v.attrib["id"]: v for v in versions}
    if len(by_ref) != len(versions):
        raise ValueError("Repeated version ID in " + instrument)
    evidence = []
    other = []
    main = [n for n in root if tag(n) in {"Primary", "Secondary"}]
    if len(main) != 1:
        raise ValueError(f"Document structure changed in {instrument}")
    for source, location in descendants(main[0], root.attrib["IdURI"]):
        refs = source.attrib["AltVersionRefs"].split()
        if source.get("Concurrent") != "true" or tag(source) not in KINDS:
            if tag(source) not in {"Formula", "Span"}:
                raise ValueError(f"Unrecognised alternative {location}")
            for ref in refs:
                alt = by_ref.get(ref)
                role = "unresolved" if alt is None else tag(alt[0])
                if role not in {"unresolved", "Image", "Figure"}:
                    raise ValueError(f"Unrecognised graphic {location}")
                other.append(
                    {
                        "origin": location,
                        "kind": tag(source),
                        "ref": ref,
                        "target": role,
                    }
                )
            continue
        surfaces = [branch(source, "main", instrument)]
        # Follow document-local identifiers, stopping at a visited node. Two
        # captures include return links. Chasing them recursively never finishes.
        pending = refs.copy()
        seen = set()
        while pending:
            ref = pending.pop(0)
            if ref in seen:
                continue
            seen.add(ref)
            if ref not in by_ref:
                raise ValueError(f"Missing territorial alternative {instrument} {ref}")
            version = by_ref[ref]
            if len(version) != 1 or tag(version[0]) != tag(source):
                raise ValueError(f"Unexpected alternate structure {instrument} {ref}")
            item = branch(version[0], ref, instrument)
            if (
                item["label"] != version.get("Description")
                or version[0].get("Concurrent") != "true"
            ):
                raise ValueError(f"Inconsistent version labels {instrument} {ref}")
            surfaces.append(item)
            pending.extend(item["refs"])
        path = surfaces[0]["path"]
        if len(set(refs)) != len(refs):
            raise ValueError(f"Duplicate root link at {path}")
        routes = {country: route(surfaces, country) for country in COUNTRIES}
        evidence.append(
            {
                "id": path.replace("/", "-"),
                "instrument": instrument,
                "path": path,
                "kind": tag(source),
                "source": "https://www.legislation.gov.uk/" + path + "/" + DATE,
                "branches": surfaces,
                "routes": routes,
            }
        )
    return evidence, other, len(versions)


def study():
    input_list = json.loads((DATA / "analysis.json").read_text())["summary"]
    rows, other, documents = [], [], []
    for item in input_list:
        key = item["id"]
        raw = gzip.decompress(
            (DATA / "raw" / (key.replace("/", "-") + ".xml.gz")).read_bytes()
        )
        root = ET.fromstring(raw)
        if (
            sha256(raw).hexdigest() != item["sha256"]
            or urlsplit(root.attrib["DocumentURI"]).path != f"/{key}/{DATE}"
        ):
            raise ValueError(f"Incorrect frozen input {key}")
        variants, presentation, entries = scan(root, key)
        rows.extend(variants)
        other.extend(presentation)
        documents.append(
            {
                "instrument": key,
                "sha256": item["sha256"],
                "versions": entries,
                "locations": len(variants),
                "other_links": len(presentation),
            }
        )
    if len({r["path"] for r in rows}) != len(rows):
        raise ValueError("Two main locations use the same address")
    counts = Counter(status for r in rows for status in r["routes"].values())
    pairs = [(r["branches"][0], v) for r in rows for v in r["branches"][1:]]
    summary = {
        "instruments": len(documents),
        "affected": sum(bool(d["locations"]) for d in documents),
        "locations": len(rows),
        "locations_by_kind": dict(Counter(r["kind"] for r in rows)),
        "alternatives": len(pairs),
        "direct_links": sum(len(r["branches"][0]["refs"]) for r in rows),
        "additional_links": sum(len(v["refs"]) for _, v in pairs),
        "same_text": sum(a["blocks"] == b["blocks"] for a, b in pairs),
        "different_path": sum(a["path"] != b["path"] for a, b in pairs),
        "routes": {key: counts[key] for key in ("none", "one", "several")},
        "presentation_links": len(other),
        "missing_targets": sum(x["target"] == "unresolved" for x in other),
    }
    return {
        "baseline": DATE,
        "summary": summary,
        "documents": documents,
        "rows": rows,
        "other": other,
    }


if __name__ == "__main__":
    result = study()
    (HERE / "results.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    )
    print(json.dumps(result["summary"]))
