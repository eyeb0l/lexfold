"""Compare two sets of dated CLML responses offline. No corpus extractor imports."""
import argparse
from collections import Counter, defaultdict
import gzip
from hashlib import sha256
from itertools import zip_longest
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
EVIDENCE = HERE.parent / "evidence"
RESULT = HERE / "results.json"
LEG = "{http://www.legislation.gov.uk/namespaces/legislation}"
UKM = "{http://www.legislation.gov.uk/namespaces/metadata}"
DC = "{http://purl.org/dc/elements/1.1/}"
DCT = "{http://purl.org/dc/terms/}"
X = "{http://www.w3.org/1999/xhtml}"
DATE = "2025-01-01"
HOST = "http://www.legislation.gov.uk/"
NUMBERED = {LEG + "P" + str(i) for i in range(1, 8)}
MARKERS = {LEG + k for k in ("CommentaryRef", "FootnoteRef", "MarginNoteRef")}
LINKS = MARKERS | {LEG + k for k in ("Citation", "CitationSubRef", "ExternalLink", "InternalLink")}
NOTES = {LEG + k for k in ("Footnotes", "Footnote", "MarginNotes", "MarginNote",
                             "ExplanatoryNotes", "Comment")}
HEADINGS = {LEG + k for k in ("Title", "FragmentTitle", "Subtitle", "SubTitle")}
QUOTES = {LEG + k for k in ("BlockAmendment", "BlockExtract", "InlineAmendment", "InlineExtract")}
TABLES = {LEG + "Tabular", X + "table", X + "td", X + "th"}
BLOCKS = NUMBERED | HEADINGS | TABLES | QUOTES | {
    LEG + k for k in ("Text", "AppendText", "Pnumber", "Number", "Para", "TitleBlock",
                      "Reference", "LongTitle", "DateText", "PersonName", "JobTitle",
                      "AddressLine", "ListItem", "Formula", "Commentary", "Version")}
SCOPE = {"RestrictStartDate", "RestrictEndDate", "RestrictExtent", "Extent",
         "Status", "Prospective", "Concurrent", "AltVersionRefs",
         "Date", "RestrictOutput", "RetainText"}
CHANNELS = ("main", "other", "headings", "marks", "quotations", "tables", "versions",
            "commentary", "notes", "numbered", "references", "commentary_links", "variant_links", "mark_punctuation")
NON_TEXT = {"numbered", "references", "commentary_links", "variant_links", "mark_punctuation"}


def clean(s):
    return " ".join((s or "").split())


def label(tag):
    if tag.startswith(LEG):
        return tag[len(LEG):]
    if tag.startswith(X):
        return "x:" + tag[len(X):]
    return tag


def identity(root, key):
    base = HOST + key + "/" + DATE
    return (root.tag == LEG + "Legislation" and root.get("DocumentURI") == base
            and root.get("IdURI") == HOST + "id/" + key
            and [x.text for x in root.findall(UKM + "Metadata/" + DC + "identifier")] == [base])


def role(tag, parent):
    # Mutually exclusive text streams. The full path also preserves nested contexts.
    if tag == LEG + "Commentaries" or parent == "commentary":
        return "commentary"
    if tag in NOTES or parent == "notes":
        return "notes"
    if tag in (LEG + "Pnumber", LEG + "Number") or parent == "marks":
        return "marks"
    if tag in HEADINGS or parent == "headings":
        return "headings"
    if tag in QUOTES or parent == "quotations":
        return "quotations"
    if tag in TABLES or parent == "tables":
        return "tables"
    if tag == LEG + "Versions" or parent == "versions":
        return "versions"
    if tag in (LEG + "Body", LEG + "Schedules"):
        return "main"
    return parent


