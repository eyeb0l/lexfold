"""Changes that would reverse or overstate the conclusions of the note."""

from csv import DictReader
from datetime import date, datetime, time
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import calculations as dates
from readings import MOJ, check_paragraphs, check_pdfs, digest, extract, fingerprint, read
from verify import CAPTURES, HERE, RESEARCH, amendments, citations, compare_publications, results, unique, xml


class Handover(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.holidays = dates.calendar()

    def test_bank(self):
        row = dates.bank(self.holidays)
        self.assertEqual(row["deemed"], "2023-09-18")
        self.assertLess(row["counting_from_delivery_instead"], row["request"])
        self.assertLess(row["request"], row["acknowledgment_if_ordinary"])
        self.assertLess(row["acknowledgment_if_ordinary"], row["entry"])

    def test_no_date_for_unresolved_role(self):
        for at in (dates.EARLY, dates.LATE):
            event = datetime.combine(date(2025, 3, 14), at)
            self.assertEqual(dates.personal(event, None, self.holidays), "check recipient")
            self.assertEqual(dates.personal(event, False, self.holidays), "no date by this route")
            for uncertified in ("director", "executive", "security officer", 1, 0):
                with self.assertRaises(ValueError):
                    dates.personal(event, uncertified, self.holidays)

    def test_christmas_eve(self):
        eve = date(2025, 12, 24)
        for at, expected in ((dates.EARLY, "2025-12-24"), (dates.LATE, "2025-12-29")):
            self.assertEqual(dates.personal(datetime.combine(eve, at), True, self.holidays), expected)
        self.assertEqual(dates.claim(eve, self.holidays), date(2025, 12, 30))

    def test_saturday(self):
        saturday = date(2025, 3, 15)
        for at in (time.min, time.max):
            self.assertEqual(dates.personal(datetime.combine(saturday, at), True, self.holidays),
                             "2025-03-17")
        self.assertEqual(dates.claim(saturday, self.holidays), date(2025, 3, 18))

    def test_reject_calendar_outside_window(self):
        for outside in (date(2022, 12, 31), date(2026, 12, 31)):
            with self.subTest(outside=outside), self.assertRaises(ValueError):
                dates.claim(outside, self.holidays)

    def test_a_silent_calendar_change_could_move_both_dates(self):
        with self.assertRaises(ValueError):
            dates.bank(self.holidays | {date(2023, 9, 15)})

    def test_replay_detects_wrong_time_or_missing_day(self):
        with (dates.CLOCKS / "dates.csv").open(encoding="utf-8") as stream:
            rows = list(DictReader(stream))
        for bad in (rows[:-1], [rows[0]] + rows[:-1]):
            with self.assertRaises(ValueError):
                dates.compare(bad, self.holidays)
        rows[1]["email_163000"] = rows[1]["email_162959"]
        with self.assertRaises(ValueError):
            dates.compare(rows, self.holidays)

    def test_gaps_depend_on_the_method(self):
        run = dates.run()["calendar"]
        self.assertEqual(run["dates"], 638)
        self.assertEqual(run["cutoff_changes"], 442)
        self.assertEqual(run["equal_postal_dates_in_earlier_study"], 443)
        for at, largest in (("16:29:59", 6), ("16:30:00", 5)):
            gaps = run["handover"][at]["by_gap_in_days"]
            self.assertEqual(sum(gaps.values()), 638)
            self.assertEqual((min(map(int, gaps)), max(map(int, gaps))), (1, largest))


class Passages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = xml(RESEARCH.parent / "data/raw/uksi-1998-3132.xml.gz")

    def test_expected_register(self):
        self.assertEqual(results(), read("results.json"))

    def test_qualifying_condition(self):
        for section, name, old, new in (
            ("6.3", "6.3(1)(a)", "6.5", "6.9"),
            ("6.3", "6.3(1)(c)", "6.9", "6.5"),
            ("6.20", "6.20(1)(a)", "6.22", "6.23"),
            ("6.20", "6.20(1)(c)", "6.23", "6.22"),
            ("6.5", "6.5(3)(b)", "a senior position", "a position"),
            ("6.22", "6.22(3)", "6.5(3)", "6.5(2)"),
            ("6.22", "6.22(2)(a)", "6.23", "6.23(2)(a)"),
            ("6.26", "6.26 date", "before", "by"),
            ("6.26", "6.26", "form, served within the United Kingdom", "form within the United Kingdom, served"),
            ("6.2", "6.2(a)", "the part of the United Kingdom", "the United Kingdom"),
            ("6.14", "6.14", "second business day", "second day"),
        ):
            with self.subTest(target=name), self.assertRaises(ValueError):
                pages = read("ministry.json")["pages"]
                row = pages[MOJ + "part06"]["sections"][section]
                row[name] = row[name].replace(old, new)
                compare_publications(self.base, pages)

    def test_distinguish_request_from_entry(self):
        for page, section, key, before, after in (
            ("part10", "10.3", "10.3(1)(b)", "14 days", "14 business days"),
            ("part12", "12.3", "12.3(1)", "judgment is entered", "judgment is requested"),
            ("part12", "12.3", "12.3(1)(b)", "has expired", "will expire"),
            ("part13", "13.2", "13.2", "must", "may"),
            ("part13", "13.3", "13.3(1)", "may", "must"),
        ):
            with self.subTest(key=key):
                pages = read("ministry.json")["pages"]
                block = pages[MOJ + page]["sections"][section]
                self.assertIn(before, block[key])
                block[key] = block[key].replace(before, after)
                with self.assertRaises(ValueError):
                    compare_publications(self.base, pages)

    def test_titles_on_list(self):
        pages = read("ministry.json")["pages"]
        group = pages[MOJ + "part06/pd_part06a"]["sections"]["6.1"]
        group["PD 6A 6.2(1)"] += " or security officer"
        with self.assertRaises(ValueError):
            compare_publications(self.base, pages)

    def test_printed_rule_number_in_fbn(self):
        base = xml(RESEARCH.parent / "data/raw/uksi-1998-3132.xml.gz")
        company = unique(base, "rule-6.5-3-b")
        number = next(node for node in company.iter() if node.text == "b")
        number.text = "e"
        with self.assertRaisesRegex(ValueError, "paragraph"):
            amendments(base)

    def test_amending_route(self):
        made = xml(CAPTURES / "uksi-2011-88-made.xml.gz")
        clause = unique(made, "article-4-n-i")
        for el in clause.iter():
            if el.text:
                el.text = el.text.replace("delete", "retain")
        with patch("verify.xml", side_effect=lambda p: made if "2011-88" in p.name else xml(p)):
            with self.assertRaises(ValueError):
                amendments(self.base)

    def test_ministry_checks_headings(self):
        fragment = '<h3 id="6.22">Personal service</h3><p>A <b>document.</b></p>'
        self.assertEqual(extract(fragment, "6.22", {0: "passage"}), {"passage": "A document."})
        for broken in ("", fragment + "\n" + fragment, fragment.split("<p>")[0]):
            with self.assertRaises(ValueError):
                extract(broken, "6.22", {0: "passage"})

    def test_missing_observation(self):
        cases = read("judgments.json")
        del cases["bank"]["paragraphs"]["181"]
        with self.assertRaises(ValueError):
            citations(cases, (HERE / "essay.md").read_text(encoding="utf-8"))

    def test_pdf_comparison(self):
        raw = b"%PDF-1.4\nIllustrative bytes"
        record = {"transcripts": {"sample": {"sha256": digest(raw), "bytes": len(raw)}}}
        with TemporaryDirectory() as scratch, patch("readings.read", return_value=record):
            path = Path(scratch) / "sample.pdf"
            path.write_bytes(raw)
            self.assertEqual(check_pdfs(path.parent), 1)
            for other in (raw[:-1], raw.replace(b"bytes", b"edits")):
                path.write_bytes(other)
                with self.assertRaises(ValueError):
                    check_pdfs(path.parent)

    def test_private_copy(self):
        text = "14 September, 2023.  The second day."
        pair = {"sample": {"paragraphs": {"7": fingerprint(text)}}}
        with TemporaryDirectory() as scratch, patch("readings.read", return_value=pair):
            f = Path(scratch) / "sample-7.txt"
            f.write_text("14 SEPTEMBER 2023\nthe second day")
            self.assertEqual(check_paragraphs(f.parent), 1)
            f.write_text(text.replace("14", "15"))
            with self.assertRaises(ValueError):
                check_paragraphs(f.parent)


if __name__ == "__main__":
    unittest.main()
