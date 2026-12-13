"""Read the physical XML as events, independently of the census tree walk."""

from collections import Counter, defaultdict
import gzip
from hashlib import sha256
import json
from pathlib import Path
from xml.parsers import expat

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PREFIX = "http://www.legislation.gov.uk/namespaces/legislation "
TAGS = {PREFIX + "P" + str(k) for k in range(1, 8)}
SKIP = {PREFIX + k for k in ("CommentaryRef", "FootnoteRef", "MarginNoteRef",
                             "BlockAmendment", "BlockExtract", "InlineAmendment")}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def reread(raw, record):
    """Verify set membership, coordinates and parent identity, including table P1s."""
    saved = {n["position"]: n for n in record["nodes"]}
    require(len(saved) == len(record["nodes"]), "Repeated saved position")
    fields = ("id", "IdURI", "DocumentURI", "shortId")
    groups = {k: defaultdict(list) for k in fields}
    labels, local = defaultdict(list), defaultdict(list)
    counts, observed = Counter(), set()
    stack, owners, sections, number = [], [], [], []
    capture = depth = serial = ordinal = 0

    def start(tag, attrs):
        nonlocal capture, depth, serial, ordinal
        serial += 1
        if stack:
            stack[-1][2][tag] += 1
        index = stack[-1][2][tag] if stack else 1
        stack.append((tag, serial, defaultdict(int), index))
        if tag in TAGS:
            ordinal += 1
            counts[tag.removeprefix(PREFIX)] += 1
            if tag == PREFIX + "P1":
                sections.append(ordinal)
            section = sections[-1] if sections else None
            for field in fields:
                if attrs.get(field):
                    groups[field][attrs[field]].append(ordinal)
                    counts[field] += 1
            if section is not None and attrs.get("id"):
                local[section, attrs["id"]].append(ordinal)
            if ordinal in saved:
                node = saved[ordinal]
                observed.add(ordinal)
                parts = [t.removeprefix(PREFIX).replace("http://www.w3.org/1999/xhtml ", "x:")
                         + f"[{nth}]" for t, _, _, nth in stack[1:]]
                require(node["path"] == "./" + "/".join(parts), f"Path at {ordinal}")
                require(node["p1"] == section, f"Physical P1 at {ordinal}")
                require(node["parent"] == (owners[-1] if owners else None), f"Parent at {ordinal}")
                require(all(node.get(k) == attrs.get(k) for k in fields), f"Address at {ordinal}")
            owners.append(ordinal)
        if tag == PREFIX + "Pnumber" and stack[-2][0] in TAGS:
            capture = owners[-1]
            number.clear()
        elif capture and tag in SKIP:
            depth += 1

    def text(value):
        if capture and not depth:
            number.append(value)

    def end(tag):
        nonlocal capture, depth
        if capture and tag in SKIP:
            depth -= 1
        if capture and tag == PREFIX + "Pnumber":
            label = " ".join("".join(number).split())
            if capture in saved:
                require(saved[capture]["number"] == label, f"Printed number at {capture}")
            if label:
                # Global start-event number identifies the physical parent, even if unnumbered.
                labels[stack[-3][1], stack[-2][0], label].append(capture)
            else:
                counts["empty_numbers"] += 1
            capture = 0
        if tag in TAGS:
            owners.pop()
            if tag == PREFIX + "P1":
                sections.pop()
        stack.pop()

    parser = expat.ParserCreate(namespace_separator=" ")
    parser.StartElementHandler = start
    parser.CharacterDataHandler = text
    parser.EndElementHandler = end
    parser.Parse(raw, True)
    counts["nodes"] = ordinal
    require(observed == set(saved), "Missing XML occurrence")

    def verify(actual, expected, name):
        repeated = sorted(v for v in actual.values() if len(v) > 1)
        require(repeated == sorted(g["positions"] for g in expected), "Changed " + name)
        require(all(i in saved for g in repeated for i in g), "Absent witness for " + name)

    for field, key in zip(fields, ("addresses", "addresses", "dated", "short")):
        verify(groups[field], record[key], field)
        counts["repeated_" + field] = sum(len(v) > 1 for v in groups[field].values())
    verify(local, [g for g in record["dated"] if g["p1"] == "one_p1"], "within P1")
    verify(labels, record["same_number"], "same printed number")
    counts["within_p1"] = sum(len(v) > 1 for v in local.values())
    for key in ("addresses", "dated", "same_number", "short"):
        for g in record[key]:
            ids = [saved[i]["p1"] for i in g["positions"]]
            if None in ids:
                category = "no_p1" if all(i is None for i in ids) else "partial_p1"
            elif ids.count(ids[0]) == len(ids):
                category = "one_p1"
            else:
                category = "different_p1" if len(set(ids)) == len(ids) else "mixed"
            require(g["p1"] == category, "Wrong physical P1 grouping")
    for g in record["dated"]:
        members = [saved[i] for i in g["positions"]]
        parents = {n["parent"] for n in members}
        if len({n["path"].rsplit("/", 1)[0] for n in members}) == 1:
            relation = "siblings"
        elif None not in parents and len(parents) == 1:
            relation = "common_numbered_parent"
        else:
            relation = "other"
        require(g["relation"] == relation, "Wrong parent grouping")
        require(g["same_number"] == (len({n["number"] for n in members}) == 1), "Mark comparison")
        if "neighbour" in g:
            pos = g["neighbour"]
            uri = saved[pos]["DocumentURI"]
            require(groups["DocumentURI"][uri] == [pos], "Non-unique control")
    require(all(v == record["counts"].get(k, 0) for k, v in counts.items()), "Wrong count")
    return counts


def compare_versions(records, inventory):
    """Count each larger territorial location once, however many children share ids."""
    origins, targets = set(), set()
    for key, doc in records.items():
        index = {n["position"]: n for n in doc["nodes"]}
        for g in doc["addresses"]:
            if g["source"] != "linked_versions":
                continue
            for i in g["positions"]:
                node = index[i]
                if "version" in node:
                    targets.add((key, node["version"]))
                else:
                    origins.add((key, tuple(node["alternative_refs"])))
    other = inventory["rows"]
    require(origins == {(r["instrument"], tuple(r["branches"][0]["refs"])) for r in other},
            "Different source locations in territorial inventory")
    require(targets == {(r["instrument"], a["ref"]) for r in other for a in r["branches"][1:]},
            "Different versions in territorial inventory")
    return {"linked_locations": len(origins), "linked_alternatives": len(targets)}


def main():
    records = json.loads(gzip.decompress((HERE / "observations.json.gz").read_bytes()))
    summary = json.loads((HERE / "results.json").read_bytes())
    items = json.loads((ROOT / "data/analysis.json").read_bytes())["summary"]
    require(len(records) == len(items) == 61 and set(records) == {a["id"] for a in items}, "Scope")
    counts = Counter()
    for item in items:
        key = item["id"]
        path = ROOT / "data/raw" / (key.replace("/", "-") + ".xml.gz")
        raw = gzip.decompress(path.read_bytes())
        require(sha256(raw).hexdigest() == item["sha256"] == records[key]["sha256"], key)
        counts.update(reread(raw, records[key]))
    inventory = json.loads((ROOT / "research/territories/results.json").read_bytes())
    require(inventory["baseline"] == summary["baseline"], "Territorial date")
    counts.update(compare_versions(records, inventory))
    require(all(v == summary["counts"][k] for k, v in counts.items()), "Summary mismatch")
    print(f"{len(items)} documents, {counts['nodes']:,} nodes, {counts['within_p1']} within one P1")


if __name__ == "__main__":
    main()
