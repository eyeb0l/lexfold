"""Offline checks of the publication register against the original instruments."""

from collections import Counter
import gzip
from itertools import groupby
import json
from operator import itemgetter
from pathlib import Path
import re
import sys
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import neighbours

AREA = ROOT / "research/verification/detached"
LEG = neighbours.LEG


def blocks(element):
    """Read every original Text block, including the tails of inline markup."""
    return [s for t in element.iter(LEG + "Text") if (s := " ".join("".join(t.itertext()).split()))]


def unmarked(text):
    return [re.sub(r"^\([a-z]+\) ", "", line) for line in text.splitlines()]


class NeighbourReader(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch("socket.socket.connect", side_effect=AssertionError):
            cls.rows = neighbours.rows()
        cls.lookup = {r["id"]: r for r in cls.rows}

    def test_population_and_order(self):
        self.assertEqual(len(self.rows), len(self.lookup))
        self.assertEqual(len(self.rows), 158)
        self.assertEqual(len({r["instrument"] for r in self.rows}), 16)
        self.assertEqual(len({r["parent"] for r in self.rows}), 139)
        self.assertEqual(Counter(r["group"] for r in self.rows), {
            "registered": 111, "other_single_lead": 34, "other_p2": 6,
            "earlier_list": 5, "other_deeper": 2,
        })
        self.assertEqual(sum(r["exact"] for r in self.rows), 45)
        self.assertEqual(sum(r["opening"] == "In this section—" for r in self.rows), 59)
        self.assertEqual(sum(len(r["labels"]) for r in self.rows), 479)
        entries = [e for r in self.rows for e in r["entries"]]
        self.assertEqual(len(entries), 542)
        self.assertEqual(sum(not e.strip(". ") for e in entries), 21)
        lines = (AREA / "locations.tsv").read_text(encoding="utf-8").splitlines()[1:]
        self.assertEqual([line.split("\t")[:3] for line in lines],
                         [[r["instrument"], str(r["position"]), r["mark"]] for r in self.rows])

    def test_all_transcripts_by_dated_address(self):
        # Join by DocumentURI independently of the verifier's physical position.
        for key, group in groupby(self.rows, itemgetter("instrument")):
            expected = {"http://www.legislation.gov.uk/" + r["path"] + "/2025-01-01": r for r in group}
            with gzip.open(ROOT / "data/raw" / (key.replace("/", "-") + ".xml.gz")) as source:
                root = ET.parse(source)
            title = root.findtext(".//{http://purl.org/dc/elements/1.1/}title")
            for parent in root.iter():
                for i, node in enumerate(parent):
                    if (r := expected.pop(node.get("DocumentURI"), None)) is None:
                        continue
                    with self.subTest(location=r["id"]):
                        self.assertEqual(r["title"], " ".join(title.split()))
                        self.assertEqual(r["mark"], node.get("id"))
                        self.assertEqual(unmarked(r["opening"]), blocks(node))
                        following = parent[i + 1]
                        self.assertEqual((following.tag, following.get("Class")), (LEG + "UnorderedList", "Definition"))
                        self.assertEqual([unmarked(e) for e in r["entries"]], [blocks(item) for item in following])
                        terms = [" ".join("".join(t.itertext()).split()) for t in following.iter(LEG + "Term")]
                        self.assertEqual(r["labels"], [term for term in terms if any(c.isalnum() for c in term)])
            self.assertFalse(expected)

    def test_adjacent_labels_and_unmarked_words(self):
        shelf = self.lookup["ukpga-2003-1-section-41-2"]
        self.assertEqual((shelf["title"], shelf["opening"], shelf["exact"]),
                         ("Income Tax (Earnings and Pensions) Act 2003", "In this section—", True))
        self.assertEqual(shelf["labels"], ["the UK sector of the continental shelf",
                                          "exploration or exploitation activities"])
        self.assertTrue(shelf["entries"][1].endswith("in the United Kingdom or the UK sector of the continental shelf."))
        self.assertNotIn("ukpga-2003-1-section-60F-2", self.lookup)
        weight = self.lookup["ukpga-1988-52-section-185-1-c"]
        self.assertEqual(weight["labels"], ["motor cycle", "motor tractor", "motor vehicle", "trailer"])
        self.assertTrue(weight["opening"].startswith("does not exceed 2540 kilograms"))
        specified = self.lookup["ukpga-2000-8-section-71C-8-b"]
        self.assertEqual(specified["labels"], [])
        self.assertEqual(specified["entries"], ["“Specified” means specified in the requirement."])
        full = self.lookup["ssi-2004-520-regulation-2-1"]
        self.assertEqual((len(full["labels"]), full["labels"][-1]), (10, "working day"))

    def test_nested_markers_and_continuations(self):
        opening = self.lookup["asp-2003-1-section-44-3"]["opening"]
        self.assertIn("\n(a) in the case of a woman, her pensionable age;\n(b) in the case of a man", opening)
        van = self.lookup["ukpga-2003-1-section-115-1"]["entries"][1]
        self.assertTrue(van.endswith("\n(b) has a design weight not exceeding 3,500 kilograms,\nand which is not a motor cycle."))
        explicit = self.lookup["ukpga-1990-43-section-33C-10"]["entries"][0]
        self.assertIn("\n(aa) the Natural Resources Body for Wales", explicit)
        decorated = self.lookup["ukpga-2003-1-section-303-6"]["entries"][-1]
        self.assertIn("\n(i) made available", decorated)
        automatic = self.lookup["ukpga-2003-1-section-171-1"]["entries"]
        self.assertTrue(any("\n(a) a certificate issued under—\n(i) section 58" in e for e in automatic))

    def test_territories_and_inline_extent(self):
        england = self.lookup["ukpga-1990-43-section-57-8"]
        self.assertEqual(england["parent"], "ukpga/1990/43/section/57")
        self.assertEqual(england["parent_path"], england["parent"] + "/england+wales")
        self.assertEqual(england["path"], england["parent"] + "/8/england+wales")
        gb, ni = (self.lookup[f"ukpga-2003-1-section-669-{i}"] for i in (1, 2))
        self.assertEqual(gb["labels"], ni["labels"])
        self.assertIn("section 135 of SSCBA 1992", gb["entries"][0])
        self.assertIn("section 131 of SSCB(NI)A 1992", ni["entries"][0])
        self.assertNotEqual(gb["entries"][1], ni["entries"][1])
        changes, = (r for r in self.rows if r["additions"])
        self.assertEqual((changes["mark"], changes["extent"]), ("schedule-3-paragraph-30D-5", "E+W+S"))
        self.assertEqual(changes["additions"], [
            {"entry": 1, "extent": "E+W", "text": "or Part 4 of the Mobile Homes (Wales) Act 2013"},
            {"entry": 1, "extent": "E+W", "text": "or that Part of that Act"},
        ])


class DamagedRegister(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.table = (AREA / "locations.tsv").read_bytes()
        cls.result = json.loads((AREA / "results.json").read_bytes())
        cls.record = neighbours._locations(cls.table, cls.result)[0]
        with gzip.open(ROOT / "data/corpus.json.gz") as source:
            cls.doc = next(d for d in json.load(source)["records"] if d["id"] == cls.record["instrument"])

    def test_heading_and_digest_have_separate_checks(self):
        with self.assertRaisesRegex(ValueError, "headings"):
            neighbours._locations(self.table.replace(b"nearest_extent", b"extent", 1), self.result)
        with self.assertRaisesRegex(ValueError, "digest"):
            neighbours._locations(self.table[:-1], self.result)

    def test_wrong_source_or_atlas(self):
        for key, value, message in (("sha256", "0" * 64, "Digest"), ("title", "Other", "title"),
                                    ("provisions", [], "atlas parent")):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, message):
                neighbours._document({**self.doc, key: value}, [self.record], Counter())

    def test_wrong_join_or_classification(self):
        for field, value in (("id", "section-44-2"), ("position", "533"), ("position", "99999"),
                             ("flags", "eligible,no_term,outside"), ("nearest_extent", "E+W"),
                             ("branch", "Versions"), ("group", "registered"), ("labels", "other"),
                             ("ending", "unrelated words")):
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                neighbours._document(self.doc, [{**self.record, field: value}], Counter())
        with self.assertRaisesRegex(ValueError, "Repeated position"):
            neighbours._document(self.doc, [self.record, self.record], Counter())


if __name__ == "__main__":
    unittest.main()
