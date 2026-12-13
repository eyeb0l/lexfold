"""Census of repeated provision addresses in the frozen CLML, with no requests."""

import argparse
from collections import Counter, defaultdict
import gzip
from hashlib import sha256
import json
from pathlib import Path
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[2] / "data"
DAY = "2025-01-01"
SITE = "http://www.legislation.gov.uk/"
LEG = "{http://www.legislation.gov.uk/namespaces/legislation}"
XHTML = "{http://www.w3.org/1999/xhtml}"
LEVELS = {LEG + f"P{k}" for k in range(1, 8)}
QUOTES = {LEG + k for k in ("BlockAmendment", "InlineAmendment", "BlockExtract")}
SKIP = QUOTES | {LEG + k for k in ("CommentaryRef", "FootnoteRef", "MarginNoteRef")}
BLOCKS = {LEG + k for k in ("Text", "AppendText", "Title", "Number", "Pnumber")}
FIELDS = ("id", "IdURI", "DocumentURI", "shortId")


def check(ok, message):
    if not ok:
        raise ValueError(message)


def name(n):
    return n.tag.removeprefix(LEG).replace(XHTML, "x:")


def words(n):
    def parts(e):
        yield e.text or ""
        for child in e:
            if child.tag not in SKIP:
                yield from parts(child)
            yield child.tail or ""
    return " ".join("".join(parts(n)).split())


def body(n):
    """Project text blocks once, omitting the leading mark and embedded amendments."""
    def blocks(e):
        if e.tag in SKIP:
            return
        if e.tag in BLOCKS or e.tag in (XHTML + "td", XHTML + "th"):
            if text := words(e):
                yield text
            return
        for child in e:
            yield from blocks(child)
    return "\n".join(t for c in n if c.tag != LEG + "Pnumber" for t in blocks(c))


def sample(text, limit=145):
    flat = " ".join(text.split())
    if len(flat) <= limit:
        return flat
    return flat[:limit].rsplit(" ", 1)[0] + "…"


def repeated(nodes, key):
    groups = defaultdict(list)
    for n in nodes:
        value = key(n)
        if value is not None and value != "":
            groups[value].append(n)
    return [tuple(g) for g in groups.values() if len(g) > 1]


def ancestry(g, p1):
    roots = {p1[n] for n in g}
    if None in roots:
        return "no_p1" if len(roots) == 1 else "partial_p1"
    if len(roots) == 1:
        return "one_p1"
    return "different_p1" if len(roots) == len(g) else "mixed"


def branch(g, contexts, versions):
    """Require direct structural evidence before describing a group as linked."""
    if any(a.tag in QUOTES for n in g for a in contexts[n]):
        return "embedded"
    main = [n for n in g if contexts[n][1].tag in (LEG + "Primary", LEG + "Secondary")]
    if len(main) == len(g):
        return "main"
    if len(main) != 1:
        return "unresolved"
    origins = [a for a in contexts[main[0]] if a.get("Concurrent") == "true"
               and a.get("AltVersionRefs")]
    if len(origins) != 1:
        return "unresolved"
    origin = origins[0]
    for n in g:
        if n is main[0]:
            continue
        path = contexts[n]
        if len(path) < 4 or path[1].tag != LEG + "Versions" or path[2].tag != LEG + "Version":
            return "unresolved"
        version, target = path[2:4]
        if (versions[version.get("id")] != 1 or len(version) != 1
                or origin.get("AltVersionRefs").split().count(version.get("id")) != 1
                or target.tag != origin.tag or target.get("Concurrent") != "true"
                or not target.get("RestrictExtent") or not origin.get("RestrictExtent")
                or target.get("RestrictExtent") != version.get("Description")
                or target.get("RestrictExtent") == origin.get("RestrictExtent")):
            return "unresolved"
    return "linked_versions"


