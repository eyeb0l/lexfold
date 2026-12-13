"""Challenge the additional six texts and independently recount the 73-text collection."""

import gzip
import json
import shutil
import sys
import unittest
from collections import Counter, defaultdict
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
with patch.object(sys, "path", [str(HERE), str(BASE), *sys.path]), patch.dict(sys.modules):
    for name in ("check", "audit", "register", "certificate", "certificate.projection"):
        sys.modules.pop(name, None)
    import check

L = "{http://www.legislation.gov.uk/namespaces/legislation}"
A = "{http://www.w3.org/2005/Atom}"
OPEN = "{http://a9.com/-/spec/opensearch/1.1/}"
DC = "{http://purl.org/dc/elements/1.1/}"
LINK = L + "InternalLink"
ORIGIN = "http://www.legislation.gov.uk/"
ORIGINAL = json.loads((BASE / "results.json").read_bytes())
SUPPLEMENT = json.loads((HERE / "results.json").read_bytes())
PRIMARY = gzip.decompress((HERE / "registers/primary-2025.atom.gz").read_bytes())


def titles():
    # Construct the comparison in the other direction, starting from both
    # sets of published documents instead of the individual Atom registers.
    names = defaultdict(dict)
    for doc in ORIGINAL["documents"] + SUPPLEMENT["documents"]:
        names[doc["act"]][doc["language"]] = doc["title"]
    return {key: [rows[lang] for lang in ("en", "cy") if lang in rows] for key, rows in names.items()}


