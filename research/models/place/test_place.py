"""Focused offline controls for the correspondence and the public examples."""

import gzip
import unittest
from unittest.mock import patch

import experiments as exp
import external
import proofs
import sources
import verify


class DisturbedEdition(sources.Edition):
    """Change one provision after the XML identity and digest have passed."""

    def __init__(self, source, locator, identifier, replacement):
        super().__init__()
        self.target = (source, locator)
        self.identifier = identifier
        self.replacement = replacement

    def load(self, study, key):
        root = super().load(study, key)
        if (study, key) == self.target:
            part = root.find(".//*[@id='" + self.identifier + "']")
            if part is None:
                raise AssertionError("Test target absent")
            for child in list(part):
                part.remove(child)
            part.text = self.replacement
        return root


class PlaceChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.drafts = sources.drafts()
        cls.rows, cls.audit = exp.run()

    def test_cross_capture_change(self):
        disturbed = DisturbedEdition("housing", "ukpga/2019/4/schedule/2/paragraph/7/2025-01-01",
                                     "schedule-2-paragraph-7", "Use the original payment date.")
        with self.assertRaisesRegex(ValueError, "Full Act and fragment disagree"):
            sources.fees_check(disturbed, self.drafts["HOU-D1"])

    def test_shifted_default(self):
        disturbed = DisturbedEdition("models/place", "ukpga/2019/4/2026-12-01",
                                     "schedule-2-paragraph-2-1", "Fifteen days after receipt.")
        with self.assertRaisesRegex(ValueError, "later text of schedule-2-paragraph-2"):
            sources.fees_check(disturbed, self.drafts["HOU-D1"])

    def test_a_change_in_the_guidance_is_detectable_offline(self):
        raw = gzip.decompress((sources.HERE / "evidence/guidance.json.gz").read_bytes())
        self.assertIn(external.ENFORCEMENT["marker"].encode(), raw)
        with self.assertRaisesRegex(ValueError, "Guidance passage has changed"):
            external.read_guidance(raw.replace(b"15 days after", b"14 days after"))

    def test_wrong_body(self):
        disturbed = DisturbedEdition("housing", "ukpga/1990/9/section/91/2025-01-01",
                                     "section-91-1", "“the Commission” means another body;")
        with self.assertRaisesRegex(ValueError, "Different legal persons"):
            sources.planning_check(disturbed, self.drafts["PLN-D1"])

    def test_missed_occurrence(self):
        disturbed = DisturbedEdition("housing", "ukpga/1990/9/section/8/2025-01-01",
                                     "section-8-2-c-ii", "The Secretary of another body")
        with self.assertRaisesRegex(ValueError, "Check s 8"):
            sources.planning_check(disturbed, self.drafts["PLN-D1"])

    def test_proposed_name_can_fail_independently_of_the_draft_digest(self):
        altered = self.drafts["PLN-D1"].replace("Monuments Commission", "Monuments Board")
        with self.assertRaisesRegex(ValueError, "Different legal persons"):
            sources.planning_check(sources.Edition(), altered)

    def test_missing_draft_saving(self):
        altered = self.drafts["HOU-D1"].replace("earlier agreements", "all agreements")
        with self.assertRaisesRegex(ValueError, "linkage or saving changed"):
            sources.fees_check(sources.Edition(), altered)

    def test_before_receipt_and_later_top_up(self):
        self.assertEqual(exp.housing(2, 1, 1, 1, 1, 10, 12000, 10, 38), "10,10,10,1,0,0")
        self.assertEqual(exp.housing(2, 1, 1, 1, 1, 10, 12000, 10, 39), "10,10,10,1,12000,12000")
        self.assertEqual(exp.housing(0, 1, 1, 1, 12, 10, 30000, 10, 40), "12,12,12,1,0,0")
        self.assertEqual(exp.housing(1, 1, 1, 1, 1, 10, 8000, 10, 40), "-,-,-,1,0,0")

    def test_written_deadline_changes_only_the_holding_clock(self):
        from datetime import date
        day = date(2020, 12, 23).toordinal()
        self.assertEqual(self.rows[exp.csv("H", day)], exp.csv(day + 14, day + 20))
        self.assertEqual(self.rows[exp.csv("H", day, day + 7)], exp.csv(day + 7, day + 13))

    def test_earlier_notice_is_not_an_automatic_pass(self):
        q, _ = verify.EXAMPLES["The grant came second"]
        self.assertEqual(self.rows[q].split(",")[:5], ["1", "1", "1", "?", "?"])
        # An oral statement and no access fail on either reading.
        result = exp.planning(1, 6, 1, 1, 2, 1, 1, 2, 3, 4, 1, 1, 0, 5, 0, 0, 4)
        self.assertEqual(result, "0,0,0,0,0,1,0")

    def test_a_valid_reply_does_not_cure_a_condition_breach(self):
        result = exp.planning(1, 6, 1, 0, 1, 2, 1, 2, 3, 4, 1, 1, 0, 5, 1, 0, 4)
        self.assertEqual(result, "0,0,0,0,0,1,0")

    def test_two_answers_do_not_always_identify_the_fault(self):
        signatures = self.audit["identities"]["signatures"]
        self.assertEqual(signatures["000"]["fixed"], "00000")
        self.assertEqual(signatures["100"]["fixed"], "00100")
        self.assertEqual(signatures["111"]["fixed"], "11000")
        self.assertEqual(self.audit["identities"]["fixed_search"][5]["diagnoses"], 288)

    def test_overlapping_successes_mask_the_error(self):
        both = exp.mask_for((1, 1, 1))
        self.assertEqual({exp.PROFILES[i] for i in range(8) if both & (1 << i)},
                         {(1, 0, 1), (1, 1, 0), (1, 1, 1)})

    def test_public_example_lock(self):
        row, _ = verify.EXAMPLES["The agreement crosses commencement"]
        with (
            patch.dict(self.rows, {row: "1,1,1,1,12000,12000"}),
            self.assertRaisesRegex(ValueError, "Example mismatch"),
        ):
            verify.publication(self.rows, proofs.declarations())


if __name__ == "__main__":
    unittest.main()