def project(root):
    """Partition mixed content without counting the text of nested blocks twice."""
    streams = {k: [] for k in CHANNELS}
    scope = {}
    buffer = []

    def flush(owner):
        if buffer:
            text = clean("".join(buffer))
            if text or owner[0] == "marks":
                streams[owner[0]].append((*owner[1:], text))
            buffer.clear()

    def walk(node, path, owner, anchor):
        tag = node.tag
        anchor = node.get("id", anchor)
        if tag in LINKS or "CommentaryRef" in node.attrib:
            key = "commentary_links" if owner[0] == "commentary" else "references"
            streams[key].append((path, anchor, tuple(sorted(node.items()))))
        if tag in MARKERS:
            return  # The caller still consumes the marker's tail.
        if tag in NUMBERED:
            streams["numbered"].append((path, *(node.get(k) for k in (
                "id", "IdURI", "DocumentURI", "shortId"))))
        if tag == LEG + "Pnumber":
            streams["mark_punctuation"].append((path, node.get("PuncBefore"), node.get("PuncAfter")))
        if tag == LEG + "Version" or "AltVersionRefs" in node.attrib:
            streams["variant_links"].append((path, anchor, tuple(sorted(node.items()))))
        for key in SCOPE.intersection(node.attrib):
            scope[path, key] = (anchor, node.get(key))
        category = role(tag, owner[0])
        boundary = tag in BLOCKS or category != owner[0]
        if boundary:
            flush(owner)
            owner = (category, path, anchor)
        if node.text:
            buffer.append(node.text)
        counts = defaultdict(int)
        for child in node:
            if child.tag == UKM + "Metadata":
                continue
            counts[child.tag] += 1
            child_path = path + "/" + label(child.tag) + "[" + str(counts[child.tag]) + "]"
            walk(child, child_path, owner, anchor)
            if child.tail:
                buffer.append(child.tail)
        if boundary or node is root:
            if tag == LEG + "Pnumber" and not buffer:
                buffer.append("")
            flush(owner)

    walk(root, "Legislation", ("other", "Legislation", None), None)
    return streams, scope


def same_tree(a, b):
    """Ordered expanded names, arities, attributes by name, text and tails."""
    return all(x is not None and y is not None and
               (x.tag, len(x), x.attrib, x.text, x.tail) ==
               (y.tag, len(y), y.attrib, y.text, y.tail)
               for x, y in zip_longest(a.iter(), b.iter()))


def same_body(a, b):
    left, right = ([n for n in tree if n.tag != UKM + "Metadata"] for tree in (a, b))
    return ((a.tag, a.attrib, a.text) == (b.tag, b.attrib, b.text)
            and len(left) == len(right) and all(same_tree(x, y) for x, y in zip(left, right)))


def indexed(root, tag, identifier):
    # EffectId and other labels can repeat. Retain physical occurrences in order.
    seen = Counter()
    rows = {}
    for n in root.iter(tag):
        key = n.get(identifier)
        seen[key] += 1
        rows[key, seen[key]] = n
    return rows


def subfields(root):
    """Keep attribute values, text and tails where an effect record itself changed."""
    fields = {}

    def record(node, path):
        counts = defaultdict(int)
        for child in node:
            counts[child.tag] += 1
            name = child.tag.removeprefix(UKM)
            key = f"{path}/{name}[{counts[child.tag]}]"
            fields[key] = [child.attrib, child.text, child.tail]
            record(child, key)
    record(root, "")
    return fields


def effect_change(a, b):
    left, right = (indexed(t, UKM + "UnappliedEffect", "EffectId") for t in (a, b))
    shared = left.keys() & right.keys()
    result = {"counts": [len(left), len(right)],
              "shared_reordered": [k for k in left if k in shared] != [k for k in right if k in shared]}
    changes = []
    for k in dict.fromkeys((*left, *right)):
        x, y = left.get(k), right.get(k)
        if x is not None and y is not None and same_tree(x, y):
            continue
        sample = x if x is not None else y
        change = {"id": k[0], "occurrence": k[1], "affected": sample.get("AffectedProvisions"),
                  "affecting": [sample.get("AffectingURI"), sample.get("AffectingProvisions")],
                  "type": sample.get("Type")}
        if x is None or y is None:
            change["kind"] = "added" if x is None else "removed"
        else:
            change["kind"] = "edited"
            change["attributes"] = {j: [x.get(j), y.get(j)] for j in sorted(x.attrib.keys() | y.attrib.keys())
                                    if x.get(j) != y.get(j)}
            change["contents_changed"] = ((x.text, x.tail, len(x)) != (y.text, y.tail, len(y))
                                          or any(not same_tree(m, n) for m, n in zip(x, y)))
            if change["contents_changed"]:
                u, v = subfields(x), subfields(y)
                change["subfields"] = {j: [u.get(j), v.get(j)] for j in sorted(u.keys() | v.keys())
                                       if u.get(j) != v.get(j)}
        changes.append(change)
    if changes:
        result["changes"] = changes
    return result


def metadata(a, b):
    x, y = (tree.find(UKM + "Metadata") for tree in (a, b))
    result = {"changed": not same_tree(x, y),
              "modified": [n.findtext(DC + "modified") for n in (x, y)],
              "valid": [n.findtext(DCT + "valid") for n in (x, y)],
              "effects": effect_change(x, y)}
    if result["changed"]:
        def other_fields(node):
            for child in node:
                if child.tag in (UKM + "UnappliedEffects", DC + "modified"):
                    continue
                yield (label(child.tag), tuple(sorted(child.items())), clean(child.text))
                yield from other_fields(child)
        before, after = (Counter(other_fields(n)) for n in (x, y))
        for key, diff in (("removed_fields", before - after), ("added_fields", after - before)):
            if diff:
                result[key] = list(diff.elements())
    return result


