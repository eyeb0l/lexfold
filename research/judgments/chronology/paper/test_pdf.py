"""Offline tests for reading order, paper locations and review coverage."""
from copy import deepcopy
from pathlib import Path
import unittest
from unittest.mock import patch

import verify_pdf as pdf


KEY = "2025-1"
COVER = "[2025] UKSC 1\nExample v Example\nJUDGMENT GIVEN ON\n1 February 2025"


def sample(*body):
    stream = pdf.scan(KEY, [COVER, *body])
    doc = {"citation": "[2025] UKSC 1", "pages": len(body) + 1}
    mentions, other = pdf.project({KEY: doc}, {KEY: stream})
    return mentions[KEY], other.get(KEY, [])


class ExtractionTests(unittest.TestCase):
    def test_folio_does_not_break_a_citation(self):
        numbered, other = sample(
            "Page 1\r\n1. Example [2020]\r\nUKSC \r\nPage 1",
            "Page 2\n23. Next example [2021]\u00a0UKSC 5.",
        )
        self.assertEqual(numbered, [
            {"target": "2020-23", "page": 2, "end_page": 3, "pin": "1"},
            {"target": "2021-5", "page": 3, "pin": "1"},
        ])
        self.assertFalse(other)

    def test_repetition_and_out_of_sequence_report_page(self):
        numbered, _ = sample(
            "1. Example [2018] UKSC 7.\n475. Another [2018] UKSC 7.\n2. [2018] UKSC 7."
        )
        self.assertEqual([item["pin"] for item in numbered], ["1", "1", "2"])
        self.assertEqual([item["target"] for item in numbered], ["2018-7"] * 3)

    def test_non_citations_and_missing_number_stay_separate(self):
        numbered, other = sample(
            "UKSC 2024/0001", "1. UK scope. 2017 SC\n(UKSC) 29, [2017] UKSC; [2017] NI 301."
        )
        self.assertFalse(numbered)
        self.assertEqual([item["kind"] for item in other], ["case-number", "report", "unnumbered"])
        self.assertEqual([item["pin"] for item in other], ["", "1", "1"])

    def test_missing_wrong_and_repeated_covers(self):
        with self.assertRaisesRegex(ValueError, "cover"):
            pdf.scan(KEY, ["[2025] UKSC 1", "1. Reasons"])
        with self.assertRaisesRegex(ValueError, "cover"):
            sample(COVER)
        with self.assertRaisesRegex(ValueError, "cover"):
            pdf.project({KEY: {"citation": "[2025] UKSC 2"}}, {KEY: pdf.scan(KEY, [COVER])})
        with self.assertRaisesRegex(ValueError, "Invalid page"):
            pdf.project({KEY: {"citation": "[2025] UKSC 1", "pages": 1}},
                        {KEY: pdf.scan(KEY, [COVER + "\n[2025] UKSC 1"])})

    def test_uncategorised_tokens_stop_the_scan(self):
        for text in ["1. [2025] UKSC ?", "1. uksc", "1. 2025 UKSC 4"]:
            with self.subTest(text=text), self.assertRaisesRegex(ValueError, "Unclassified"):
                sample(text)

    def test_dont_silently_repair_primary_reader(self):
        with self.assertRaisesRegex(ValueError, "Unexpected form"):
            sample("1. Example [2019] UKS C 55.")
        self.assertIsNone(pdf.key_from_token("[2019] UKS C 55"))
        self.assertEqual(pdf.key_from_token("[2019] UKS C 55", loose=True), "2019-55")

    def test_distinguish_space_from_identity_or_location_changes(self):
        main = {KEY: [[4, "2", "[2019] UKSC 17"]]}
        spaced = {KEY: [[4, "2", "[2019] UKS C 17"]]}
        self.assertEqual(pdf.reader_differences(main, spaced), [[KEY, 1, "[2019] UKS C 17"]])
        for entry in [[4, "2", "[2019] UKSC 7"], [3, "2", "[2019] UKSC 17"],
                      [4, "1", "[2019] UKSC 17"], [4, "2", "[2019] UKSC\f17"]]:
            with self.subTest(entry=entry), self.assertRaisesRegex(ValueError, "disagreement"):
                pdf.reader_differences(main, {KEY: [entry]})
        with self.assertRaisesRegex(ValueError, "counts differ"):
            pdf.reader_differences(main, {KEY: []})

    def test_identity_boundaries_and_replay(self):
        self.assertTrue(pdf.has_name("Wathen-\nFayed", "Wathen-Fayed"))
        self.assertFalse(pdf.has_name("section 3", "N3"))
        row = {"source": KEY, "ordinal": "1", "target": KEY, "pin": "1", "marker": "Example"}
        docs = {KEY: {"pages": 2}}
        for cover, reason, error in [
            (COVER.replace("Example", "Other"), "1. Example [2025] UKSC 1.", "target cover"),
            (COVER, "1. Other [2025] UKSC 1.", "citing name"),
        ]:
            with self.subTest(error=error), self.assertRaisesRegex(ValueError, error):
                pdf.extract(docs, [row], lambda *_: ([cover, reason],) * 2)

    def test_verify_bytes_before_loading_pdf_packages(self):
        doc = {"file": "test.pdf", "sha256": "0" * 64, "citation": "[2025] UKSC 1"}
        with patch.object(Path, "read_bytes", return_value=b"wrong edition"):
            with self.assertRaisesRegex(ValueError, "Wrong edition"):
                next(pdf.read_pair(Path("."), doc))


class RegisterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mentions = pdf.load(pdf.HERE / "mentions.json")
        cls.reviews = pdf.read_reviews()

    def test_full_offline_check(self):
        self.assertEqual(pdf.verify(), {
            "judgments": 130, "pages": 5392, "numbered": 567,
            "other": {"report": 6, "case-number": 13, "unnumbered": 1},
            "reviewed": 97, "pairs": 92, "citing": 51, "originals": False,
        })
        pairs = {(s, item["target"]) for s, entries in self.mentions.items() for item in entries}
        self.assertEqual(len(pairs), 518)
        self.assertEqual(len({s for s, _ in pairs}), 119)
        self.assertEqual(len({t for _, t in pairs if t in self.mentions}), 46)

    def test_non_paragraph_locations(self):
        self.assertEqual(self.mentions["2026-25"][10],
                         {"target": "2025-3", "page": 49, "pin": "heading before 125"})
        self.assertEqual(self.mentions["2026-25"][19],
                         {"target": "2025-3", "page": 70, "pin": "201"})
        annex = [(s, x) for s, entries in self.mentions.items() for x in entries if x["pin"] == "annex"]
        self.assertEqual(len(annex), 10)
        self.assertTrue(all(s == "2026-24" and x["target"] not in self.mentions for s, x in annex))

    def test_four_paragraphs_supply_twelve_pairs(self):
        series = ["2025-6", "2025-20", "2025-44"]
        sites = [("2026-4", "10"), ("2026-7", "27"), ("2026-10", "69"), ("2026-22", "63")]
        for source, pin in sites:
            self.assertEqual([row["target"] for row in self.reviews
                              if row["source"] == source and row["pin"] == pin], series)

    def test_count_each_wrap_and_reader_difference(self):
        data = pdf.load(pdf.HERE / "receipts.json")
        self.assertEqual(data["pypdf_differences"], [
            ["2024-29", 1, "[\n2024] UKSC 29"], ["2025-30", 12, "[2022] UKS C 32"],
        ])
        tokens = [x for stream in data["pdfium"].values() for _, _, x in stream[1:] if pdf.key_from_token(x)]
        self.assertEqual(sum("\n" in x for x in tokens), 65)
        self.assertEqual([x for x in tokens if "\f" in x], ["[2022] UKSC\f3"])

    def test_review_omission_duplicate_and_wrong_sites_fail(self):
        for field in ("source", "ordinal", "target", "page", "pin", "identity", "role"):
            rows = deepcopy(self.reviews)
            rows[0][field] = "changed"
            with self.subTest(field=field), self.assertRaises(ValueError):
                pdf.verify_reviews(self.mentions, rows)
        for rows in [self.reviews[:-1], self.reviews + self.reviews[:1]]:
            with self.assertRaisesRegex(ValueError, "Review sites"):
                pdf.verify_reviews(self.mentions, rows)


if __name__ == "__main__":
    unittest.main()
