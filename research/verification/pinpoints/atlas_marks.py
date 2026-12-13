"""Check the Atlas identifiers and their visible labels against the dated XML."""
import argparse
from collections import Counter, defaultdict
from contextlib import closing
import csv
from functools import partial
import gzip
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tests"))
from pinpoints import ATLAS, LABELS, LEG, STUDY, require, serial
from title_marks import LEVELS, X, TitleEvidence, sensitivity

DATA = ROOT / "data"


def text(node):
    return " ".join("".join(node.itertext()).split())


def checked_document(folder, receipt, url):
    raw = gzip.decompress((folder / receipt["file"]).read_bytes())
    require(sha256(raw).hexdigest() == receipt["sha256"] and receipt["url"] == url
            and receipt["http"] == 200, "Check the amendment source " + url)
    return raw


def compare_print(raw, pages):
    """Check both extractors, keeping punctuation and case but removing whitespace."""
    import pypdf
    import pypdfium2

    first = pypdf.PdfReader(BytesIO(raw))
    with closing(pypdfium2.PdfDocument(raw)) as second:
        require(len(first.pages) == len(second) == 24, "Check the SI 2023/105 print file")
        for page, passages in pages.items():
            with closing(second[page - 1]) as sheet, closing(sheet.get_textpage()) as target:
                for data in (first.pages[page - 1].extract_text(), target.get_text_bounded()):
                    compact = "".join(data.split())
                    for phrase in passages:
                        require(compact.count("".join(phrase.split())) == 1, f"Check SI 2023/105, p {page}")


def amendments(check_print, notes):
    """Check the instructions in their as-made or enacted form."""
    folder = STUDY / "laws"
    inputs = json.loads((folder / "manifest.json").read_bytes())

    def extract(name, address, evidence):
        receipt = inputs[name + ".xml"]
        root = ET.fromstring(checked_document(folder, receipt, LEG + address + "/data.xml"))
        for space in root.iter(X + "Character"):
            if space.get("Name") == "NonBreakingSpace":
                space.text = " "
        for label, phrase in evidence.items():
            node, = root.findall(f".//*[@id='{label}']")
            require(phrase in text(node), "Check the amendment at " + label)
        return root

    rule = extract("commence", "uksi/2023/105/rule/1/made", {"rule-1-1": "come into force on 6th April 2023"})
    opening = [text(rule.find(f".//*[@id='rule-1-{i}']")).removeprefix(str(i)).strip() for i in range(1, 5)]
    require(opening[0] == opening[1] and "paragraphs (2) and (3)" in opening[0]
            and "rule 24" in opening[2] and "rule 33" in opening[3], "Review the two commencement paragraphs")
    changes = {10: ("19.7", "19.9"), 15: ("19.9", "19.14"), 16: ("19.9A", "19.15"),
               17: ("19.9B", "19.16"), 18: ("19.9C", "19.17")}
    phrases = {n: f"Rule {old} is renumbered as rule {new}" for n, (old, new) in changes.items()}
    extract("renumber", "uksi/2023/105/rule/12/made", {f"rule-12-{n}": p for n, p in phrases.items()})
    printing = STUDY / "print"
    pdf = json.loads((printing / "manifest.json").read_bytes())["rules.pdf"]
    raw = checked_document(printing, pdf, LEG + "uksi/2023/105/pdfs/uksi_20230105_en.pdf")
    if check_print:
        compare_print(raw, {1: [f"({i}) {p}" for i, p in enumerate(opening, 1)],
                            6: [f"({i}) {phrases[i]}" for i in (10, 15, 16)],
                            7: [f"({i}) {phrases[i]}" for i in (17, 18)]})
    extract("scotland", "ukpga/2018/12/schedule/19/paragraph/311/enacted", {
        "schedule-19-paragraph-311-1": "Regulation 2 (interpretation)",
        "schedule-19-paragraph-311-3": "For paragraph (3) substitute— 3A",
    })
    extract("tax", "uksi/2013/1126/article/2/made", {
        "article-2-1": "In section 343 of the Income Tax (Earnings and Pensions) Act 2003",
        "article-2-2": "After item 1 insert— 1A Trainee registration fee",
    })
    extract("companies", "ukpga/2015/15/schedule/4/paragraph/37/enacted", {
        "schedule-4-paragraph-37-1": "Section (A) of Part 2 of Schedule 2",
        "schedule-4-paragraph-37-2": "In paragraph 25",
        "schedule-4-paragraph-37-2-b": "after paragraph (k) insert— l Schedule 3 to the Consumer Rights Act 2015",
    })
    linked = [url for url, note in notes.items() if note["replacement_match"]]
    require(linked == [LEG + "ukpga/1984/27/section/22/2025-01-01#section-22-1-b-ii"],
            "Review the incoming title and substitution reference")
    words = notes[linked[0]]["replacement_words"]
    scenic = extract("scenic", "ssi/2010/460/article/3/made", {
        "article-3": "In section 22(1)(b)(ii) (Traffic regulation for special areas in the countryside)"
    })
    require(f'for the words from “under” to “1972” substitute “{words}”' in text(scenic.find(".//*[@id='article-3']")),
            "Recheck the exact replacement in SSI 2010/460")
    return sha256(serial({**inputs, "rules.pdf": pdf})).hexdigest()


