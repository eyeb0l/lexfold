"""Run the same edition of the five extraction programs in an isolated tree."""
from __future__ import annotations
import argparse
from collections import Counter, defaultdict
import gzip
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
EVIDENCE = HERE / "evidence"
DATE = "2025-01-01"
BASE = "https://www.legislation.gov.uk/"
TAGS = {f"{{http://www.legislation.gov.uk/namespaces/legislation}}P{number}" for number in range(1, 8)}
TOOLS = ("corpus", "diagnostics", "corpus_sensitivity", "definitions", "passages")
CHANNELS = ("analysis", "definitions", "sensitivity", "passages")


def check(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_bytes())


def logical_hash(value):
    return sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


def original_files():
    for line in (HERE / "before.sha256").read_text().splitlines():
        digest, name = line.split()
        check(sha256((HERE / name).read_bytes()).hexdigest() == digest, "Changed study input " + name)
    files = read(ROOT / "data/analysis.json")["summary"]
    check(len(files) == len({row["id"] for row in files}) == 61, "Missing baseline record")
    return files


def recorded(name, item, receipt):
    key = item["id"]
    uri = BASE + key + "/" + DATE
    check(item["source"] == uri + "/data.xml" == receipt["url"] == receipt["effective"],
          "Unmatched request " + key)
    check(receipt["http"] == 200 and receipt["chain"] == [
        {k: receipt[k] for k in ["url", "observed", "http"]}], "Check redirect or unavailable " + key)
    if item["sha256"] == receipt["sha256"]:
        path = ROOT / "data/raw" / (name + ".gz")
        check(receipt["reuse"] == str(path.relative_to(ROOT)) and "file" not in receipt, "Unsafe reuse")
    else:
        check(receipt["file"] == name + ".gz" and "reuse" not in receipt, "Unexpected evidence name")
        path = EVIDENCE / receipt["file"]
    data = gzip.decompress(path.read_bytes())
    check(sha256(data).hexdigest() == receipt["sha256"] and len(data) == receipt["bytes"], "Receipt changed")
    doc = ET.fromstring(data)
    check(doc.get("DocumentURI") == uri.replace("https:", "http:") and
          doc.findtext(".//{http://purl.org/dc/elements/1.1/}identifier") == doc.get("DocumentURI"),
          "Returned a different edition " + key)
    return path, doc


def shared(doc):
    by_uri = defaultdict(list)
    for i, n in enumerate((node for node in doc.iter() if node.tag in TAGS), 1):
        uri = n.get("DocumentURI")
        if uri:
            by_uri[uri].append(i)
    return {uri: positions for uri, positions in by_uri.items() if len(positions) > 1}


def materialise(root):
    """Copy, never symlink. None of the extractors can overwrite original outputs."""
    items = original_files()
    records = read(EVIDENCE / "manifest.json")
    check(len(records) == len(items), "Repeat sample incomplete")
    seen = {}
    data = root / "data"
    (data / "raw").mkdir(parents=True)
    shutil.copyfile(ROOT / "data/sample.txt", data / "sample.txt")
    for item in items:
        name = item["id"].replace("/", "-") + ".xml"
        source, doc = recorded(name, item, records[name])
        targets = shared(doc)
        check(not set(seen).intersection(targets), "Shared address across instruments")
        seen.update(targets)
        shutil.copyfile(source, data / "raw" / (name + ".gz"))
        del doc
    cases = read(HERE.parent / "repeated/results.json")["cases"]
    expected = {row["occurrences"][0]["DocumentURI"]: row["positions"] for row in cases}
    check(seen == expected, "The repeated addresses or numbered positions changed")
    return {"addresses": len(seen), "occurrences": sum(map(len, seen.values())),
            "ordered_places_sha256": logical_hash(seen)}


def rebuild(root):
    (root / "tools").mkdir()
    for name in TOOLS:
        command = root / "tools" / (name + ".py")
        shutil.copyfile(ROOT / "tools" / command.name, command)
        subprocess.run([sys.executable, "-B", "-S", str(command)], cwd=root, check=True,
                       stdout=subprocess.DEVNULL)


def without_hash(rows):
    return [{k: v for k, v in row.items() if k != "sha256"} for row in rows]


