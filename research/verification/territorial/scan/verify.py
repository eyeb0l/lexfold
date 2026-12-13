"""Check single-target textual amendment notes against the original 2025 CLML offline."""

import argparse
from collections import Counter, defaultdict
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from repeated.census import DATA, DAY, LEG as L, QUOTES, SITE, check, source, words  # noqa: E402
import readings  # noqa: E402

SEED = ("ukpga/2003/1", "675")
MARKER = {"inserted": "Addition", "omitted": "CommentaryRef", "substituted": "Substitution"}
NUMBER = r"[A-Z]*[0-9]+[A-Z0-9]*"
OPENING = rf"Words? in s\. ({NUMBER})\(({NUMBER})\) (inserted|omitted|substituted)"
CHALLENGE = re.compile(OPENING + r" (?=\(|by\b)")
PREFIX = re.compile(
    OPENING + r"(?: \((?:[0-9]{1,2}\.[0-9]{1,2}\.[0-9]{4}|coming into force in accordance with "
    r"reg\. 1\(1\) of the amending Rule)\))? by(?: virtue of)?"
)
ID = SITE + "id/"


class Exclude(Exception):
    """First failed eligibility check, recorded once per note."""


def require(condition, reason):
    if not condition:
        raise Exclude(reason)


def clean(n):
    return not (n.text or "").strip() and not any((c.tail or "").strip() for c in n)


def target(note, challenge=False):
    require(len(note) == 1 and clean(note) and note[0].tag == L + "Para"
            and len(note[0]) == 1 and clean(note[0]) and note[0][0].tag == L + "Text", "wording")
    text = note[0][0]
    match = (CHALLENGE.match if challenge else PREFIX.fullmatch)(" ".join((text.text or "").split()))
    require(match, "wording")
    return match.groups()


def direction(text):
    """The citation must follow the completed target. Never parse it for a destination."""
    require(len(text) >= 2 and text[0].tag == L + "Citation", "citation")
    cite, *pins = text
    base = cite.get("URI", "")
    require(cite.get("id") and re.fullmatch(re.escape(ID) + r"[a-z]+/[0-9]{4}/[0-9]+", base)
            and all(not len(n) and words(n) for n in text)
            and all(re.fullmatch(r"[,;]?\s*(?:and)?", (n.tail or "").strip()) for n in text[:-1])
            and (text[-1].tail or "").strip() in ("", ".")
            and all(n.tag == L + "CitationSubRef" and n.get("CitationRef") == cite.get("id")
                    and n.get("URI", "").startswith(base + "/") for n in pins), "citation")
    refs = [n.get("URI") for n in pins if n.get("Operative") == "true"]
    require(len(refs) == 1, "citation")
    return refs[0].removeprefix(ID)


def links(n):
    yield from n.get("CommentaryRef", "").split()
    if n.tag == L + "CommentaryRef":
        yield from n.get("Ref", "").split()


def number(n):
    nums = n.findall(L + "Pnumber")
    return words(nums[0]) if len(nums) == 1 else ""


def outside(para, lst):
    i = list(para).index(lst)
    require(i and lst.get("Class") == "Definition", "unresolved")
    p = para[i - 1]
    require(p.tag == L + "P2" and clean(p) and not (p.tail or "").strip()
            and [n.tag for n in p] == [L + "Pnumber", L + "P2para"]
            and clean(p[1]) and len(p[1]) == 1 and p[1][0].tag == L + "Text"
            and not any(n.tag in QUOTES for n in p.iter())
            and words(p[1][0]).endswith(("—", "–", ":"))
            and any(c.isalnum() for c in words(p[1][0])), "unresolved")
    return p


