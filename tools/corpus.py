"""Collect a pinned CLML sample and reconstruct a source-attributed citation graph."""

import argparse
import collections
import concurrent.futures
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
DATE = "2025-01-01"
BASE = "https://www.legislation.gov.uk/"
LEG = "{http://www.legislation.gov.uk/namespaces/legislation}"


def samples():
    for line in (DATA / "sample.txt").read_text().splitlines():
        if line.strip() and not line.startswith("#"):
            field, *ids = line.split()
            yield from ((field, key) for key in ids)


def fetch(entry):
    field, key = entry
    url = BASE + key + "/" + DATE + "/data.xml"
    target = DATA / "raw" / (key.replace("/", "-") + ".xml.gz")
    if not target.exists():
        with tempfile.NamedTemporaryFile() as temp:
            subprocess.run(
                [
                    "curl",
                    "-fLsS",
                    "--retry",
                    "2",
                    "--max-time",
                    "90",
                    url,
                    "-o",
                    temp.name,
                ],
                check=True,
            )
            raw = Path(temp.name).read_bytes()
            root = ET.fromstring(raw)
            if root.tag != LEG + "Legislation" or DATE not in root.get(
                "DocumentURI", ""
            ):
                raise ValueError(
                    "Response does not identify requested point-in-time version"
                )
            target.write_bytes(gzip.compress(raw, compresslevel=5, mtime=0))
    return target


def extract(field, key, titles):
    target = DATA / "raw" / (key.replace("/", "-") + ".xml.gz")
    raw = gzip.decompress(target.read_bytes())
    root = ET.fromstring(raw)
    title = root.findtext(".//{http://purl.org/dc/elements/1.1/}title")
    edges, provisions = [], []

    def walk(node, context, extent, start, heading, end, status):
        tag = node.tag.removeprefix(LEG)
        if tag in {
            "Metadata",
            "Commentaries",
            "Footnotes",
            "Versions",
            "ExplanatoryNotes",
            "BlockAmendment",
            "BlockExtract",
        } or not node.tag.startswith(LEG):
            return
        extent = node.get("RestrictExtent", extent)
        if "RestrictStartDate" in node.attrib or "RestrictEndDate" in node.attrib:
            # A child restriction is one editorial interval; never splice two levels.
            start = node.get("RestrictStartDate")
            end = node.get("RestrictEndDate")
        status = node.get("Status", status)
        if tag == "P1group":
            t = node.find(LEG + "Title")
            heading = "".join(t.itertext()).strip() if t is not None else ""
        if tag == "P1":
            uri = node.get("IdURI", "").partition("/id/")[2]
            context = uri or None
            if context:
                provisions.append(
                    {
                        "uri": uri,
                        "heading": heading,
                        "extent": extent,
                        "versionStart": start,
                        "versionEnd": end,
                        "editorialStatus": status,
                        "invertedSourceInterval": bool(start and end and start > end),
                        "annotations": sum(1 for _ in node.iter(LEG + "CommentaryRef")),
                    }
                )
        if context and tag in {"Citation", "CitationSubRef", "InternalLink"}:
            dest = node.get("URI") or node.get("IdURI") or node.get("Ref") or ""
            edges.append([context, tag, dest])
        if context and tag == "Text":
            # Quoted amending text is a different legal context.
            def prose(part):
                if (
                    part.tag
                    in {LEG + "BlockAmendment", LEG + "BlockExtract", LEG + "Text"}
                    and part is not node
                ):
                    return ""
                return (part.text or "") + "".join(
                    prose(c) + (c.tail or "") for c in part
                )

            line = " ".join(prose(node).split())
            for match in titles[0].finditer(line):
                dest = titles[1][match[0].lower()]
                if dest != key:
                    edges.append([context, "SampleTitle", BASE + "id/" + dest])
        for child in node:
            walk(child, context, extent, start, heading, end, status)

    walk(root, None, "", "", "", "", "")
    unapplied = root.find(".//{*}UnappliedEffects")
    return {
        "id": key,
        "field": field,
        "title": " ".join(title.split()),
        "effects": [n.attrib for n in unapplied] if unapplied is not None else [],
        "enactingText": [
            " ".join(" ".join(n.itertext()).split())
            for n in root.findall(".//{*}SecondaryPreamble/{*}EnactingText")
        ],
        "sha256": hashlib.sha256(raw).hexdigest(),
        "source": BASE + key + "/" + DATE + "/data.xml",
        "extent": root.get("RestrictExtent"),
        "editorialEffects": len(unapplied) if unapplied is not None else None,
        "provisions": provisions,
        "edges": edges,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--fetch", action="store_true")
    args = parser.parse_args()
    sample = list(samples())
    if args.fetch:
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            futures = {pool.submit(fetch, s): s for s in sample}
            for job in concurrent.futures.as_completed(futures):
                try:
                    job.result()
                except Exception as error:
                    print(futures[job], error, flush=True)
    titles = {}
    for _, key in sample:
        path = DATA / "raw" / (key.replace("/", "-") + ".xml.gz")
        if path.exists():
            for _, element in ET.iterparse(gzip.open(path), events=("end",)):
                if element.tag == "{http://purl.org/dc/elements/1.1/}title":
                    title = " ".join(element.text.split()).removeprefix("The ").lower()
                    titles[title] = key
                    break
    pattern = re.compile(
        r"(?<!\w)(?:"
        + "|".join(re.escape(t) for t in sorted(titles, key=len, reverse=True))
        + r")(?!\w)",
        re.I,
    )
    records, missing = [], []
    for field, key in sample:
        try:
            records.append(extract(field, key, (pattern, titles)))
        except FileNotFoundError:
            missing.append(key)
    payload = {"cutoff": DATE, "missing": missing, "records": records}
    # gzip.compress varies its header and default level between Python releases.
    out = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=out, compresslevel=9, mtime=0) as stream:
        stream.write(json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode())
    (DATA / "corpus.json.gz").write_bytes(out.getvalue())
    print(
        len(records),
        "documents;",
        sum(len(r["provisions"]) for r in records),
        "provision occurrences;",
        len(missing),
        "missing",
    )


if __name__ == "__main__":
    main()