def commentary_changes(a, b):
    def excerpt(n):
        if n is None:
            return None
        links = [s for s in n.iter(LEG + "CitationSubRef")]
        return {"text": clean("".join(n.itertext())),
                "operative_targets": [s.get("URI") for s in links if s.get("Operative") == "true"],
                "ranges": [[s.get("URI"), s.get("UpTo")] for s in links if s.get("UpTo")]}

    left, right = (indexed(t, LEG + "Commentary", "id") for t in (a, b))
    return [{"id": k[0], "occurrence": k[1], "before": excerpt(left.get(k)),
             "after": excerpt(right.get(k))}
            for k in dict.fromkeys((*left, *right))
            if k not in left or k not in right or not same_tree(left[k], right[k])]


def compare(a, b):
    meta = metadata(a, b)
    identical = same_body(a, b)
    first, old = project(a)
    second, new = (first, old) if identical else project(b)
    result = {"parsed_equal": identical and not meta["changed"] and same_tree(a, b),
              "metadata": meta, "body_equal": identical,
              "counts": {k: len(v) for k, v in first.items()}}
    if result["parsed_equal"]:
        result["attribute_order_differences"] = sum(
            tuple(x.attrib) != tuple(y.attrib) for x, y in zip(a.iter(), b.iter()))
    if not identical:
        changes = {}
        for name, before in first.items():
            after = second[name]
            if before == after:
                continue
            i, (x, y) = next((i, pair) for i, pair in enumerate(zip_longest(before, after), 1)
                             if pair[0] != pair[1])
            delta = {"after_count": len(after), "first_difference": i, "before": x, "after": y}
            if name not in NON_TEXT:
                u, v = ([r[-1] for r in rows] for rows in (before, after))
                delta["text_changed"] = u != v
                delta["nonspace_changed"] = "".join(u).replace(" ", "") != "".join(v).replace(" ", "")
            changes[name] = delta
        result["streams_changed"] = changes
        result["scope_changes"] = [
            {"path": p, "attribute": k, "anchor": (new.get((p, k)) or old[p, k])[0],
             "before": old.get((p, k), (None, None))[1], "after": new.get((p, k), (None, None))[1]}
            for p, k in sorted(old.keys() | new.keys())
            if old.get((p, k), (None, None))[1] != new.get((p, k), (None, None))[1]]
        result["equal_except_scope"] = equal_except_scope(a, b)
        result["equal_except_scope_and_commentary"] = (result["equal_except_scope"]
                                                        or equal_except_scope(a, b, True))
        result["changed_commentaries"] = commentary_changes(a, b)
    return result


def equal_except_scope(a, b, skip_commentary=False):
    """Exclude designated attributes only. Compare the remaining tree exactly."""
    def records(root):
        for branch in root:
            if branch.tag == UKM + "Metadata" or (skip_commentary and branch.tag == LEG + "Commentaries"):
                continue
            for n in branch.iter():
                yield n.tag, len(n), {k: v for k, v in n.items() if k not in SCOPE}, n.text, n.tail
    return ((a.tag, a.text, {k: v for k, v in a.items() if k not in SCOPE}) ==
            (b.tag, b.text, {k: v for k, v in b.items() if k not in SCOPE})
            and all(x == y for x, y in zip_longest(records(a), records(b))))


def sorted_effect_attributes(raw):
    # A deliberately narrow byte check, applied only after parsed equality.
    # Preserve quoting, attribute values, spaces, markup and all other bytes.
    def reorder(match):
        attrs = re.findall(rb' [\w:.-]+="[^"]*"', match[1])
        return b"<ukm:UnappliedEffect" + b"".join(sorted(attrs)) + b">"

    return re.sub(rb'<ukm:UnappliedEffect((?: [\w:.-]+="[^"]*")+)>', reorder, raw)


def checked(path, digest):
    data = gzip.decompress(path.read_bytes())
    if sha256(data).hexdigest() != digest:
        raise ValueError("Digest mismatch for " + path.name)
    return data