class Locations:
    def __init__(self, root, key):
        self.key = key
        self.parents = {c: p for p in root.iter() for c in p}
        self.ids, self.uris, self.refs = Counter(), Counter(), defaultdict(list)
        self.sections, self.subsections = defaultdict(list), defaultdict(list)
        self.variants = set()
        for n in root.iter():
            for ref in links(n):
                self.refs[ref].append(n)
            if n.get("id"):
                self.ids[n.get("id")] += 1
            for attr in ("DocumentURI", "IdURI"):
                if n.get(attr):
                    self.uris[n.get(attr)] += 1
            if n.tag != L + "P1":
                continue
            path = self.path(n)
            if not self.main(path):
                continue
            self.sections[number(n)].append(n)
            for sub in n.findall(L + "P1para/" + L + "P2"):
                self.subsections[n, number(sub)].append(sub)
            if (any(e.get("AltVersionRefs") or e.get("Concurrent") in ("true", "1") or e.get("Extent")
                    for e in (*path, *n.iter()))
                    or any(e is not n and e.get("RestrictExtent") for e in n.iter())):
                self.variants.add(n)

    def path(self, n):
        path = [n]
        while path[-1] in self.parents:
            path.append(self.parents[path[-1]])
        return path[::-1]

    @staticmethod
    def main(path):
        return ([n.tag for n in path[1:3]] == [L + "Primary", L + "Body"]
                and not any(n.tag in QUOTES for n in path))

    def validate(self, sec, sub):
        sections = self.sections[sec]
        require(len(sections) == 1, "section")
        p1, = sections
        require(p1 not in self.variants, "variant")
        subs = self.subsections[p1, sub]
        require(len(subs) == 1, "subsection")
        for n, suffix in ((p1, sec), (subs[0], f"{sec}/{sub}")):
            path = self.key + "/section/" + suffix
            identifier = "section-" + suffix.replace("/", "-")
            uri = SITE + path + "/" + DAY
            require(n.get("id") == identifier and self.ids[identifier] == 1
                    and n.get("DocumentURI") == uri and self.uris[uri] == 1
                    and n.get("IdURI") == ID + path and self.uris[ID + path] == 1, "address")
        return p1, subs[0]

    def position(self, path):
        sections = [n for n in path if n.tag == L + "P1"]
        require(len(sections) == 1, "unresolved")
        p1, = sections
        rest = path[path.index(p1) + 1:]
        require(len(rest) >= 5 and rest[0].tag == L + "P1para"
                and any(n.tag == L + "Text" for n in rest[3:]), "unresolved")
        para, block, child = rest[:3]
        if block.tag == L + "P2" and child.tag == L + "P2para":
            p2, where = block, "inside"
        elif block.tag == L + "UnorderedList" and child.tag == L + "ListItem":
            p2, where = outside(para, block), "outside"
        else:
            raise Exclude("unresolved")
        require(not any(n.tag == L + "P2" for n in rest[2:]), "unresolved")
        pair = number(p1), number(p2)
        require(self.validate(*pair) == (p1, p2), "address")
        return (*pair, where)

    def compare(self, ref, sec, sub, op):
        require(ref and self.ids[ref] == 1, "note_id")
        sites = self.refs[ref]
        require(sites, "unlinked")
        attr = "Ref" if op == "omitted" else "CommentaryRef"
        require(all(n.tag == L + MARKER[op] and n.get(attr) == ref and list(links(n)) == [ref]
                    for n in sites), "marker")
        paths = [self.path(n) for n in sites]
        require(all(self.main(path) for path in paths), "non_body")
        self.validate(sec, sub)
        positions = Counter(self.position(path) for path in paths)
        if len(positions) > 1:
            verdict = "mixed"
        else:
            (s, m, where), = positions
            verdict = "section_disagrees" if s != sec else "subsection_disagrees" if m != sub else where
        return verdict, [[s, m, where, count] for (s, m, where), count in sorted(positions.items())]


def classify(note, index, challenge=False):
    ref = note.get("id")
    row = {"instrument": index.key, "note": ref}
    try:
        sec, sub, op = target(note, challenge)
        row.update(section=sec, subsection=sub, operation=op)
        if not challenge:
            row["direction"] = direction(note[0][0])
        row["result"], row["sites"] = index.compare(ref, sec, sub, op)
    except Exclude as error:
        row["excluded"] = str(error)
    return row


