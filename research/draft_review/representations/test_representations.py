"""Adversarial checks of the four trigger dates and the separate record of authority."""
from copy import deepcopy
from datetime import date, timedelta
from itertools import combinations
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from records import HERE, Main, passage, read
import verify


def d(month, day):
    return date(2025, month, day)


class EIR(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read(HERE / "sources.json")
        cls.timeline = verify.dates(cls.data)
        cls.closed = verify.holidays()
        cls.rows = verify.replay(cls.timeline, cls.closed)

    def test_exact_anchors(self):
        self.assertEqual(self.timeline, (d(1, 13), (d(2, 14), d(2, 20), d(3, 11), d(3, 14)), d(4, 25)))
        self.assertEqual([r["elapsed_to_notification"] for r in self.rows["candidates"]], [47, 43, 30, 27])
        self.assertEqual([r["day_40"] for r in self.rows["candidates"]],
                         [d(4, 14), d(4, 22), d(5, 12), d(5, 15)])

    def test_published_figures_and_links(self):
        article = (HERE / "essay.md").read_text(encoding="utf-8")
        verify.check_article(article, self.rows)
        for original, amended in (
            ("Day 43", "Day 42"), ("| 22 April |", "| 17 April |"),
            ("date=2025-03-11", "date=2025-03-14"), ("| [14 February]", "| 14 February")
        ):
            with self.subTest(original=original), self.assertRaisesRegex(ValueError, "article"):
                verify.check_article(article.replace(original, amended), self.rows)

    def test_earlier_receipt_can_only_hurt(self):
        # The first request and actual review bound all possible receipt days.
        # No resolution of the 14 February email is needed for this conclusion.
        first, (_, express, _, _), answer = self.timeline
        for receipt in verify.days(first, express):
            self.assertGreaterEqual(verify.count(receipt, answer, self.closed), 43)
        self.assertEqual(self.rows["earliest_passing_receipt"], d(2, 25))
        self.assertEqual(verify.step(d(2, 24), 40, self.closed), d(4, 24))
        self.assertEqual(verify.step(d(2, 25), 40, self.closed), answer)

    def test_english_calendar_would_lose_easter(self):
        self.assertEqual(self.rows["weekdays_excluded"], [d(3, 17), d(4, 18), d(4, 21)])
        english = self.closed - {d(3, 17)}
        self.assertEqual(verify.step(d(2, 20), 40, english), d(4, 17))
        with self.assertRaisesRegex(ValueError, "calendar mismatch"):
            verify.replay(self.timeline, english)

    def test_count_through_a_closed_day_gives_wrong_answer(self):
        trigger = d(2, 19)
        self.assertEqual(verify.step(trigger, 40, self.closed), d(4, 17))
        for i in range(18, 22):
            self.assertEqual(verify.count(trigger, d(4, i), self.closed), 40)
            self.assertGreater(d(4, i), verify.step(trigger, 40, self.closed))
            self.assertEqual(verify.step(d(4, i), -40, self.closed), d(2, 20))

    def test_receipt_and_arrival_in_legal_are_distinct(self):
        express, legal = self.rows["candidates"][1::2]
        self.assertFalse(express["within_ceiling"])
        self.assertTrue(legal["within_ceiling"])
        self.assertEqual((legal["day_40"] - express["day_40"]).days, 23)

    def test_intermediate_date_can_separate_the_two_emails(self):
        first, second = self.timeline[1][:2]
        self.assertEqual(verify.count(first, d(4, 17), self.closed), 43)
        self.assertEqual(verify.count(second, d(4, 17), self.closed), 39)
        self.assertEqual(self.rows["separating_windows"][0],
                         dict(first=d(4, 15), last=d(4, 22), dates=8, working_dates=4))

    def test_count_minimum_sets_by_enumerating_every_pair_and_triple(self):
        # Compute the yes/no answers anew from the dates strictly between
        # receipt and notification. Do not use the separation windows.
        candidates = self.timeline[1]
        days = list(verify.days(d(3, 14), d(5, 16)))
        flags = {
            day: [verify.count(t, day - timedelta(days=1), self.closed) < 40 for t in candidates]
            for day in days
        }

        def distinguishes(panel):
            return len(set(zip(*(flags[a] for a in panel)))) == 4

        self.assertFalse(any(distinguishes(pair) for pair in combinations(days, 2)))
        panels = [p for p in combinations(days, 3) if distinguishes(p)]
        self.assertEqual(len(panels), 480)
        self.assertEqual(len(panels), self.rows["minimum_sets_of_three_dates"])
        business = sum(all(verify.working(a, self.closed) for a in p) for p in panels)
        self.assertEqual(business, 156)
        self.assertEqual(business, self.rows["working_dates_only"])

    def test_same_day_limits_not_distinguishable(self):
        with self.assertRaisesRegex(ValueError, "Check limits"):
            verify.signatures((d(4, 14), d(4, 14), d(5, 12), d(5, 15)), self.closed)

    def test_bad_dates_in_notice(self):
        for page, idx in ((3, 3), (3, 4), (3, 12), (4, 8), (6, 1), (7, 2), (7, 3), (8, 1)):
            with self.subTest(page=page, position=idx), self.assertRaises(ValueError):
                other = deepcopy(self.data)
                other["warwickshire"]["selected"][str(page)]["dates"][idx - 1] = "17 March 2025"
                verify.dates(other)

    def test_no_silent_correction_of_malformed_year(self):
        self.assertEqual(self.data["rhondda"]["selected"]["4"]["dates"][1], "6 November 20213")
        with self.assertRaises(ValueError):
            verify.dated(self.data, "rhondda", 4, 2)

    def test_upper_bound_needs_no_holiday_assumption(self):
        data = verify.other_decisions(self.data)
        self.assertEqual(data["manchester"]["maximum_working_days"], 36)
        self.assertEqual(data["ohanlon"]["first_letter_after_calendar_days"], 18)

    def test_notification_is_not_the_date_given_to_regulator(self):
        altered = deepcopy(self.data)
        altered["hse"]["selected"]["4"]["dates"][1] = "5 August 2021"
        with self.assertRaisesRegex(ValueError, "HSE notice"):
            verify.other_decisions(altered)

    def test_changed_tribunal_direction(self):
        altered = deepcopy(self.data)
        altered["upper"]["selected"]["3"]["dates"][1] = "14 May 2020"
        with self.assertRaisesRegex(ValueError, "HSE notice"):
            verify.other_decisions(altered)

    def test_truncated_or_double_main(self):
        for doc in (b"<div></div>", b"<main>text", b"<main></main><main></main>"):
            with self.assertRaises(ValueError):
                Main().extract(doc)

    def test_script_cannot_supply_an_anchor(self):
        html = b"<main><script>11 March 2025</script><p>21 March 2025</p></main>"
        with self.assertRaisesRegex(ValueError, "source passage"):
            passage(Main().extract(html), ["11 March 2025"], "control")

    def test_duplicate_input_key(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "source"
            path.write_text('{"p": {"dates": [], "dates": []}}')
            with self.assertRaisesRegex(ValueError, "Duplicate key"):
                read(path)

    def test_duplicate_row_in_calendar(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "dates.csv"
            original = (verify.CLOCKS / "dates.csv").read_text()
            path.write_text(original + original.splitlines()[2] + "\n")
            with self.assertRaisesRegex(ValueError, "Duplicate calendar"):
                verify.published(d(1, 13), d(4, 25), self.closed, path)


if __name__ == "__main__":
    unittest.main()
