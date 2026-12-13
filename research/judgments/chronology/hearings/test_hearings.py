"""Exercise the study offline, including synthetic covers and case records."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest

import check
from originals import cover, header, leads, read_copy


class DateTests(unittest.TestCase):
    def test_shared_year_across_months(self):
        self.assertEqual(check.hearing_days("30 April and 1 May 2025"),
                         ["2025-04-30", "2025-05-01"])
        self.assertEqual(check.hearing_days("9 October and 18 November 2024"),
                         ["2024-10-09", "2024-11-18"])

    def test_explicit_days_only(self):
        self.assertEqual(check.hearing_days("2, 3, 4 and 5 December 2024"),
                         [f"2024-12-0{n}" for n in range(2, 6)])
        self.assertEqual(check.hearing_days("1 and 5 March 2024"), ["2024-03-01", "2024-03-05"])
        self.assertEqual(check.hearing_days("29 February 2024"), ["2024-02-29"])

    def test_dates_requiring_review(self):
        for expression in ("29 February 2025", "31 April 2024", "19 and 19 June 2025",
                           "18 and 12 May 2025", "1–5 March 2024", "May 2025",
                           "31 December and 2 January 2025", "1, 2 April and 3 May 2025",
                           "14 January 2025 or 19 January 2025"):
            with self.subTest(expression=expression), self.assertRaises(ValueError):
                check.hearing_days(expression)

    def test_cover_citation_and_both_date_labels(self):
        text = "[ 2024] UKSC 29\nJUDGMENT GIVEN ON\r\n16 September 2024\nHeard on 26 and 27 June 2023"
        self.assertEqual(cover(text, "[2024] UKSC 29"),
                         dict(hearing="26 and 27 June 2023", handed="16 September 2024"))
        for altered in (text.replace("29", "2"), text + " [2024] UKSC 39",
                        text.replace("Heard on 26 and 27 June 2023", "Determined on the papers"),
                        text.replace("GIVEN ON", "DATE UNKNOWN")):
            with self.subTest(altered=altered), self.assertRaises(ValueError):
                cover(altered, "[2024] UKSC 29")


class MetadataTests(unittest.TestCase):
    parent = dict(key="2024-40", citation="[2024] UKSC 40", handed="2024-12-01")
    markup = """<article>
        <p id="case-id">UKSC/2024/0001</p>
        <p id="neutral-citation-number">[2024] UKSC 40</p>
        <h3 id="judgment-date">Judgment date</h3>
        <p id="judgment-date">1 December 2024</p>
        <h4 id="judgment-summary-date">18 December 2024</h4>
        <h4 id="full-hearing">Full hearing</h4>
        <p id="hearing-start-date">1 October 2024</p>
        <p id="hearing-end-date">1 October 2024</p>
        <h4 id="additional-hearing">Additional hearing</h4>
        <p id="hearing-start-date">2 November 2024</p>
        <p id="hearing-end-date">2 November 2024</p>
        <h3 id="judgment-details">Judgment details</h3>
        <p id="hearing-start-date">1 January 2020</p></article>"""

    def listing(self, markup):
        return header(markup.encode()).listing("UKSC/2024/0001", self.parent, lead=False)

    def test_both_hearings_and_only_the_header(self):
        self.assertEqual(self.listing(self.markup), [["full", "2024-10-01", "2024-10-01"],
                                                   ["additional", "2024-11-02", "2024-11-02"]])

    def test_broken_or_misattributed_header(self):
        for old, new in (("2024/0001", "2024/0002"), ("UKSC 40", "UKSC 41"),
                         ("1 December", "18 December"), ("hearing-end-date", "hearing-start-date"),
                         ("additional-hearing", "permission-hearing")):
            with self.subTest(old=old), self.assertRaises(ValueError):
                self.listing(self.markup.replace(old, new, 1))

    def test_receipt_rejects_substitution(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "test.html"
            path.write_bytes(b"other version")
            with self.assertRaisesRegex(ValueError, "Different bytes"):
                read_copy(root, dict(http=200, file=path.name, sha256="0" * 64))

    def test_review_prompts_keep_dates_and_words_separate(self):
        paragraphs = ["31 January 2024", "The minister announced a policy.",
                      "15th February, 2024 and 15 February 2024",
                      "The court gave its decision with reasons to follow.", "1 March 2024"]
        self.assertEqual(leads(paragraphs, "2024-01-31", "2024-03-01"),
                         (["2024-02-15"], [2, 4]))

    def test_duplicate_key_is_not_a_correction(self):
        with self.assertRaises(ValueError):
            check.unique([("2025-12", {}), ("2025-12", {})])


class CorpusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = check.check()

    def test_coverage_and_days(self):
        self.assertEqual(len(self.rows), 130)
        self.assertEqual(sum(len(row["listings"]) for row in self.rows.values()), 161)
        lengths = Counter(len(row["dates"]) for row in self.rows.values())
        self.assertEqual(lengths, {1: 54, 2: 65, 3: 10, 4: 1})
        self.assertEqual(sum(n * count for n, count in lengths.items()), 218)
        self.assertEqual(len({row["pdf_sha256"] for row in self.rows.values()}), 130)

    def test_appeal_specific_dates_and_source_order(self):
        self.assertEqual(self.rows["2025-3"]["dates"], ["2024-10-09", "2024-11-18"])
        self.assertEqual(self.rows["2025-30"]["alternatives"], [
            dict(kind="component", case="UKSC/2024/0045", start="2025-01-15", end="2025-01-15"),
            dict(kind="component", case="UKSC/2024/0055", start="2025-01-16", end="2025-01-16")])
        atkins = self.rows["2026-17"]
        self.assertEqual(atkins["listings"]["UKSC/2024/0123"][-1][1], "2025-05-19")
        self.assertEqual(atkins["alternatives"][0]["end"], "2025-06-18")
        self.assertEqual(atkins["end"], "2025-06-19")
        disputed = self.rows["2024-42"]
        self.assertEqual(disputed["start"], "2024-10-15")
        self.assertEqual(disputed["alternatives"], [
            dict(kind="conflict", case="UKSC/2023/0043", start="2024-10-16", end="2024-10-17")])

    def test_decisions_do_not_extend_argument_or_replace_reasons(self):
        self.assertEqual({k for k, v in self.rows.items() if v["earlier_outcome"]},
                         {"2024-30", "2025-38", "2026-32"})
        daly = self.rows["2025-38"]
        self.assertEqual((daly["end"], daly["earlier_outcome"]["date"], daly["handed"]),
                         ("2024-10-23", "2024-11-19", "2025-11-12"))
        self.assertEqual(daly["earlier_outcome"]["scope"], "Daly only")
        self.assertEqual(self.rows["2026-32"]["alternatives"], [])

    def test_rederive_instead_of_trusting_a_reported_date(self):
        altered = deepcopy(self.rows)
        altered["2025-3"]["dates"].append("2024-10-10")
        self.assertEqual(check.reconstruct(recorded=altered), self.rows)
        altered["2025-3"]["evidence"]["handed"] = "18 November 2024"
        with self.assertRaisesRegex(ValueError, "delivery"):
            check.reconstruct(recorded=altered)

    def test_linked_case_cannot_disappear(self):
        altered = deepcopy(self.rows)
        del altered["2025-30"]["listings"]["UKSC/2024/0055"]
        with self.assertRaisesRegex(ValueError, "coverage"):
            check.reconstruct(recorded=altered)


if __name__ == "__main__":
    unittest.main()
