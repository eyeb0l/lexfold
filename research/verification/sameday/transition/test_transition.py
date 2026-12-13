"""Falsify the evidence links and date facts without adjudicating either reading."""
from copy import deepcopy
from unittest import TestCase
from xml.etree import ElementTree as ET

from verify import HERE, LEG, anchors, balance, check, dates, interpretation, read, verify_source


class Transition(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = HERE / "evidence"
        cls.book = read(cls.folder / "manifest.json")
        cls.law = ET.fromstring(verify_source(cls.folder, cls.book["old.xml"]))

    def test_all_sources(self):
        self.assertEqual(check(), (28,78))

    def test_receipt_changed(self):
        self.assertRaisesRegex(ValueError, "Capture", verify_source, self.folder,
                               dict(self.book["old.xml"], sha256="0"*64))

    def test_one_day_is_not_the_same_as_two(self):
        report = read(HERE/"sources.json")
        report["facts"]["removed_from_uk"] = report["facts"]["removed_from_prison"]
        self.assertRaisesRegex(ValueError, "interval", dates, report)

    def test_conflate_readings(self):
        report = read(HERE/"sources.json")
        report["readings"]["prison_handover"]["saving_applies"] = False
        self.assertRaisesRegex(ValueError, "Comparison", dates, report)

    def test_missing_crosswalk(self):
        report = read(HERE/"sources.json")
        report["sources"].pop("saving")
        self.assertRaisesRegex(ValueError, "Unknown cited", dates, report)

    def test_lost_list(self):
        doc = deepcopy(self.law)
        node = doc.find(".//" + LEG + "P1para/" + LEG + "P2[@id='section-261-6']/..")
        node.remove(node.find(LEG+"UnorderedList"))
        self.assertRaisesRegex(ValueError, "Adjacent", balance, doc)

    def test_wrong_place(self):
        doc = ET.fromstring(ET.tostring(self.law, encoding="unicode").replace(
            "his removal from the United Kingdom", "his removal from prison"))
        self.assertRaisesRegex(ValueError, "Statutory start", balance, doc)

    def test_duplicate_identifier(self):
        doc = deepcopy(self.law)
        doc.append(deepcopy(doc.find(".//*[@id='section-261-3']")))
        self.assertRaisesRegex(ValueError, "Anchor", anchors, doc, ["section-261-3"])

    def test_wrong_narrow_copy(self):
        full = ET.fromstring(verify_source(self.folder, self.book["interpretation.xml"]))
        narrow = ET.fromstring(verify_source(self.folder, self.book["rights.xml"]))
        self.assertRaisesRegex(ValueError, "Anchor", interpretation, full, narrow, 17)
        narrow.find(".//*[@id='section-16-1']").clear()
        self.assertRaisesRegex(ValueError, "Interpretation Act", interpretation, full, narrow, 16)