class CombinedRegister(unittest.TestCase):
    def test_coverage_and_supplement(self):
        self.assertEqual(check.rebuild(), SUPPLEMENT)
        expected = titles()
        self.assertEqual(check.combined(PRIMARY, expected), expected)
        self.assertEqual(Counter(key.split("/")[0] for key in expected),
                         {"ukpga": 36, "asp": 15, "nia": 6, "asc": 5, "ukla": 2, "ukcm": 4})
        self.assertEqual(sum(map(len, expected.values())), 73)
        self.assertEqual({r["act"]: len(r["links"]) for r in SUPPLEMENT["documents"]}, {
            "ukla/2025/1": 34, "ukla/2025/2": 147, "ukcm/2025/1": 28,
            "ukcm/2025/2": 5, "ukcm/2025/3": 2, "ukcm/2025/4": 218})
        self.assertEqual(SUPPLEMENT["combined"], {
            "links": 19976, "unique": 19976, "literal": 19110, "self": 748, "pair": 4602, "flagged": 54})

    def test_incomplete_and_contradictory_feeds(self):
        for fault in ("short", "duplicate", "different series", "next", "repeated total", "repeated id", "title"):
            root = ET.fromstring(PRIMARY)
            first, second, *_ = root.findall(A + "entry")
            if fault == "short":
                root.remove(second)
            if fault == "duplicate":
                first.find(A + "id").text = second.findtext(A + "id")
            if fault == "different series":
                root.find(".//" + L + "facetType").set("href", ORIGIN + "uksi/2025/data.feed?results-count=100")
            if fault == "next":
                ET.SubElement(root, A + "link", rel="next", href="?page=2")
            if fault == "repeated total":
                ET.SubElement(root, OPEN + "totalResults").text = "67"
            if fault == "repeated id":
                ET.SubElement(first, A + "id").text = first.findtext(A + "id")
            if fault == "title":
                first.find(A + "title").text = "Unrelated Act 2025"
            with self.subTest(fault=fault), self.assertRaises(ValueError):
                check.combined(ET.tostring(root), titles())

    def test_interchanged_or_untranslated_titles(self):
        title_path = A + "entry/" + A + "title/{*}div"
        for change in ("order", "text"):
            root = ET.fromstring(PRIMARY)
            english, welsh = root.find(title_path).findall("{*}span")
            if change == "order":
                english.attrib, welsh.attrib = welsh.attrib, english.attrib
            else:
                welsh.text = english.text
            with self.subTest(change=change), self.assertRaises(ValueError):
                check.combined(ET.tostring(root), titles())

    def test_substitution_of_published_parent_results_fails_before_writing(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            local = root / "primary"
            local.mkdir()
            for source in ("registers", "evidence"):
                shutil.copytree(HERE / source, local / source)
            shutil.copyfile(HERE / "protocol.md", local / "protocol.md")
            shutil.copytree(BASE / "registers", root / "registers")
            output = root / "results.json"
            shutil.copyfile(BASE / "results.json", output)
            with patch.object(check, "HERE", local):
                self.assertEqual(check.rebuild(), SUPPLEMENT)
                for field in ("flags", "digest"):
                    forged = deepcopy(ORIGINAL)
                    if field == "flags":
                        forged["counts"]["all"]["flagged"] = 0
                    else:
                        forged["documents"][0]["sha256"] = "0" * 64
                    output.write_text(json.dumps(forged, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
                    with self.subTest(field=field), self.assertRaises(ValueError):
                        check.rebuild()

    def test_one_rewritten_observation_fails_the_second_reader(self):
        doc = next(d for d in SUPPLEMENT["documents"] if d["act"] == "ukla/2025/1")
        raw = gzip.decompress((HERE / "evidence/ukla-2025-1-enacted.xml.gz").read_bytes())
        for fault in ("omission", "label", "pair", "self"):
            links = deepcopy(doc["links"])
            if fault == "omission":
                links.pop()
            if fault == "label":
                links[0]["label"] += "x"
            if fault == "pair":
                next(r for r in links if "pair" in r)["pair"]["nested"] = False
            if fault == "self":
                next(r for r in links if "self" in r)["self"]["encloses"] = False
            with self.subTest(fault=fault), self.assertRaises(ValueError):
                check.compare(raw, doc["key"], links)


def walk(element, path=(), region=None, quoted=False):
    """Identify each node by child offsets. Strict ancestry is tuple prefix."""
    if len(path) == 2 and element.tag in {L + "Body", L + "Schedules"}:
        region = element.tag.removeprefix(L)
    if element.tag in {L + "BlockAmendment", L + "BlockExtract"}:
        quoted = True
    yield element, path, region, quoted
    for index, child in enumerate(element):
        yield from walk(child, path + (index,), region, quoted)


def inside(outer, inner):
    return len(outer) < len(inner) and inner[:len(outer)] == outer


def text(element):
    return " ".join("".join(element.itertext()).split())


def printed_number(node, target):
    """Read the last printed word, independently of the audit's label regexes."""
    words = text(node).split()
    kind = target.tag.removeprefix(L)
    if len(words) not in (1, 2):
        return None
    printed = words[-1]
    token = printed.removeprefix("(").removesuffix(")")
    if not token.isascii() or not token.isalnum():
        return None
    bracketed = printed == f"({token})"
    if not bracketed and (token != printed or not any(c.isdigit() for c in token)):
        return None
    prefix = words[0].lower().removesuffix("s") if len(words) == 2 else ""
    if kind in {"Schedule", "Chapter", "Part"}:
        if bracketed or prefix not in ("", kind.lower()):
            return None
        number = text(target.find(L + "Number")).split()[-1]
    elif kind in {"P1", "P2", "P3", "P4", "P5", "P6", "P7"}:
        if prefix not in ("", "section", "paragraph", "subsection", "sub-paragraph", "regulation"):
            return None
        number = text(target.find(L + "Pnumber"))
    else:
        return None
    return token, token == number


def documents():
    """Release each XML tree before the next one, even on the full census."""
    for directory, report in ((BASE, ORIGINAL), (HERE, SUPPLEMENT)):
        for doc in report["documents"]:
            path = directory / "evidence" / (doc["key"].replace("/", "-") + ".xml.gz")
            raw = gzip.decompress(path.read_bytes())
            yield doc, sha256(raw).hexdigest(), ET.fromstring(raw)


class IndependentRecount(unittest.TestCase):
    def test_all_originals_and_link_relations_from_xml(self):
        original_links = json.loads(gzip.decompress((BASE / "links.json.gz").read_bytes()))
        totals = Counter()
        zero = Counter()
        seen = set()
        for doc, digest, root in documents():
            key = doc["key"]
            self.assertNotIn(key, seen)
            seen.add(key)
            self.assertEqual(key, doc["act"] + ("/enacted/welsh" if doc["language"] == "cy" else "/enacted"))
            self.assertEqual(digest, doc["sha256"])
            self.assertEqual(root.get("DocumentURI"), ORIGIN + key)
            self.assertEqual(root.get("IdURI"), ORIGIN + "id/" + doc["act"])
            self.assertEqual(root.findtext(".//" + DC + "identifier"), ORIGIN + key)
            self.assertEqual(root.findtext(".//" + DC + "title"), doc["title"])
            self.assertEqual(root.findtext(".//" + DC + "language", "en"), doc["language"])
            self.assertEqual(len(root.findall(L + "Primary/" + L + "Body")), 1)
            identities = defaultdict(list)
            links = []
            for element, path, region, quoted in walk(root):
                if element.get("id"):
                    identities[element.get("id")].append((element, path))
                if region and element.tag == LINK:
                    links.append((element, path, region, quoted))
            if not links:
                zero[doc["series"]] += 1
            records = original_links[key] if key in original_links else doc["links"]
            self.assertEqual(len(links), len(records), key)
            self.assertEqual(len(links), doc["counts"].get("links", 0))
            previous = None
            for i, ((node, path, area, quote), item) in enumerate(zip(links, records, strict=True), 1):
                ref = node.get("Ref")
                self.assertEqual(len(identities[ref]), 1, (key, i, ref))
                (dest, dest_path), = identities[ref]
                self.assertEqual((i, area, quote, text(node), ref, dest.get("id")),
                                 (item["index"], item["area"], item["quoted"], item["label"],
                                  item["ref"], item["target"]["id"]), key)
                totals["links"] += 1
                if quote:
                    totals["quoted"] += 1
                for attr in ("DocumentURI", "IdURI"):
                    if node.get(attr):
                        self.assertEqual(node.get(attr), dest.get(attr), (key, i, attr))
                comparison = printed_number(node, dest)
                if comparison is None:
                    self.assertNotIn("literal", item)
                else:
                    totals["literal"] += 1
                    self.assertEqual(comparison, (item["literal"]["token"], item["literal"]["agrees"]))
                    totals["different"] += not comparison[1]
                if text(node).casefold() in {"this section", "this subsection", "this paragraph", "this sub-paragraph",
                                            "this schedule", "this part", "this chapter"}:
                    totals["self"] += 1
                    encloses = inside(dest_path, path)
                    self.assertEqual(encloses, item["self"]["encloses"])
                    totals["self failures"] += not encloses
                else:
                    self.assertNotIn("self", item)
                if previous and previous[0] == path[:-1] + (path[-1] - 1,) and not previous[2].strip():
                    totals["pairs"] += 1
                    nested = inside(previous[1], dest_path)
                    self.assertEqual(item["pair"], {"previous": i-1, "nested": nested})
                    totals["split"] += not nested
                else:
                    self.assertNotIn("pair", item)
                previous = path, dest_path, node.tail or ""
        self.assertEqual(len(seen), 73)
        self.assertEqual(zero, {"ukpga": 7, "asc": 10, "nia": 6})
        self.assertEqual(totals, {"links": 19976, "quoted": 8660, "literal": 19110, "different": 3, "self": 748,
                                  "self failures": 40, "pairs": 4602, "split": 11})

    def test_unique_link_targets_do_not_entail_unique_ids_everywhere(self):
        counts = defaultdict(Counter)
        for doc, _, root in documents():
            panel = "supplement" if doc["series"] in {"ukla", "ukcm"} else "original"
            result = counts[panel]
            ids = Counter(x.get("id") for x in root.iter() if x.get("id"))
            repeated = {k for k, n in ids.items() if n > 1}
            targets = {x.get("Ref") for x in root.iter(LINK)}
            self.assertFalse(targets & repeated)
            self.assertFalse(targets - ids.keys())
            result["files"] += bool(repeated)
            result["values"] += len(repeated)
            result["targets"] += len(targets)
            result.update(x.tag.removeprefix(L) for x in root.iter() if x.get("id") in repeated)
        self.assertEqual(counts["original"], {"files": 36, "values": 258, "targets": 8961, "Term": 668, "Text": 2})
        self.assertEqual(counts["supplement"], {"files": 3, "values": 12, "targets": 199, "Term": 24})

    def test_other_attributes_are_outside_the_link_result(self):
        # Compare exact identifier strings only. Do not interpret PartialRefs
        # as links or assume a schema-defined resolution rule.
        partials = Counter()
        different = []
        files = set()
        for doc, _, root in documents():
            ids = Counter(x.get("id") for x in root.iter() if x.get("id"))
            for node in root.iter():
                if "PartialRefs" not in node.attrib:
                    continue
                self.assertEqual(node.tag, L + "BlockAmendment")
                files.add(doc["key"])
                ref, = node.get("PartialRefs").split()
                local = [x for x in node.iter() if x.get("id") == ref]
                partials[ids[ref], len(local)] += 1
                if ids[ref] != 1:
                    child = node.find(L + "Text")
                    different.append((doc["act"], ref, child.get("id"), text(child)))
        self.assertEqual(len(files), 31)
        self.assertEqual(len({k.partition("/enacted")[0] for k in files}), 29)
        self.assertEqual({k for k in files if k.endswith("/welsh")},
                         {"asc/2025/1/enacted/welsh", "asc/2025/5/enacted/welsh"})
        self.assertFalse(any(k.startswith(("ukcm/", "ukla/")) for k in files))
        self.assertEqual(partials, {(1, 1): 204, (2, 1): 2, (0, 0): 2})
        self.assertCountEqual(different, [
            ("asp/2025/15", "p10002", "p10002", ","),
            ("asp/2025/15", "p10002", "p10002", ","),
            ("ukpga/2025/33", "p10007", "p10007n1", "warranted—"),
            ("ukpga/2025/33", "p10007", "p10007n2", "warranted—"),
        ])


if __name__ == "__main__":
    unittest.main()