def rendered_label(origin, part, path):
    """Construct the caption from printed numbers, independently of fragment syntax."""
    numbers = [text(n.find(X + "Pnumber")).removesuffix(".") for n in reversed(path) if n.tag in LEVELS]
    fields = origin.split("/")[3:]
    require(fields[-1] == numbers[0] and all(numbers), "Check the printed provision " + origin)
    printed = "-".join(fields[:-1] + numbers)
    marker = part.get("id")
    label = ", ".join(k + " " + v for k, v in zip(fields[::2], fields[1::2]))
    label += "".join(f"({number})" for number in numbers[1:])
    if origin.startswith("ukpga/2006/46/schedule/2/"):
        chapter, = [node for node in path if node.tag == X + "Chapter"]
        require(text(chapter.find(X + "Title")) == "(A) UNITED KINGDOM", "Check the Companies Act heading")
        label = "Schedule 2, Part 2 (A), paragraph " + label.split("paragraph ")[1]
        return label, "section heading" if printed == marker else "heading and identifier"
    if marker == printed:
        return label, ""
    if marker in {"section-3B-1-cn1", "section-502-1-dn1"}:
        added = {n.get("ChangeId") for n in part.find(X + "Pnumber").iter(X + "Addition")}
        old, = [n for n in path[1] if n.get("id") == printed]
        removed = {n.get("SubstitutionRef") for n in old.find(X + "Pnumber").iter(X + "Repeal")}
        require((added & removed) - {None}, "Check the substitution " + marker)
        label += ", substituted wording"
    if marker == "section-343-2-4":
        label = f"section {numbers[0]}({numbers[1]}), table entry {numbers[2]}"
    return label, "identifier"


