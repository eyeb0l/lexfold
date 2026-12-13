"""Adversarial cases for the offline replay. All substitutions stay in memory."""
from copy import deepcopy
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

spec = spec_from_file_location("fifty_verify", Path(__file__).with_name("verify.py"))
v = module_from_spec(spec)
spec.loader.exec_module(v)
FSMA = "ukpga/2000/8"
FSMA23 = "ukpga/2023/29"
TCPA = "ukpga/1990/8"
EA = "ukpga/2021/30"


class Frame(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = v.catalogue()
        cls.groups = json.loads((v.HERE / "readings.json").read_bytes())
        cls.parent = json.loads((v.HERE.parent / "results.json").read_bytes())["census"]["unique_tests"]["readings"]
        cls.summary, cls.selected = v.census(cls.catalog)

    def test_selection_and_panel_near_miss(self):
        v.reconcile(self.selected, self.groups, self.parent)
        self.assertEqual(self.summary, dict(instruments=61, links=8435, bare_unique_elsewhere=191,
                                            number_matches=65, also_quoted=51, joint=50))
        self.assertEqual(self.selected[FSMA, 1], (FSMA23, "p00168", "(1)", 2, 1))
        self.assertNotIn((FSMA, 2), self.selected)

    def test_replace_one_occurrence_with_duplicate(self):
        groups = deepcopy(self.groups)
        rows = groups["Biodiversity gain"]["readings"]
        rows[1] = rows[0]
        with self.assertRaisesRegex(ValueError, "coverage"):
            v.reconcile(self.selected, groups, self.parent)

    def test_parent_substitutes_other_panel(self):
        parent = deepcopy(self.parent)
        for r in parent:
            if r["source"] == FSMA and r["ref"] == "p00168":
                r["both"] = 1 - r["both"]
        with self.assertRaisesRegex(ValueError, "Parent selection"):
            v.reconcile(self.selected, self.groups, parent)

    def test_changed_digest_or_date(self):
        row = self.catalog[EA]
        for changes in (dict(sha256="0" * 64), dict(source=row["source"].replace(v.DAY, "2025-01-02"))):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                v.archive(row | changes)

    def test_second_id_in_an_unrelated_act(self):
        # The same word and insertion now have two foreign candidate documents.
        def xml(s):
            return ET.fromstring('<Legislation xmlns="' + v.L[1:-1] + '"><Primary>' + s
                                 + '</Primary></Legislation>')
        run = '<Text>Subsection <InternalLink Ref="p">(1)</InternalLink></Text>'
        p = '<P1><Pnumber>4</Pnumber>' + run + '</P1>'
        docs = dict(a=xml(p), b=xml('<BlockAmendment>' + p +
                                   '<P2 id="p"><Pnumber>1</Pnumber></P2></BlockAmendment>'))
        with patch.object(v, "archive", side_effect=lambda root: root):
            self.assertIn(("a", 1), v.census(docs)[1])
            docs["c"] = xml('<Text id="p"/>')
            self.assertFalse(v.census(docs)[1])


class Readings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        catalog = v.catalogue()
        cls.books = {k: v.Book(v.archive(catalog[k])) for k in (FSMA, FSMA23, TCPA, EA, "ukpga/2006/46")}
        cls.groups = json.loads((v.HERE / "readings.json").read_bytes())

    def test_tempting_local_subsection(self):
        group = self.groups["Part 18 prohibition orders"]
        case = next(x for x in group["readings"] if x["ordinal"] == 112)
        chosen = {(FSMA, 112): (FSMA23, "p00382", "(4)", 1, 1)}
        trace = v.trace(self.books[FSMA], self.books[FSMA23], group, case, chosen)
        self.assertEqual(trace["received_id"], "section-309B-4")
        with self.assertRaisesRegex(ValueError, "Printed path"):
            v.trace(self.books[FSMA], self.books[FSMA23], group,
                    case | dict(numbered_destination="section-309F-4"), chosen)

    def test_suffixed_id_and_duplicate_printed_number(self):
        home = self.books["ukpga/2006/46"]
        self.assertEqual(home.received("section-790ZG-2").get("id"), "section-790ZG-2n1")
        section = deepcopy(home.at("section-790ZG"))
        clone = deepcopy(home.at("section-790ZG-2n1"))
        clone.set("id", "section-790ZG-2")
        section.append(clone)
        root = ET.Element(v.L + "Legislation")
        ET.SubElement(root, v.L + "Primary").append(section)
        with self.assertRaisesRegex(ValueError, "found 2"):
            v.Book(root).received("section-790ZG-2")

    def test_identical_label_in_same_insertion(self):
        # Section 217ZA(4) sets a payment purpose. Section 217ZB(4) values liabilities.
        home, donor = self.books[FSMA], self.books[FSMA23]
        target = home.at("section-217ZA-4")
        self.assertEqual(v.number(target), v.number(donor.at("p00965")))
        with self.assertRaisesRegex(ValueError, "wording"):
            v.compare(home, target, donor.at("p00965"))

    def test_same_words_different_nesting(self):
        home, donor = self.books[FSMA], self.books[FSMA23]
        quoted = deepcopy(donor.at("p00975"))
        next(quoted.iter(v.L + "OrderedList")).set("Type", "roman")
        self.assertEqual(v.words(quoted), v.words(donor.at("p00975")))
        with self.assertRaisesRegex(ValueError, "nesting"):
            v.compare(home, home.at("schedule-19C-paragraph-3"), quoted)

    def test_changed_words_outside_later_addition(self):
        home, donor = self.books[TCPA], self.books[EA]
        received = deepcopy(home.at("schedule-7A-paragraph-14"))
        next(received.iter(v.L + "Text")).text = "replaced"
        with self.assertRaisesRegex(ValueError, "Other change"):
            v.compare(home, received, donor.at("p01173"))

    def test_deleted_definition(self):
        home, donor = self.books[TCPA], self.books[EA]
        changed = deepcopy(home.at("schedule-7A-paragraph-12"))
        parent = next(changed.iter(v.L + "UnorderedList"))
        parent.remove(next(x for x in parent if "offsite habitat" in v.words(x)))
        with self.assertRaisesRegex(ValueError, "added words"):
            v.compare(home, changed, donor.at("p01168"))

    def test_matching_dates_and_extent_do_not_guarantee_matching_text(self):
        home, donor = self.books[TCPA], self.books[EA]
        received, quoted = home.at("schedule-7A-paragraph-12"), donor.at("p01168")
        for book, node in ((home, received), (donor, quoted)):
            mark = v.date_mark(book, node)
            self.assertEqual((mark["start"], mark["end"], mark["extent"]),
                             ("2024-02-12", "2025-05-01", "E+W"))
        result = v.compare(home, received, quoted)
        self.assertNotEqual(result["received_sha256"], result["insertion_sha256"])
        self.assertIn("offsite habitat", result["added"])

    def test_right_act_wrong_amending_subsection(self):
        home, donor = self.books[FSMA], self.books[FSMA23]
        with self.assertRaisesRegex(ValueError, "amendment note"):
            v.provenance(home, home.at("section-1MA-1"), donor.at("section-46-7"))

    def test_unreviewed_version_or_future_start(self):
        home = self.books[FSMA]
        for field, value in (("AltVersionRefs", "other"), ("RestrictStartDate", "2026-01-01")):
            node = deepcopy(home.at("section-1MA-1"))
            node.set(field, value)
            with self.subTest(field=field), self.assertRaises(ValueError):
                v.date_mark(home, node)


if __name__ == "__main__":
    unittest.main()