def scan(root):
    parents = {c: n for n in root.iter() for c in n}
    nodes = [n for n in root.iter() if n.tag in LEVELS]
    order = {n: k for k, n in enumerate(nodes, 1)}
    counts = Counter({f"P{k}": 0 for k in range(1, 8)}, nodes=len(nodes))
    contexts, p1, nearest, labels, scope = {}, {}, {}, {}, {}
    for n in nodes:
        chain = [n]
        while chain[-1] in parents:
            chain.append(parents[chain[-1]])
        path = contexts[n] = chain[::-1]
        p1[n] = next((a for a in chain if a.tag == LEG + "P1"), None)
        nearest[n] = next((a for a in chain[1:] if a.tag in LEVELS), None)
        numbers = n.findall(LEG + "Pnumber")
        check(len(numbers) == 1, f"Expected one Pnumber at {order[n]}")
        labels[n] = words(numbers[0])
        zone = scope[n] = "embedded" if any(a.tag in QUOTES for a in path) else name(path[1])
        check(zone in {"Primary", "Secondary", "Versions", "embedded"}, f"New scope {zone}")
        counts[name(n)] += 1
        counts[zone] += 1
        if not labels[n]:
            counts["empty_numbers"] += 1
        if zone == "embedded" and n.get("id"):
            counts["embedded_with_id"] += 1
        for field in FIELDS:
            if n.get(field):
                counts[field] += 1
        if n.get("DocumentURI"):
            check(n.get("DocumentURI").endswith("/" + DAY), "Unexpected date on a provision")

    groups = {field: repeated(nodes, lambda n: n.get(field)) for field in FIELDS}
    # Compare partitions, including every nested node. Do not add totals across keys.
    check(set(groups["id"]) == set(groups["IdURI"]), "id and IdURI no longer agree")
    by_id = {n: g for g in groups["id"] for n in g}
    for g in groups["DocumentURI"]:
        check(g[0] in by_id and all(by_id.get(n) == by_id[g[0]] for n in g),
              "DocumentURI repetition crosses id groups")
    for field, hits in groups.items():
        counts["repeated_" + field] = len(hits)
        counts["occurrences_" + field] = sum(map(len, hits))

    marks = repeated(nodes, lambda n: (parents[n], n.tag, labels[n]) if labels[n] else None)
    marked = {n: g for g in marks for n in g}
    wanted = set()
    notes = defaultdict(list)
    for a in root.iter(LEG + "Commentary"):
        notes[a.get("id")].append(a)
    used_notes = {}

    def describe(g):
        wanted.update(g)
        return {"positions": [order[n] for n in g], "p1": ancestry(g, p1)}

    versions = Counter(a.get("id") for a in root.findall(f"{LEG}Versions/{LEG}Version"))
    origins, alternatives = set(), set()
    families = []
    for g in groups["id"]:
        role = branch(g, contexts, versions)
        here = [n for n in g if p1[n] is not None]
        within = repeated(here, p1.get)
        check(all(len({n.get("DocumentURI") for n in w}) == 1 and w[0].get("DocumentURI")
                  for w in within), "Within-P1 collision has different or missing dated addresses")
        families.append({**describe(g), "source": role})
        counts[f"{role}.{ancestry(g, p1)}"] += 1
        counts["within_p1"] += len(within)
        if role == "linked_versions":
            for n in g:
                path = contexts[n]
                if path[1].tag == LEG + "Versions":
                    alternatives.add(path[2])
                else:
                    origins.update(a for a in path if a.get("Concurrent") == "true"
                                   and a.get("AltVersionRefs"))
    counts["linked_locations"] = len(origins)
    counts["linked_alternatives"] = len(alternatives)
    other = [describe(g) for g in groups["shortId"]]
    same_number = []
    for g in marks:
        ids = [n.get("id") for n in g]
        match = ("missing_id" if not all(ids) else "distinct_ids" if len(set(ids)) == len(g)
                 else "one_id" if len(set(ids)) == 1 else "partial")
        same_number.append({**describe(g), "ids": match})
        counts["same_number." + match] += 1

    dated = {n for g in groups["DocumentURI"] for n in g}

    def neighbour(g):
        anchor = g[0]
        candidates = (n for n in nodes if n.get("DocumentURI") and n not in dated
                      and n not in contexts[anchor] and scope[n] == scope[anchor])

        def rank(n):
            same_level = n.tag == anchor.tag
            return (p1[n] is not p1[anchor], nearest[n] is not nearest[anchor],
                    not same_level, abs(order[n] - order[anchor]), order[n])
        return min(candidates, key=rank, default=None)

    cases = []
    for g in groups["DocumentURI"]:
        siblings = len({parents[n] for n in g}) == 1
        common = nearest[g[0]] is not None and len({nearest[n] for n in g}) == 1
        relation = "siblings" if siblings else "common_numbered_parent" if common else "other"
        equal = len({labels[n] for n in g}) == 1
        row = {**describe(g), "relation": relation, "same_number": equal}
        if row["p1"] == "one_p1":
            counts[f"within.{relation}.{'same' if equal else 'different'}_number"] += 1
            control = neighbour(g)
            if control is not None:
                wanted.add(control)
                row["neighbour"] = order[control]
        cases.append(row)

    def witness(n):
        path = contexts[n]
        steps = []
        for a in path[1:]:
            # Same-name sibling index, starting at one, independent of the printed number.
            siblings = parents[a].findall(a.tag)
            steps.append(f"{name(a)}[{siblings.index(a) + 1}]")
        text = body(n)
        content = ("empty" if not text else "dots" if set("".join(text.split())) <= {".", "…"}
                   else "words" if any(c.isalnum() for c in text) else "other")
        record = {"position": order[n], "path": "./" + "/".join(steps), "scope": scope[n],
                  "p1": order.get(p1[n]), "parent": order.get(nearest[n]),
                  "numbers": [labels[a] for a in path if a.tag in LEVELS],
                  "number": labels[n], **{k: n.get(k) for k in FIELDS if n.get(k)},
                  "content": content, "opening": sample(text),
                  "body_sha256": sha256(text.encode()).hexdigest()}
        for a in path:
            if a.tag == LEG + "Version":
                record["version"] = a.get("id")
                record["description"] = a.get("Description")
            if a.get("AltVersionRefs") and a.get("Concurrent") == "true":
                record["alternative_refs"] = a.get("AltVersionRefs").split()
            if a.tag in (LEG + "P2group", LEG + "P3group", LEG + "Pblock"):
                title = a.find(LEG + "Title")
                if title is not None:
                    record["heading"] = sample(words(title))
        for attr in ("RestrictExtent", "RestrictStartDate", "RestrictEndDate", "Status"):
            for up, a in enumerate(reversed(path)):
                if a.get(attr):
                    record[attr] = {"value": a.get(attr), "up": up}
                    break
        if n in marked:
            record["same_number_siblings"] = [order[a] for a in marked[n] if a is not n]
        if n in dated:
            changes = []
            refs = {}
            for a in n.iter():
                if a.tag == LEG + "CommentaryRef":
                    refs[a.get("Ref")] = None
                if a.get("CommentaryRef"):
                    refs[a.get("CommentaryRef")] = None
            for a in n.find(LEG + "Pnumber").iter():
                if a.tag != LEG + "Pnumber":
                    changes.append({"type": name(a), **a.attrib})
            if changes:
                record["number_markup"] = changes
            if refs:
                record["subtree_notes"] = list(refs)
                for ref in refs:
                    used_notes[ref] = [sample(words(a), 240) for a in notes[ref]]
        return record

    # Retain the numbered ancestors so a reader can recover each printed path.
    wanted.update(a for n in list(wanted) for a in contexts[n] if a.tag in LEVELS)
    return {"counts": dict(counts), "addresses": families, "dated": cases, "short": other,
            "same_number": same_number, "notes": used_notes,
            "nodes": [witness(n) for n in nodes if n in wanted]}


