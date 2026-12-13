"""Offline checks on the comparison and its failure modes."""
from collections import Counter
from copy import deepcopy
from unittest import TestCase, main
from unittest.mock import patch

import verify_agreements as review


class Agreements(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pairs = review.inputs()
        cls.rows = review.locations.load(review.HERE / "results.json")

    def test_reported_counts(self):
        self.assertEqual(review.check(self.pairs, self.rows), {
            ("same", "shared"): 49, ("same", "line"): 2, ("part", "line"): 1,
            ("distinct", "shared"): 1, ("distinct", "line"): 3, ("distinct", "different"): 1,
        })
        self.assertEqual(sum(len(r["pin"]) for r in self.rows), 189)

    def test_years_and_paragraph_comparison(self):
        annual, shared, different_focus = Counter(), Counter(), Counter()
        for row in self.rows:
            citation = row["citation"]
            annual[citation[1:5], row["overlap"]] += 1
            case, _ = self.pairs[citation]
            web, paper = case["web"], case["paper"]
            if set(web["pin"]) & set(paper["pin"]):
                shared[row["overlap"]] += 1
            if web["focus"] != paper["focus"]:
                different_focus[row["overlap"]] += 1
        self.assertEqual(annual, {("2024", "same"): 22, ("2024", "distinct"): 2,
                                  ("2025", "same"): 15, ("2025", "distinct"): 3,
                                  ("2026", "same"): 14, ("2026", "part"): 1})
        self.assertEqual(shared, {"same": 51, "part": 1, "distinct": 3})
        self.assertEqual(different_focus, {"same": 7, "part": 1, "distinct": 5})

    def test_missing_duplicate_reordered_or_outside(self):
        for rows in (self.rows[:-1], self.rows + [self.rows[0]], self.rows[::-1],
                     [dict(self.rows[0], citation="[2024] UKSC 5")] + self.rows[1:]):
            with self.assertRaises(ValueError):
                review.check(self.pairs, rows)

    def test_malformed_records(self):
        for change in ({"overlap": "yes"}, {"authority": "same"}, {"case": ""},
                       {"why": " "}, {"why": self.rows[1]["why"]}, {"extra": 1},
                       {"pin": [121]}, {"pin": [121, 122, 122]}, {"pin": [122, 121]},
                       {"pin": [True, 121, 122]}, {"pin": [121.0, 122]}, {"pin": [121, 122, 999]},
                       {"additional": [{"number": 121, "page": 37}]}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                review.check(self.pairs, [dict(self.rows[0], **change)] + self.rows[1:])

    def test_one_extra_needs_its_own_physical_page(self):
        for value in ([], [{"number": 197, "page": 64}], [{"number": 197, "page": 65.0}]):
            rows = deepcopy(self.rows)
            next(r for r in rows if r["additional"])["additional"] = value
            with self.assertRaises(ValueError):
                review.check(self.pairs, rows)
        rows = deepcopy(self.rows)
        extra = next(r for r in rows if r["additional"])
        extra["additional"].clear()
        extra["pin"].remove(197)
        with self.assertRaises(ValueError):
            review.check(self.pairs, rows)

    def test_wrong_original_location_or_digest(self):
        case, _ = self.pairs["[2025] UKSC 33"]
        expected = {197: review.EXTRA["[2025] UKSC 33", 197]}
        page, token = expected[197]
        html = [[197, 399, 192, token, []]]
        pdf = [[197, page, 64, 192, token, []]]
        for index, wrong in ((1, page - 1), (4, "0" * 64)):
            bad = deepcopy(pdf)
            bad[0][index] = wrong
            for second in (bad, pdf):
                with patch.object(review, "extract", return_value=("", 2, 0, html, bad, second)):
                    with self.assertRaises(ValueError):
                        review.originals(None, case, [197], expected)


if __name__ == "__main__":
    main()
