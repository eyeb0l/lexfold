"""Challenge source selection and the example checks with small, local mutations."""

from itertools import combinations
from unittest import TestCase, main
from unittest.mock import patch
import json

import documents
import verify


class LegalDocuments(TestCase):
    @classmethod
    def setUpClass(cls):
        base = documents.EVIDENCE
        cls.manifest = json.loads((base / "manifest.json").read_bytes())["sources"]
        cls.captures = {
            key: documents.unzip(base / entry["file"]) for key, entry in cls.manifest.items()
        }

    def test_originals(self):
        documents.publishers(self.manifest, self.captures)
        documents.workbooks(self.manifest, self.captures)
        documents.statutory_checks()

    def test_same_words_wrong_heading(self):
        data = json.loads(self.captures["questions"])
        data["details"]["body"] = data["details"]["body"].replace(
            'id="current-arrangements-2"', 'id="superseded"'
        )
        with self.assertRaises((ValueError, KeyError)):
            documents.publishers(self.manifest, self.captures | {"questions": json.dumps(data)})

    def test_same_pdf_wrong_page(self):
        changed = self.captures["costings"].replace(b"[(45)] TJ", b"[(44)] TJ")
        with self.assertRaisesRegex(ValueError, "Wrong page"):
            documents.costings(changed)

    def test_same_page_wrong_amount(self):
        changed = self.captures["costings"].replace(b"(1)13(,)", b"(2)13(,)")
        with self.assertRaisesRegex(ValueError, "wording"):
            documents.costings(changed)

    def test_metadata_cannot_create_an_extra_amendment(self):
        effect = b'EffectId="key-3fbe2477d52fd3dfff9ebc46a560473f"'
        changed = self.captures["affected"].replace(effect, b'EffectId="extra"', 1)
        with self.assertRaisesRegex(ValueError, "amendment chain"):
            documents.amendments(self.manifest["affected"], changed)

    def test_reject_truncated_feed(self):
        xml = documents.ET.fromstring(self.captures["affected"])
        xml.remove(xml.find("{*}entry"))
        with self.assertRaisesRegex(ValueError, "Incomplete effects feed"):
            documents.amendments(self.manifest["affected"], documents.ET.tostring(xml))

    def test_nonzero_step(self):
        changed = self.captures["main240"].replace(b"set to zero", b"read from form", 1)
        with self.assertRaisesRegex(ValueError, "no longer fixed"):
            documents.workbooks(self.manifest, self.captures | {"main240": changed})

    def test_blank_input_becomes_formula(self):
        xml = documents.ET.fromstring(self.captures["test241"])
        cell = xml.find(".//{*}c[@r='J92']")
        documents.ET.SubElement(cell, "f").text = "2+2"
        with self.assertRaisesRegex(ValueError, "populated"):
            documents.workbooks(self.manifest, self.captures | {"test241": documents.ET.tostring(xml)})


class Examples(TestCase):
    def test_all_readings_and_separating_cases(self):
        rows, _, _ = verify.checks()
        signatures = [r["outcomes"] for r in rows]
        self.assertEqual(len({tuple(s[:3]) for s in signatures}), 8)
        self.assertEqual(signatures[0][:3], [True, True, False])
        for i, j in combinations(range(len(verify.PAIRS)), 2):
            self.assertLessEqual(len({(s[i], s[j]) for s in signatures}), 4)

    def test_mixing_both_equalities_cannot_diagnose_one(self):
        changed = (verify.PAIRS[3], *verify.PAIRS[1:])
        with patch.object(verify, "PAIRS", changed):
            with self.assertRaisesRegex(ValueError, "Indistinguishable"):
                verify.checks()

    def test_repair_was_not_in_a_running_period(self):
        for q in ("2024-01-31", "2024-03-02"):
            with self.subTest(request=q), self.assertRaisesRegex(ValueError, "Invalid request"):
                verify.calendar("2024-01-31", 30, q, "2024-03-02", "2024-03-09")

    def test_leap_year_shortcut_wrong(self):
        with self.assertRaisesRegex(ValueError, "calendar answer"):
            verify.calendar("2024-01-31", 30, "2024-02-23", "2024-02-29", "2024-03-07")


if __name__ == "__main__":
    main()