def source(item, raw):
    key = item["id"]
    check(sha256(raw).hexdigest() == item["sha256"], "Digest mismatch for " + key)
    root = ET.fromstring(raw)
    check(root.tag == LEG + "Legislation" and root.get("IdURI") == SITE + "id/" + key
          and root.get("DocumentURI") == SITE + key + "/" + DAY
          and item["source"] == f"https://www.legislation.gov.uk/{key}/{DAY}/data.xml",
          "Wrong instrument or date for " + key)
    return root


def study():
    items = json.loads((DATA / "analysis.json").read_bytes())["summary"]
    files = {item["id"].replace("/", "-") + ".xml.gz": item for item in items}
    check(len(files) == len(items) == 61 and set(files) == {p.name for p in (DATA / "raw").glob("*.xml.gz")},
          "Expected the 61 frozen documents")
    total, details, cases, controls = Counter(), {}, [], []
    for file, item in sorted(files.items()):
        key = item["id"]
        root = source(item, gzip.decompress((DATA / "raw" / file).read_bytes()))
        record = scan(root)
        record.update({field: item[field] for field in ("source", "sha256")})
        details[key] = record
        total.update(record["counts"])
        index = {x["position"]: x for x in record["nodes"]}
        related = {i: g["positions"] for g in record["addresses"] for i in g["positions"]}
        for group in record["dated"]:
            positions = group["positions"]
            selected = [index[i] for i in positions]
            example = {"instrument": key, **group, "occurrences": selected}
            extra = set(related[positions[0]])
            for n in selected:
                extra.update(n.get("same_number_siblings", []))
            if extra.difference(positions):
                example["other_occurrences"] = [index[i] for i in sorted(extra.difference(positions))]
            if "neighbour" in group:
                example["neighbour"] = index[group["neighbour"]]
            if selected[0]["parent"] and len({n["parent"] for n in selected}) == 1:
                example["parent"] = index[selected[0]["parent"]]["DocumentURI"]
            cases.append(example)
        for group in record["addresses"]:
            first = index[group["positions"][0]]
            if (key, first["id"]) in {("ukpga/1972/70", "section-79"), ("ukpga/1984/27", "section-55")}:
                controls.append({"instrument": key, **group,
                                 "occurrences": [index[i] for i in group["positions"]]})
    summary = {"baseline": DAY, "instruments": len(details), "counts": dict(sorted(total.items())),
               "cases": cases, "version_controls": controls,
               "notes": {k: d["notes"] for k, d in details.items() if d["notes"]}}
    return summary, details


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="replace the two archived results")
    args = parser.parse_args()
    summary, details = study()
    for filename, obj, indent in (("results.json", summary, 2), ("observations.json.gz", details, None)):
        path = HERE / filename
        data = (json.dumps(obj, ensure_ascii=False, indent=indent) + "\n").encode()
        if args.write:
            path.write_bytes(gzip.compress(data, mtime=0) if indent is None else data)
        else:
            saved = path.read_bytes()
            check((gzip.decompress(saved) if indent is None else saved) == data, "Mismatch in " + filename)
    print(json.dumps(summary["counts"], indent=2))


if __name__ == "__main__":
    main()
