"""Regression and negative controls for the source-to-model boundary."""
from datetime import date, timedelta
from pathlib import Path
from unittest import TestCase, main
import json
import runpy

import attachments
import comparisons
import source_checks
import verify

ROOT = Path(__file__).resolve().parent


class SourceChecks(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = verify.read("evidence/manifest.json")

    def test_passage_has_to_belong_to_the_selected_version(self):
        wrong = self.manifest["gate"].copy()
        wrong["url"] = wrong["url"].replace("2025-01-01", "2025-03-20")
        with self.assertRaisesRegex(ValueError, "Wrong provision or version"):
            source_checks.read_capture(wrong)

    def test_changed_source_digest_rejected(self):
        with self.assertRaisesRegex(ValueError, "Changed capture"):
            source_checks.read_capture(dict(self.manifest["cra22"], sha256="0" * 64))

    def test_duplicate_locator_rejected(self):
        doc = source_checks.read_capture(self.manifest["cra22"])
        doc.append(doc.find(".//*[@id='section-22-7-a']"))
        with self.assertRaisesRegex(ValueError, "found 2"):
            source_checks.clml(doc, "section-22-7-a")

    def tax_sources(self):
        return {k: source_checks.read_capture(self.manifest[k])
                for k in ("original", "fraction_change", "money_change")}

    def test_multiple_possible_substitutions_rejected(self):
        pages = self.tax_sources()
        reg = pages["original"].find(".//*[@id='regulation-3']")
        reg.text = "£500"
        with self.assertRaisesRegex(ValueError, "ambiguous target"):
            source_checks.amendments(pages)

    def test_amendment_destination_checked(self):
        pages = self.tax_sources()
        reg = pages["money_change"].find(".//*[@id='regulation-2']")
        for node in reg.iter():
            if node.text:
                node.text = node.text.replace("regulation 3", "regulation 4")
        with self.assertRaisesRegex(ValueError, "wrong destination"):
            source_checks.amendments(pages)

    def workbook(self):
        record = verify.read("evidence/attachments.json")["test241"]
        return dict(attachments.checked_members("test241", record))

    def test_reversed_formulation_rejected(self):
        xml = self.workbook()
        formula = xml["payments"].find(".//{*}c[@r='I71']/{*}f")
        formula.text = formula.text.replace("I51>I42", "I51>=I42")
        with self.assertRaisesRegex(ValueError, "changed calculation"):
            attachments.read_workbook("test241", xml)

    def test_wrong_sheet_rejected(self):
        xml = self.workbook()
        sheet = xml["workbook"].find(".//{*}sheet[@name='POAs (c13)']")
        sheet.set(attachments.REL_ID, "rId2")
        with self.assertRaisesRegex(ValueError, "wrong sheet"):
            attachments.read_workbook("test241", xml)

    def test_wrong_named_limit_rejected(self):
        xml = self.workbook()
        xml["workbook"].find(".//{*}definedName[@name='POA_limit']").text = "data!$E$132"
        with self.assertRaises(ValueError):
            attachments.read_workbook("test241", xml)


class Calculations(TestCase):
    def test_exact_boundaries(self):
        cases = [
            # assessment, deduction, statute, strict exclusion, gross, literal label
            (0, 0, False, False, False, False),
            (99_999, 0, False, False, False, False),
            (100_000, 0, True, True, True, True),
            (100_000, 1, False, False, True, False),
            (499_995, 399_996, False, False, True, False),
            (499_996, 399_997, False, False, False, False),
            (500_000, 400_000, True, False, True, False),
            (500_001, 400_001, False, False, False, True),
            (500_005, 400_004, True, False, True, False),
            (600_000, 499_999, False, False, False, True),
            (10**24, 8 * 10**23, True, False, True, False),
        ]
        for a, d, source, strict, gross, label in cases:
            value, info = comparisons.tax(a, d)
            self.assertEqual((value, info["stage13"], info["exclude_equality"],
                              info["gross_test"], info["worksheet_label"]),
                             (source, source, strict, gross, label), (a, d))

    def test_historical_python_comparison(self):
        legacy = runpy.run_path(str(ROOT.parent / "work" / "verify_rules.py"))
        count = 0
        for a in range(1, 1_000_000, 137):
            ds = {0, a, a + 1}
            for delta in (-1, 0, 1):
                ds.update({a * 4 // 5 + delta, a - 100_000 + delta})
            for d in ds:
                if d >= 0:
                    actual = comparisons.tax(a, d)[0]
                    self.assertEqual(legacy["old_gate"](a, d), actual)
                    self.assertEqual(legacy["restated_gate"](a, d), actual)
                    count += 1
        self.assertEqual(count, 63_507)

    def test_same_calendar_dates_as_draft(self):
        legacy = runpy.run_path(str(ROOT.parent / "information" / "test_refactors.py"))
        # Draft DR-CON-01 uses March calendar ordinals. Convert from a
        # 1 March trigger to the first running day, 2 March, in this study.
        trigger = date(2024, 3, 1)
        for l, q, t, expected in [
            (31, 4, 6, date(2024, 4, 3)),
            (31, 30, 33, date(2024, 4, 9)),
            (31, 25, 25, date(2024, 4, 1)),
            (6, 5, 6, date(2024, 3, 13)),
        ]:
            original = legacy["source_rejection_limit"](l, q, t)
            revised = comparisons.repair(l - 1, q - 1, t - 1)[0]
            self.assertEqual(trigger + timedelta(days=revised), expected)
            self.assertEqual(original - 1, revised)

    def test_external_watch_example_and_counterexample(self):
        self.assertEqual(comparisons.repair(30, 25, 39)[0], 46)
        self.assertEqual(comparisons.repair(30, 24, 39)[0], 46)
        self.assertEqual(comparisons.repair(30, 23, 39)[0], 47)

    def test_pending_and_outside_are_distinct(self):
        self.assertEqual(comparisons.repair(30, 1, None)[0], "pending")
        for args in [(31, 1, None), (0, 0, 0), (1, 2, None), (5, 4, 3)]:
            self.assertEqual(comparisons.repair(*args)[0], "outside")

    def test_no_coercion_of_malformed_quantities(self):
        for bad in (-1, True, None, "1", 100000.0):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                comparisons.tax(bad, 0)

    def test_all_published_examples_and_proof_names(self):
        record, rows, _, bounds = verify.evidence()
        self.assertEqual(len(rows), 93_686)
        self.assertEqual(len(bounds), 19)
        self.assertEqual(record, json.loads((ROOT / "results.json").read_text()))


if __name__ == "__main__":
    main()