def compare_provisions(before, after):
    """Show a substitution even if the number of provisions is unchanged."""
    check(len(before) == len(after), "Provision count changed")
    changes = []
    for index, (a, b) in enumerate(zip(before, after, strict=True), 1):
        check(a["uri"] == b["uri"], f"Address changed at physical row {index}")
        if a != b:
            keys = sorted(set(a) | set(b))
            fields = {k: [a.get(k), b.get(k)] for k in keys
                      if k not in a or k not in b or a[k] != b[k]}
            changes.append({"position": index, "uri": a["uri"], "fields": fields})
    return changes


def compare_inventory(a, b):
    differences = {}
    for key in sorted(set(a) | set(b)):
        if key in ("provisions", "effects", "editorialEffects", "sha256"):
            continue
        if key not in a or key not in b or a[key] != b[key]:
            differences[key] = [a.get(key), b.get(key)]
    check(not differences, "Different record fields for " + a["id"] + ": " + ", ".join(differences))
    return compare_provisions(a["provisions"], b["provisions"])


def editorial_pair(left, right, observed):
    """Reconcile the extractors' separate effects counts for each instrument."""
    counts=[]
    for record in (left,right):
        count = record["editorialEffects"]
        check((count is None and not record["effects"]) or count == len(record["effects"]),
              "Effect count disagrees with the extracted list")
        counts.append(len(record["effects"]))
    check(counts == observed["metadata"]["effects"]["counts"], "Mismatch with the XML readings")
    check([left["sha256"],right["sha256"]] == observed["sha256"], "Unexpected comparison pair")
    return counts


def compare(data, duplicates):
    original, again = [json.loads(gzip.decompress((folder / "corpus.json.gz").read_bytes()))
                       for folder in (ROOT / "data", data)]
    check(original["cutoff"] == again["cutoff"] == DATE and
          not original["missing"] and not again["missing"], "Date or coverage changed")
    receipts = read(EVIDENCE / "manifest.json")
    initial = {row["id"]: row for row in original_files()}
    observations = read(HERE / "wording/results.json")["instruments"]
    check(set(observations) == set(initial), "Unmatched editorial comparison")
    changes = []
    edges = []
    effects = {}
    n = 0
    for old, new in zip(original["records"], again["records"], strict=True):
        key = old["id"]
        file = key.replace("/", "-") + ".xml"
        check(sha256(gzip.decompress((ROOT / "data/raw" / (file + ".gz")).read_bytes())).hexdigest() ==
              old["sha256"] == initial[key]["sha256"] and new["sha256"] == receipts[file]["sha256"],
              "Extracted from an unexpected document " + key)
        changes.extend(compare_inventory(old, new))
        effects[key] = editorial_pair(old, new, observations[key])
        edges.extend([[key, *edge] for edge in new["edges"]])
        n += len(new["provisions"])
    check(len(original["records"]) == len(set(row["id"] for row in original["records"])) == len(initial),
          "Inconsistent inventory")
    digests, channels = {}, {}
    for name in CHANNELS:
        old, new = (read(folder / (name + ".json")) for folder in (ROOT / "data", data))
        if name in ("analysis", "definitions"):
            field = "summary" if name == "analysis" else "instruments"
            for row in new[field]:
                check(row["sha256"] == receipts[row["id"].replace("/", "-") + ".xml"]["sha256"],
                      "Derived source hash mismatch")
            new[field] = without_hash(new[field])
            old[field] = without_hash(old[field])
        check(old == new, "Changed " + name)
        digests[name] = logical_hash(new)
        channels[name] = new
    overlap = channels["analysis"]["overlap"]
    return {
        "date": DATE, "documents": len(initial), "retained_rows": n,
        "attribute_changes": changes, "edge_occurrences": len(edges),
        "edge_methods": dict(sorted(Counter(r[2] for r in edges).items())),
        "editorial_counts": effects,
        "ordered_edges_sha256": logical_hash(edges),
        "same_after_removing_source_hashes": digests, "shared": duplicates,
        "graph": overlap, "passages": channels["passages"]["summary"],
        "table_matches": len(channels["sensitivity"]["cell_hits"]),
        "definitions": channels["definitions"]["metrics"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    with TemporaryDirectory(prefix="lexfold-repeat-") as tmp:
        root = Path(tmp)
        duplicates = materialise(root)
        rebuild(root)
        results = compare(root / "data", duplicates)
    record = HERE / "results.json"
    if args.write:
        record.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n")
    check(results == read(record), "Review the replay of the five programs")
    print("Replayed", results["documents"], "files and", results["edge_occurrences"],
          "references. Rows with changed attributes", len(results["attribute_changes"]))


if __name__ == "__main__":
    main()
