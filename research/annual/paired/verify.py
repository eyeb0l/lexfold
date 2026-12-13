"""Replay the ten Welsh texts and six Northern Ireland controls offline."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import datetime
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
ANNUAL = HERE.parent
LEG = "{http://www.legislation.gov.uk/namespaces/legislation}"
DC = "{http://purl.org/dc/elements/1.1/}"
SITE = "https://www.legislation.gov.uk/"
OMIT = {LEG + name for name in ("BlockAmendment", "BlockExtract", "Tabular", "Table", "Footnote")}
LEVELS = {LEG + f"P{i}" for i in range(1, 8)}
PARTS = ("section", "subsection")
DECISIONS = HERE / "decisions.json"
PREFIXES = ("amendments", "other_section")
RESULT = HERE / "results.json"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_capture(folder, manifest, key, url, suffix):
    rec = manifest[key]
    require(rec["http"] == 200 and rec["file"] == key.replace("/", "-") + suffix
            and rec["url"] == url, f"{key} capture identity")
    require(datetime.fromisoformat(rec["observed"]).utcoffset() is not None, f"{key} capture time")
    raw = gzip.decompress((folder / rec["file"]).read_bytes())
    require(sha256(raw).hexdigest() == rec["sha256"], f"{key} checksum")
    return raw


def check_document(raw, key, title, lang):
    root = ET.fromstring(raw)
    url = "http://www.legislation.gov.uk/" + key
    require(root.tag == LEG + "Legislation" and root.get("DocumentURI") == url
            and root.findtext(".//" + DC + "identifier") == url
            and root.findtext(".//" + DC + "title") == title, f"{key} document identity")
    # Northern Ireland's files omit dc:language. Do not invent a positive declaration.
    require(root.findtext(".//" + DC + "language") == lang, f"{key} language")
    bodies = root.findall(f"{LEG}Primary/{LEG}Body")
    require(len(bodies) == 1, f"{key} primary body")
    return bodies[0], sum(1 for _ in root.iter(LEG + "InternalLink"))


def words(element):
    return " ".join("".join(element.itertext()).replace("\u200d", "").split())


def index(body):
    """Use the printed path, not the position among siblings or their XML depth."""
    labels = {}
    texts = defaultdict(list)

    def visit(node, path):
        if node.tag in OMIT:
            return
        if node.tag in LEVELS:
            numbers = node.findall(LEG + "Pnumber")
            require(len(numbers) == 1 and words(numbers[0]), "Missing or duplicate printed number")
            path = path + (words(numbers[0]),)
            addr = "-".join(path)
            require(node.get("id") == "section-" + addr, f"Number and identifier differ at {addr}")
            require(addr not in labels, f"Repeated address {addr}")
            labels[addr] = node.tag[len(LEG):]
        if node.tag == LEG + "Text":
            require(path and not any(c.tag in OMIT or c.tag in LEVELS for c in node.iter()),
                    "Unexpected nesting of provision text")
            texts["-".join(path)].append(words(node))
            return
        for child in node:
            visit(child, path)

    visit(body, ())
    require(labels, "No numbered provisions")
    return labels, texts


def expressions(lang, simple=False):
    """One head per explicit unit. Keep immediately adjacent parenthesised suffixes."""
    if lang == "en":
        unit = ("section", "subsection") if simple else ("sections?", "sub-?sections?")
    else:
        unit = ("adran", "is-adran") if simple else ("adran(?:nau)?", "is-adran(?:nau)?")
    patterns = {}
    for kind, term, number in zip(PARTS, unit, (r"\s+[0-9]+(?!\w)", r"\s*\([0-9]+\)")):
        patterns[kind] = re.compile(
            r"(?<![\w-])" + term + "(" + number + r"(?:\([a-z0-9]+\))*)", re.I
        )
    return patterns


def heads(texts, lang, simple=False):
    output = {kind: {} for kind in PARTS}
    for kind, pattern in expressions(lang, simple).items():
        for addr, spans in texts.items():
            hits = [m.group(1).strip() for span in spans for m in pattern.finditer(span)]
            if hits:
                output[kind][addr] = hits
    return output


def differences(first, second):
    """Retain order-only cases. A set would lose a repeated item."""
    result = []
    for kind in PARTS:
        for a in sorted(first[kind].keys() | second[kind].keys()):
            left, right = first[kind].get(a, []), second[kind].get(a, [])
            if left != right:
                result.append(dict(address=a, kind=kind, en=left, cy=right,
                                   order_only=Counter(left) == Counter(right)))
    return result


def definition_pairs(spans, lang):
    """Only for the three reviewed lists. Both texts print both terms."""
    records = {}
    for span in spans:
        refs = heads({"x": [span]}, lang)["section"].get("x")
        if refs:
            # One English gloss ends with a left double quotation mark.
            terms = re.findall("“([^“”]+)[“”]", span)[:2]
            require(len(terms) in (0, 2), "Incomplete bilingual heading")
            label = tuple(terms if lang == "en" else reversed(terms))
            require(label not in records, "Repeated or unlabelled definition")
            records[label] = refs
    return records


def check_order(english, welsh):
    left = definition_pairs(english, "en")
    right = definition_pairs(welsh, "cy")
    require(left == right and left, "A section number has moved to a different expression")
    return [{"terms": list(terms), "heads": refs} for terms, refs in left.items()]


def decision(act, address, decisions, used):
    readings = []
    for group in PREFIXES:
        for prefix, target in decisions[group].get(act, {}).items():
            if address == prefix or address.startswith(prefix + "-"):
                used.add((group, act, prefix))
                readings.append((group, target))
    require(len(readings) < 2, f"{act} {address} conflicting readings")
    return readings[0] if readings else ("enclosing", address.split("-")[0])


def address_of(head):
    return "-".join(re.findall("[a-zA-Z0-9]+", head))


def classify(act, head, source, labels, decisions, used):
    group, where = decision(act, source, decisions, used)
    # Test the tempting mechanical rule BEFORE consulting the assigned destination.
    label = address_of(head)
    first = label.split("-")[0]
    home = source.split("-")[0]
    guessed = f"{home}-{first}"
    full = f"{home}-{label}"
    answer = dict(reading=group, destination=where, enclosing_number_exists=labels.get(guessed) == "P2",
                  enclosing_full_id_exists=full in labels)
    if group == "amendments":
        return answer
    intended = f"{where}-{label}"
    require(labels.get(f"{where}-{first}") == "P2", f"{act} missing subsection {intended}")
    answer["destination"] = intended
    if intended not in labels:
        require(act == "asc/2025/5" and
                (source, intended) in {("7-4-a", "7-5-a-i"), ("7-4-b", "7-5-a-ii")},
                f"{act} unchecked suffix {source} to {intended}")
        answer["formula_list"] = True
    return answer


def check_formula(body, lang):
    node = body.find(".//" + LEG + "P2[@id='section-7-5']")
    require(node is not None, "Missing section 7(5)")
    lists = node.findall("/".join(LEG + t for t in ("P2para", "Formula", "Where", "Para", "OrderedList")))
    require(len(lists) == 1 and lists[0].get("Type") == "alpha", "Missing formula alphabetic list")
    items = lists[0].findall(LEG + "ListItem")
    require(len(items) == 2 and "£X" in words(items[0]), "Unrecognised variable")
    inner = items[0].findall(f"{LEG}Para/{LEG}OrderedList")
    require(len(inner) == 1 and inner[0].get("Type") == "roman", "Missing formula roman list")
    rows = inner[0].findall(LEG + "ListItem")
    require(len(rows) == 2, "Wrong number of formula factors")
    for row, part, amount in zip(rows, ("(4)(a)", "(4)(b)"), ("£10", "£1000")):
        require(heads({"x": [words(row)]}, lang)["subsection"] == {"x": [part]}
                and re.findall(r"£[0-9]+", words(row)) == [amount], "Recheck formula pairing")


def study(act, docs, decisions, used):
    first, texts = index(docs["en"])
    current = heads(texts, "en")
    simple = heads(texts, "en", True)
    result = {"numbered_addresses": len(first)}
    if act.startswith("asc/"):
        other, welsh = index(docs["cy"])
        require(first == other, f"{act} unpaired structural addresses")
        translated = heads(welsh, "cy")
        result["simple_differences"] = differences(simple, heads(welsh, "cy", True))
        result["differences"] = differences(current, translated)
        require(all(r["order_only"] for r in result["differences"]), f"{act} changed number or multiplicity")
        # Check every attachment in document order in the subsection study.
        require(current["subsection"] == translated["subsection"], f"{act} subsection order changed")
        for row in result["differences"]:
            a = row["address"]
            row["paired_terms"] = check_order(texts[a], welsh[a])
        address, target = decisions["section_examples"][act]
        require(current["section"].get(address) == translated["section"].get(address) == [target]
                and address_of(target) in first, f"{act} section example")
        result["section_example"] = [address, target]
    if act == "asc/2025/5":
        for lang, body in docs.items():
            check_formula(body, lang)
    # A single copy suffices for the paired data. The order exceptions above
    # allow the full Welsh lists of heads to be reconstructed.
    result["section_heads"] = current["section"]
    rows = {}
    counts = Counter()
    counts["section_heads"] = sum(map(len, current["section"].values()))
    for a, ls in current["subsection"].items():
        rows[a] = []
        for h in ls:
            row = classify(act, h, a, first, decisions, used)
            rows[a].append({"head": h, **row})
            good = row["reading"] == "enclosing"
            counts["subsection_heads"] += 1
            counts[row["reading"]] += 1
            if row["reading"] != "amendments":
                counts["within_act"] += 1
            if row["enclosing_number_exists"]:
                counts["number_found"] += 1
                counts["number_wrong"] += int(not good)
            if row["enclosing_full_id_exists"]:
                counts["full_id_found"] += 1
                counts["full_id_wrong"] += int(not good)
            if row.get("formula_list"):
                counts["formula_list"] += 1
    result["subsection_readings"] = rows
    result["counts"] = dict(counts)
    return result


def replay():
    decisions = json.loads(DECISIONS.read_text(encoding="utf-8"))
    used = set()
    register = runpy.run_path(str(ANNUAL / "register.py"))
    registers = ANNUAL / "registers"
    evidence = ANNUAL / "evidence"
    feeds = json.loads((registers / "manifest.json").read_text())
    manifest = json.loads((evidence / "manifest.json").read_text())
    sources = {}
    results = {}
    totals = {}
    for series, size in (("asc", 5), ("nia", 6)):
        key = f"{series}/2025"
        raw = read_capture(registers, feeds, key, register["register_url"](key), ".atom.gz")
        sources[key] = feeds[key]
        entries = register["parse"](raw, key)
        require(len(entries) == size, f"{key} check frame")
        counts = Counter()
        for entry in entries:
            act = entry["id"]
            docs = {}
            for j, title in enumerate(entry["titles"]):
                lang = ("en", "cy")[j]
                name = act + "/enacted" + ("/welsh" if j else "")
                raw = read_capture(evidence, manifest, name, SITE + name + "/data.xml", ".xml.gz")
                body, links = check_document(raw, name, title, lang if series == "asc" else None)
                require(links == 0, f"{name} no longer a zero-link control")
                docs[lang] = body
                sources[name] = {**manifest[name], "title": title, "internal_links": links}
            result = study(act, docs, decisions, used)
            results[act] = result
            counts.update(result["counts"])
        totals[series] = dict(counts)
    expected = {(g, act, k) for g in PREFIXES for act, paths in decisions[g].items() for k in paths}
    require(used == expected, "Stale context readings")
    require(set(decisions["section_examples"]) == {k for k in results if k.startswith("asc/")},
            "Unpaired examples")
    return {
        "study": "Which subsection (3)?",
        "edition": "2025 as enacted, captured 13 December 2026",
        "unit": "First numeric expression after a named unit in main-body Text. One count per language pair for asc.",
        "limits": "Section heads include other Acts. Subsection readings are editorial. No scope, effect or translation test.",
        "key": "Address 10-2 means section 10(2). A section head is unclassified except for the five selected examples. "
               "The number test looks only at the first subsection number. The full id test includes any adjacent suffix. "
               "Both guess the enclosing section. The Welsh section list is the English list amended by differences.",
        "decisions_sha256": sha256(DECISIONS.read_bytes()).hexdigest(),
        "sources": sources, "totals": totals, "acts": results,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true", help="replace the local result after review")
    args = parser.parse_args()
    data = replay()
    if args.record:
        RESULT.write_text(json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
                          encoding="utf-8")
    else:
        require(data == json.loads(RESULT.read_text(encoding="utf-8")), "Changed replay. Inspect before recording.")
    print(json.dumps(data["totals"], sort_keys=True))


if __name__ == "__main__":
    main()