def observe(item, row, directory, raw_dir):
    key = item["id"]
    filename = key.replace("/", "-") + ".xml.gz"
    url = "https://www.legislation.gov.uk/" + key + "/" + DATE + "/data.xml"
    if item["source"] != url or row["url"] != url:
        raise ValueError("Unexpected request for " + key)
    if "failure" in row or row["http"] != 200:
        return {"status": "failed", "http": row["http"]}
    if ("file" in row) == ("reuse" in row):
        raise ValueError("Expected exactly one source for " + key)
    if row.get("file", filename) != filename or row.get("reuse", "data/raw/" + filename) != "data/raw/" + filename:
        raise ValueError("Wrong body name for " + key)
    before = checked(raw_dir / filename, item["sha256"])
    after = checked((directory if "file" in row else raw_dir) / filename, row["sha256"])
    if len(after) != row["bytes"]:
        raise ValueError("Length mismatch for " + key)
    result = {"bytes_equal": before == after, "sha256": [item["sha256"], row["sha256"]]}
    a = ET.fromstring(before)
    if not identity(a, key):
        raise ValueError("Wrong baseline identity for " + key)
    try:
        b = a if before == after else ET.fromstring(after)
    except ET.ParseError:
        return {**result, "status": "invalid_xml"}
    if not identity(b, key):
        return {**result, "status": "wrong_identity", "document": b.get("DocumentURI")}
    result.update(status="matched", **compare(a, b))
    if result["parsed_equal"] and before != after:
        result["effect_attribute_order_only"] = sorted_effect_attributes(before) == sorted_effect_attributes(after)
    return result


def replay(directory, sample, raw_dir):
    manifest = json.loads((directory / "manifest.json").read_bytes())
    by_name = {i["id"].replace("/", "-") + ".xml": i for i in sample}
    if len(by_name) != len(sample) or manifest.keys() - by_name.keys():
        raise ValueError("Ambiguous sample or extra capture")
    rows = {item["id"]: observe(item, manifest[name], directory, raw_dir)
            if name in manifest else {"status": "missing"} for name, item in by_name.items()}
    matched = [r for r in rows.values() if r["status"] == "matched"]
    effects = [r["metadata"]["effects"] for r in matched]
    counts = {"requested": len(rows), "matched": len(matched),
              "effect_attribute_order_only": sum(r.get("effect_attribute_order_only", False) for r in matched),
              "different_bytes_same_tree": sum(not r["bytes_equal"] and r["parsed_equal"] for r in matched),
              "changed_attribute_order_same_tree": sum(bool(r.get("attribute_order_differences")) for r in matched),
              "effects_counts": [sum(e["counts"][i] for e in effects) for i in range(2)],
              "effects_records": dict(Counter(d["kind"] for e in effects for d in e.get("changes", []))),
              "effects_subfields_changed": sum(d.get("contents_changed", False)
                                                for e in effects for d in e.get("changes", [])),
              "effects_reordered": sum(e["shared_reordered"] for e in effects),
              "effects_changed": sum(bool(e.get("changes")) or e["shared_reordered"] for e in effects),
              "scope_attributes": dict(Counter(d["attribute"] for r in matched for d in r.get("scope_changes", []))),
              "commentary_records_changed": sum(len(r.get("changed_commentaries", [])) for r in matched),
              "other_body_differences": sum(not r["body_equal"] and not r["equal_except_scope_and_commentary"]
                                            for r in matched),
              "bytes_equal": sum(r["bytes_equal"] for r in matched),
              "parsed_equal": sum(r["parsed_equal"] for r in matched),
              "body_equal": sum(r["body_equal"] for r in matched),
              "metadata_changed": sum(r["metadata"]["changed"] for r in matched),
              "metadata_only": sum(r["metadata"]["changed"] and r["body_equal"] for r in matched),
              "modified_changed": sum(len(set(r["metadata"]["modified"])) > 1 for r in matched),
              "valid_changed": sum(len(set(r["metadata"]["valid"])) > 1 for r in matched),
              "scope_changed": sum(bool(r.get("scope_changes")) for r in matched),
              "streams_changed": {k: sum(k in r.get("streams_changed", {}) for r in matched)
                                  for k in CHANNELS},
              "original_counts": {k: sum(r["counts"][k] for r in matched) for k in CHANNELS}}
    return {"date": DATE, "summary": counts, "instruments": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=EVIDENCE, help="directory containing manifest.json")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true", help="regenerate the published record")
    mode.add_argument("--show", action="store_true", help="print a fresh record")
    args = parser.parse_args()
    sample = json.loads((ROOT / "data/analysis.json").read_bytes())["summary"]
    result = replay(args.input, sample, ROOT / "data/raw")
    payload = json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.show:
        print(payload, end="")
    elif args.write:
        RESULT.write_text(payload, encoding="utf-8")
    elif payload != RESULT.read_text(encoding="utf-8"):
        raise SystemExit("Published wording record differs")
    else:
        print(json.dumps(result["summary"], indent=2))


if __name__ == "__main__":
    main()
