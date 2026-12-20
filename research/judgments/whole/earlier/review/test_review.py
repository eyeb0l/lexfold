import unittest

import verify


class EarlierReviewTests(unittest.TestCase):
    def setUp(self):
        self.readings, self.gaps, self.sources = (
            verify.load(verify.HERE / (name + ".json"))
            for name in ("readings", "outstanding", "sources")
        )

    def build(self):
        return verify.build(self.readings, self.gaps, self.sources)

    def test_partition_preserves_the_original_returns(self):
        review = self.build()
        self.assertEqual(len(review["records"]), 17)
        self.assertEqual(review["summary"], dict(first_unseen=16, reasons_recovered=9,
                         recovered_by_source={"court": 4, "report": 2, "transcription": 3},
                         order_only=1, no_text=6, reasons_still_unverified=7))
        rows = {r["id"]: r for r in review["records"]}
        self.assertEqual(rows["oak-4"]["first"]["finding"], "applied")
        self.assertEqual(rows["oak-4"]["review"]["finding"], "aside")
        self.assertEqual(rows["ash-12"]["later"]["attributed"], "aside")
        self.assertEqual(rows["ash-12"]["review"]["finding"], "applied")
        self.assertEqual(rows["ash-15"]["later"]["response"], "aside")
        self.assertNotIn("review", rows["oak-8"])

    def test_omission_or_double_count(self):
        gap = self.gaps.pop("ash-5")
        with self.assertRaisesRegex(ValueError, "cover each"):
            self.build()
        self.gaps["ash-5"] = gap
        self.gaps["ash-16"] = gap
        with self.assertRaisesRegex(ValueError, "cover each"):
            self.build()

    def test_order_cannot_be_promoted_to_reasons(self):
        del self.gaps["oak-8"]
        self.readings["oak-8"] = self.readings["ash-14"]
        with self.assertRaisesRegex(ValueError, "oak-8 reasons"):
            self.build()

    def test_answer_from_a_later_case_cannot_fill_a_gap(self):
        self.gaps["ash-1"]["answer"] = "Copied from the later decision"
        with self.assertRaisesRegex(ValueError, "lead only"):
            self.build()

    def test_wrong_edition(self):
        self.sources["2024-2"]["url"] = self.sources["2017-35"]["url"]
        with self.assertRaisesRegex(ValueError, "later edition"):
            self.build()

    def test_page_of_a_quotation_not_the_paragraph(self):
        self.sources["2024-38"]["starts"]["127"] = 18
        with self.assertRaisesRegex(ValueError, "paragraph or print page"):
            self.build()
        self.sources["2024-38"]["starts"]["127"] = 39
        with self.assertRaisesRegex(ValueError, "later pages"):
            self.build()

    def test_clause_and_generalisation_must_be_separate(self):
        self.readings["oak-4"]["distinction"]["finding"] = "aside"
        with self.assertRaisesRegex(ValueError, "insurance"):
            self.build()

    def test_discontinuous_scan(self):
        del self.sources["elm-8"]["printed"]["370"]
        with self.assertRaisesRegex(ValueError, "print run"):
            self.build()