def inspect(raw, expected, captions=None, exceptions=None, title_check=None):
    root = ET.fromstring(raw)
    markers = {label for _, label in expected}
    all_hits = defaultdict(list)
    parents = {}
    valid = set()
    for node in root.iter():
        parents.update((child, node) for child in node)
        marker = node.get("id")
        if marker not in markers:
            continue
        all_hits[marker].append(node)
        path = [node]
        while path[-1] in parents:
            path.append(parents[path[-1]])
        if any(n.tag in {X + "Versions", X + "BlockAmendment", X + "BlockExtract"} for n in path):
            continue
        p1 = next((n for n in path if n.tag == X + "P1"), None)
        if p1 is None:
            continue
        origin = p1.get("IdURI", "").partition("/id/")[2]
        if (origin, marker) not in expected:
            continue
        valid.add((origin, marker))
        if captions is not None:
            url = LEG + origin + "/2025-01-01#" + marker
            label, reason = rendered_label(origin, node, path)
            require(captions.setdefault(url, label) == label, "Competing captions " + url)
            if reason:
                exceptions[url] = reason
    require(expected <= valid, f"Missing parent or child {sorted(expected - valid)}")
    if title_check:
        title_check(root, parents)

    def place(part):
        here = part
        extent = ""
        version = ""
        while here is not None:
            if not extent and here.get("RestrictExtent"):
                extent = here.get("RestrictExtent")
            if here.tag.endswith("}Version"):
                version = here.get("id", "")
            here = parents.get(here)
        line = " ".join(" ".join(part.itertext()).split())
        opening = line if len(line) <= 100 else line[:100].rsplit(" ", 1)[0] + "…"
        return dict(extent=extent, version=version, text_sha256=sha256(line.encode()).hexdigest(),
                    opening=opening)

    return {label: [place(n) for n in nodes] for label, nodes in all_hits.items() if len(nodes) > 1}


def analyse(check_print):
    with (DATA / "instruments.csv").open(encoding="utf-8") as file:
        registers = {row["id"]: row for row in csv.DictReader(file)}
    expected = defaultdict(set)
    counts = Counter()
    passages = json.loads((DATA / "passages.json").read_bytes())["passages"]
    titles = TitleEvidence(passages, registers)
    for hit in passages:
        key, origin, marker = hit["source"], hit["origin"], hit["anchor"]
        require(origin.startswith(key + "/") and marker, "Check Atlas origin " + origin)
        counts[LEG + origin + "/2025-01-01#" + marker] += 1
        expected[key].add((origin, marker))
    collisions = {}
    digests = {}
    captions = {}
    exceptions = {}
    for key, labels in sorted(expected.items()):
        row = registers[key]
        raw = gzip.decompress((DATA / "raw" / (key.replace("/", "-") + ".xml.gz")).read_bytes())
        digests[key] = sha256(raw).hexdigest()
        require(digests[key] == row["sha256"] and row["source"] == LEG + key + "/2025-01-01/data.xml",
                "Wrong instrument or version " + key)
        repeated = inspect(raw, labels, captions, exceptions, partial(titles.check, key))
        for label, positions in repeated.items():
            origin, = {p for p, m in labels if m == label}
            collisions[LEG + origin + "/2025-01-01#" + label] = positions
    require(counts.keys() == captions.keys(), "Uncaptioned Atlas address")
    overrides = {url: captions[url] for url in exceptions}
    effects = sensitivity(passages, titles.notes, json.loads((DATA / "analysis.json").read_bytes())["graph"])
    result = dict(instruments=len(expected), destinations=len(counts), occurrences=sum(counts.values()),
                  matches=collisions, inventory_sha256=sha256(serial(counts)).hexdigest(),
                  instruments_sha256=sha256(serial(digests)).hexdigest(),
                  amendments_sha256=amendments(check_print, titles.notes), overrides=Counter(exceptions.values()),
                  repeals_sha256=sha256(serial(titles.notes)).hexdigest(),
                  sensitivity_sha256=sha256(serial(effects)).hexdigest(),
                  overrides_sha256=sha256(serial(overrides)).hexdigest(),
                  captions_sha256=sha256(serial(captions)).hexdigest())
    return {ATLAS: result, LABELS: overrides, STUDY / "repeals.json": titles.notes,
            STUDY / "sensitivity.json": effects}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--print", action="store_true", help="Recompare the SI 2023/105 PDF using two readers")
    args = parser.parse_args()
    files = analyse(args.print)
    for path, content in files.items():
        if args.write:
            path.write_bytes(serial(content))
        require(path.read_bytes() == serial(content), "Atlas evidence changed in " + path.name)
    result, overrides = files[ATLAS], files[LABELS]
    print(result["destinations"], "XML addresses,", len(result["matches"]), "repeated,",
          len(overrides), "caption overrides")
