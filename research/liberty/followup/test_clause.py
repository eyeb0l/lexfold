"""Mutations of the recorded comparisons. No source downloads required."""

import json
import re
import unittest
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from urllib.parse import urldefrag

HERE = Path(__file__).resolve().parent
spec = spec_from_file_location("assembly_clause", HERE / "check.py")
study = module_from_spec(spec)
spec.loader.exec_module(study)


class ClauseTests(unittest.TestCase):
    def setUp(self):
        self.record = json.loads((HERE / "observations.json").read_text())

    def reject(self, reason):
        with self.assertRaisesRegex(ValueError, reason):
            study.compare(self.record)

    def test_originals(self):
        study.compare(self.record)

    def test_postscript_and_note_link_to_the_compared_pages(self):
        essay = (HERE.parent / "essay.md").read_text()
        note = (HERE / "README.md").read_text()
        urls = re.findall(r"\]\((https?://[^)]+)\)", essay + note)
        for key, row in self.record.items():
            with self.subTest(document=key):
                matches = [link for link in urls if urldefrag(link).url == row["url"]]
                self.assertEqual(
                    matches, [row["url"] + "#page=" + str(row["pages"][0])]
                )

    def test_omitted_print(self):
        del self.record["memo-introduced"]
        self.reject("Six Assembly")

    def test_confusing_printed_and_file_page(self):
        self.record["bill-amended"]["pages"] = [11, 12]
        self.reject("receipt")

    def test_words_changed_on_transfer(self):
        self.record["bill-amended"]["passages"]["5"] = study.digest("one action")
        self.reject("Reconstructed clause")

    def test_subsections_swapped(self):
        rows = self.record["bill-amended"]["passages"]
        rows["6"], rows["7"] = rows["7"], rows["6"]
        self.reject("Reconstructed clause")

    def test_late_change_to_amendment(self):
        self.record["notice"]["passages"]["4A"] = study.digest("the order alone")
        self.reject("Different amendments")

    def test_memo_loses_earlier_sentence(self):
        self.record["memo-amended"]["passages"].pop(0)
        self.reject("consent summary")

    def test_editorial_choice_about_spacing(self):
        self.assertEqual(
            study.digest("several\n actions"), study.digest("several actions")
        )
        self.assertNotEqual(
            study.digest("severalactions"), study.digest("several actions")
        )
        self.assertEqual(
            study.digest("severalactions", compact=True),
            study.digest("several actions", compact=True),
        )
        self.assertNotEqual(
            study.digest("several actions", compact=True),
            study.digest("several acts", compact=True),
        )


if __name__ == "__main__":
    unittest.main()
