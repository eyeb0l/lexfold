"""Mutation tests on fresh, in-memory copies of the captured evidence."""

import importlib.util
import json
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("twin_check", HERE / "check.py")
check = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(check)


class TwinLetterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bodies, cls.receipts = check.read_captures()
        cls.result = check.analyse(cls.bodies, cls.receipts)
        cls.original = cls.result["words_and_labels"]

    def paragraphs(self):
        return check.definition(ET.fromstring(self.bodies["control/parent.xml"]))

    def test_snapshot(self):
        self.assertEqual(json.loads(json.dumps(self.result)), json.loads((HERE / "results.json").read_text()))

    def test_bare_identifier_is_ambiguous(self):
        root = ET.fromstring(self.bodies["control/parent.xml"])
        with self.assertRaisesRegex(ValueError, "2 matches"):
            check.unique(root, check.TARGET + "-b")

    def test_dropped_or_reordered_limb(self):
        a, b1, b2 = self.paragraphs()
        for nodes in ([a, b1], [a, b2], [a, b2, b1], [a, b1, b1]):
            with self.subTest(nodes=nodes), self.assertRaisesRegex(ValueError, "labels, order or text"):
                check.compare_definition(nodes, self.original, check.DATE)

    def test_silent_relettering(self):
        nodes = self.paragraphs()
        label = nodes[-1].find("{*}Pnumber")
        label.clear()
        label.text = "c"
        with self.assertRaisesRegex(ValueError, "labels, order or text"):
            check.compare_definition(nodes, self.original, check.DATE)

    def test_changed_identifier_with_unchanged_text(self):
        for key in ("DocumentURI", "IdURI", "id"):
            nodes = self.paragraphs()
            nodes[-1].set(key, "invented")
            with self.subTest(key=key), self.assertRaises(ValueError):
                check.compare_definition(nodes, self.original, check.DATE)

    def test_changing_commentary(self):
        nodes = self.paragraphs()
        nodes[-1].find(f".//*[@CommentaryRef='{check.MARK}']").set("CommentaryRef", "wrong")
        with self.assertRaisesRegex(ValueError, "amendment reference"):
            check.compare_definition(nodes, self.original, check.DATE)

    def test_wrong_follower(self):
        doc = ET.fromstring(self.bodies["evidence/part.xml"])
        doc.find(".//{*}link[@rel='next']").set("href", "urn:example:other")
        with self.assertRaisesRegex(ValueError, "next target"):
            check.check_xml_link(ET.tostring(doc), check.DATE, "b", self.original)

    def test_a_second_b_in_html_matters(self):
        doc = self.bodies["edition/section.html"].replace(b'id="section-25-2A-b"', b'id="other"', 1)
        modified = {k: doc if k.startswith(("edition/", "redirect/")) else v for k, v in self.bodies.items()}
        with self.assertRaisesRegex(ValueError, "HTML passages"):
            check.check_html(modified, self.receipts, self.original)

    def test_later_omission_targets_outer_b(self):
        later = self.bodies["evidence/instrument20.xml"].replace(b"regulation 4(3)(b)", b"regulation 4(3)(d)")
        with self.assertRaisesRegex(ValueError, "outer omission"):
            check.check_amendments(ET.fromstring(self.bodies["evidence/made.xml"]),
                                   ET.fromstring(later), ET.fromstring(self.bodies["evidence/later.xml"]))

    def test_counterexamples(self):
        self.assertEqual(check.counterexamples(), {
            "first_b_only": [["territories_and_gibraltar"]], "last_b_only": [["subject_and_abode"]],
        })


if __name__ == "__main__":
    unittest.main()
