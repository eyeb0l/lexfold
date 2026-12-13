"""Alter copies in memory to exercise the distinctions claimed in the note."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import unittest
from xml.etree import ElementTree as ET

spec = importlib.util.spec_from_file_location("date_note", Path(__file__).with_name("verify.py"))
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)


def control(name):
    folder, key = v.SOURCES[name]
    return v.load(folder, name, key)


class NoteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original, cls.repeat = v.pair(v.CJA)
        cls.example = next(e for e in v.records(cls.repeat) if e.get("AffectedProvisions") == "s. 260(1)")

    def test_regenerate(self):
        result = v.build()
        self.assertEqual(result, json.loads(v.RESULT.read_bytes()))
        rows = result["appointment"]["records"]
        self.assertEqual(len(set(r["linked"] for r in rows)), 9)
        self.assertEqual([r["effect"] for r in rows if r["linked"] != r["enacted"]],
                         ["key-27e6ede71c426578005c1df3d330f1a1"])

    def test_wrong_edition(self):
        with self.assertRaisesRegex(ValueError, "edition"):
            v.document(ET.tostring(control("s260")), v.CJA + "/section/260/2025-01-01")

    def test_dated_entry_is_additional(self):
        for delete in (0, 1):
            e = deepcopy(self.example)
            del e.find(v.M + "InForceDates")[delete]
            with self.assertRaisesRegex(ValueError, "entry count"):
                v.force(e, True)

    def test_future_date_and_qualification_travel_together(self):
        for field, value in [("Date", "2026-02-12"), ("Qualification", "in force in part")]:
            e = deepcopy(self.example)
            e.find(v.M + "InForceDates")[1].set(field, value)
            with self.assertRaisesRegex(ValueError, "date or qualification"):
                v.force(e, True)

    def test_same_date_wrong_regulation(self):
        e = deepcopy(self.example)
        ref = e.find(v.M + "InForceDates")[1].find(".//" + v.M + "Section")
        ref.set("URI", v.ID + v.SI + "/regulation/1")
        with self.assertRaisesRegex(ValueError, "commencing provision"):
            v.force(e, True)

    def test_explanatory_note_cannot_supply_the_operative_date(self):
        si = control("order")
        text = v.byid(si, "regulation-2").find(".//" + v.L + "Text")
        text.text = text.text.replace("12th", "13th")
        self.assertIn("12th February 2027", v.words(si.find(".//" + v.L + "ExplanatoryNotes")))
        with self.assertRaisesRegex(ValueError, "terms of appointment"):
            v.appointment(si)

    def test_another_regulation_requires_review(self):
        si = control("order")
        ET.SubElement(si.find(".//" + v.L + "Body"), v.L + "P1", id="regulation-3")
        with self.assertRaisesRegex(ValueError, "operative provisions"):
            v.appointment(si)

    def test_enacted_instruction_cannot_be_replaced_by_metadata(self):
        source = control("s35")
        node = v.byid(source, "section-35-2-a-ii").find(".//" + v.L + "Text")
        node.text = "omit paragraph (a)"
        with self.assertRaisesRegex(ValueError, "omit paragraph"):
            v.audit35(self.original, source, False)

    def test_duplicate_effect(self):
        tree = ET.Element("example")
        tree.extend(v.records(self.repeat) + [self.example])
        with self.assertRaisesRegex(ValueError, "distinct effects"):
            v.audit35(tree, control("s35"), True)

    def test_a_second_flag_would_change_the_finding(self):
        ep = control("ep")
        article = v.byid(ep, "c18879831").find(".//*[@SectionRef='article-2-1']")
        article.set("Operative", "true")
        with self.assertRaisesRegex(ValueError, "operative flag"):
            v.note(ep, True)

    def test_blank_purpose_must_be_a_real_cell(self):
        for action in ("remove", "qualify"):
            order = control("ssi")
            row = next(r for r in order.iter("{http://www.w3.org/1999/xhtml}tr")
                       if v.words(r[0]) == "Section 34")
            if action == "remove":
                del row[2]
            else:
                row[2].text = "Only for one purpose"
            with self.assertRaisesRegex(ValueError, "section 34 purpose"):
                v.schedule(order)

    def test_a_heading_label_is_not_a_target(self):
        # The original has the right printed words but still points to the cross-heading.
        with self.assertRaisesRegex(ValueError, "s. 246 heading"):
            v.heading((self.original, self.original), "246",
                      "part-12-chapter-6-crossheading-release-on-licence", True)


if __name__ == "__main__":
    unittest.main()