def scan(root, key):
    index = Locations(root, key)
    held = {ref for sec in index.sections.get(SEED[1], []) if key == SEED[0]
            for n in sec.iter() for ref in links(n)}
    for note in root.iter(L + "Commentary"):
        if note.get("Type") != "F":
            continue
        row = classify(note, index)
        if row["note"] in held or (key, row.get("section")) == SEED:
            row["seed"] = True
        elif row.get("excluded") in ("wording", "citation"):
            other = classify(note, index, challenge=True)
            if (key, other.get("section")) == SEED:
                row["seed"] = True
            elif "section" in other:
                row["challenge"] = other
        yield row


def summary(rows):
    selected = [r for r in rows if "result" in r]
    notes = Counter(r["result"] for r in selected)
    exclusions = Counter(r["excluded"] for r in rows if "excluded" in r)
    check(sum(notes.values()) + sum(exclusions.values()) == len(rows), "Accounting for F notes")
    return {"F": len(rows), "excluded": exclusions, "compared": len(selected),
            "documents": len({r["instrument"] for r in selected}), "notes": notes,
            "operations": Counter(r["operation"] for r in selected),
            "marks": {k: sum(n for r in selected if r["result"] == k for *_, n in r["sites"]) for k in notes},
            "documents_by_result": {k: len({r["instrument"] for r in selected if r["result"] == k})
                                    for k in notes}}


def digest(design, record):
    value = sha256((HERE / design).read_bytes()).hexdigest()
    check((HERE / record).read_text() == f"{value}  {design}\n", "Protocol digest")
    return value


def study():
    items = json.loads((DATA / "analysis.json").read_bytes())["summary"]
    files = {i["id"].replace("/", "-") + ".xml.gz": i for i in items}
    check(len(files) == len(items) == 61 and set(files) == {p.name for p in (DATA / "raw").glob("*.xml.gz")},
          "Expected the original 61 files")
    rows, texts = [], {}
    for name, item in sorted(files.items()):
        root = source(item, gzip.decompress((DATA / "raw" / name).read_bytes()))
        rows.extend(scan(root, item["id"]))
        if item["id"] in readings.CASES:
            texts[item["id"]] = root
    held = [r for r in rows if r.get("seed")]
    new = [r for r in rows if not r.get("seed")]
    table = "".join(json.dumps(r, sort_keys=True) + "\n" for r in rows)
    extra = [r["challenge"] for r in new if "challenge" in r]
    flags = [r for r in extra if r.get("result") not in (None, "inside", "outside")]
    mixed = [r for r in new if r.get("result") == "mixed"]
    return {"edition": DAY, "documents": len(files), "F": len(rows),
            "protocol_sha256": digest("protocol.md", "before.sha256"),
            "rows_sha256": sha256(table.encode()).hexdigest(), "independent": summary(new),
            "seed": summary(held), "seed_rows": held,
            "review": [r for r in new if r.get("result") not in (None, "inside")],
            "challenge": {"protocol_sha256": digest("challenge.md", "challenge.sha256"),
                          "from_exclusion": Counter(r["excluded"] for r in new if "challenge" in r),
                          "counts": summary(extra), "review": flags},
            "readings": readings.compare(texts, mixed, flags)}, table


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true", help="replace the reviewed summary")
    mode.add_argument("--list", action="store_true", help="print one JSON line per F note")
    mode.add_argument("--pdf", action="store_true", help="extract the correction slip with pypdf")
    args = parser.parse_args()
    if args.pdf:
        readings.pdf()
        return
    results, table = study()
    path = HERE / "results.json"
    data = (json.dumps(results, indent=2, sort_keys=True) + "\n").encode()
    if args.write:
        path.write_bytes(data)
    else:
        check(path.read_bytes() == data, "F note results changed")
    if args.list:
        print(table, end="")
    else:
        for name, record in (("Seed", results["seed"]), ("Independent", results["independent"]),
                             ("Challenge", results["challenge"]["counts"])):
            print(name, record["compared"], dict(record["notes"]))


if __name__ == "__main__":
    main()
