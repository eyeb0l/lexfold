"""Regression tests for the calendar, study boundary and proof inventory."""
import json
import unittest
from dataclasses import replace
from datetime import date
from unittest.mock import patch

import calendars as c
import verify


class Rules(unittest.TestCase):
    def test_all_observations(self):
        table = {"000": "00000", "001": "11000", "010": "00011", "011": "11111",
                 "100": "10010", "101": "11010", "110": "10111", "111": "11111"}
        for pattern, expected in table.items():
            self.assertEqual("".join(c.signatures([pattern])), expected)

    def test_every_subset_including_controls(self):
        summary = c.separation()
        self.assertEqual(summary["subsets"], 64)
        self.assertEqual(summary["separating"], 8)
        self.assertEqual(summary["shortest"], [["100", "110", "010"]])
        self.assertEqual(summary["signatures"], ["110", "000", "010", "111", "011"])

    def test_pairs_that_force_the_three_rows(self):
        for row, left, right in (("100", 4, 5), ("110", 2, 3), ("010", 3, 5)):
            without = c.signatures([b for b in c.ROWS if b != row])
            self.assertEqual(without[left - 1], without[right - 1])
            full = c.signatures(c.ROWS)
            self.assertNotEqual(full[left - 1], full[right - 1])

    def test_limits_on_inference(self):
        for pattern in c.ROWS:
            yes = c.signatures([pattern])
            self.assertNotEqual(yes.count("1"), 1)
            self.assertEqual(yes[0] != pattern[0], pattern == "011")

    def test_counterexamples_outside_the_domain(self):
        for rows in (("100", "001", "010"), ("101", "110", "010")):
            self.assertEqual(len(set(c.signatures(rows))), 5)
            self.assertFalse(set(c.ROWS[:3]).issubset(rows))

    def test_missing_upload_condition_detected(self):
        original = c.checks

        def duplicate(e, u, f):
            answer = original(e, u, f)
            answer[2] = answer[0]
            return answer

        with patch.object(c, "checks", duplicate), self.assertRaisesRegex(ValueError, "separating subset"):
            c.separation()


class Calendar(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = json.loads((c.HERE / "cases.json").read_text())
        cls.examples = c.examples()

    def test_three_year_game(self):
        (x, after), (y, before) = self.examples[:2]
        self.assertEqual(x, y)
        self.assertEqual((x.effective, x.on), (date(2022, 2, 1), date(2025, 2, 1)))
        self.assertEqual((before, after), (date(2025, 1, 15), date(2025, 2, 3)))
        self.assertEqual(c.compare(x, before)[1], "110,10111,transition,1,1")
        self.assertEqual(c.compare(x, after)[1], "100,10010,transition,1,1")

    def test_final_day_and_first_inactive_day(self):
        x, _ = self.examples[0]
        self.assertEqual(c.bits(c.observations(x, x.on - c.DAY)), "110")
        self.assertEqual(c.bits(c.observations(x, x.on)), "100")
        self.assertEqual(c.bits(c.observations(x, x.filed)), "100")

    def test_supersession_after_upload(self):
        film, upload = self.examples[2]
        later, _ = self.examples[5]
        self.assertEqual(film.phase, "pre")
        self.assertEqual(film.on, date(2025, 3, 3))
        self.assertEqual(replace(film, on=date(2025, 4, 3)), later)
        self.assertEqual(c.compare(film, upload)[1], "010,00011,transition,0,0")
        self.assertEqual(c.compare(later, upload)[1], "011,11111,transition,1,1")

    def test_date_controls(self):
        for index, result in ((3, "111,11111,transition,1,1"), (4, "000,00000,transition,0,0")):
            self.assertEqual(c.compare(*self.examples[index])[1], result)

    def test_reject_unordered_or_incompatible_examples(self):
        game, film = self.raw[0], self.raw[2]
        for bad in (dict(game, start="2024-10-31"), dict(game, filed="2025-03-19"),
                    dict(game, upload=game["last"]), dict(game, upload="2025-03-21"),
                    dict(game, through="2025-01-30"), dict(game, event="supersession"),
                    dict(game, completed=game["last"]), dict(film, effective="2025-01-16"),
                    dict(film, completed=film["upload"]), dict(film, completed="2025-03-03"),
                    dict(film, event="expiry"), dict(film, scheme="television")):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                c.parse(bad)

    def test_reject_corrupt_data(self):
        game = self.raw[0]
        for bad in (dict(game, effective="20220201"), dict(game, pattern="110"),
                    dict(game, passes=[1, 0, 0, 1, 0]), dict(game, passes=[True] * 5),
                    dict(game, extra="unused")):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                c.parse(bad)
        with self.assertRaisesRegex(ValueError, "Repeated JSON key"):
            json.loads('{"id":1,"id":2}', object_pairs_hook=c.timing.unique)

    def test_replay_does_not_silently_drop_fields(self):
        x, upload = self.examples[0]
        for bad in (replace(x, claim=x.filed - c.DAY), replace(x, accompanies=False),
                    replace(x, completion="failed"), replace(x, event="revocation")):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                c.compare(bad, upload)

    def test_earlier_cases(self):
        prior = c.report()[0]["earlier"]
        self.assertEqual(len(prior), 7)
        for case, limb, survives in (("expiry-before", True, False), ("expiry-transition", True, True),
                                     ("expiry-ordinary", False, False), ("replaced-before", True, True)):
            answer = prior[case]
            self.assertEqual((answer["pattern"], answer["first"], answer["dateTest"], answer["survives"]),
                             ("110", True, limb, survives))

    def test_grid_boundaries_and_unique_inputs(self):
        rows = list(c.grid())
        self.assertEqual(len(rows), 4014)
        self.assertEqual(len({c.compare(*row)[0] for row in rows}), len(rows))
        for index in range(3):
            for delta in (-c.DAY, c.DAY * 0, c.DAY):
                self.assertTrue(any(x.effective == (x.end, u, x.filed)[index] + delta for x, u in rows))
                self.assertTrue(any(x.on == (x.end, u, x.filed)[index] + delta for x, u in rows))
                self.assertTrue(any(x.on == (x.end, u, x.filed)[index] + delta + c.DAY for x, u in rows))
        self.assertTrue(any(u == x.filed for x, u in rows))
        self.assertTrue(any(u < x.effective for x, u in rows))

    def test_frozen_trace(self):
        summary, requests, answers = c.report()
        self.assertEqual(len(requests.splitlines()), len(answers.splitlines()))
        self.assertEqual(summary["trace_rows"], 4038)
        self.assertEqual(summary["grid"]["grants_after_upload"], 729)
        self.assertEqual(summary["grid"]["patterns"]["001"], 405)
        self.assertNotIn("101", summary["grid"]["patterns"])


class ProofInventory(unittest.TestCase):
    def test_independent_statements(self):
        self.assertEqual(len(verify.inventory()), 15)
        source = verify.source
        with patch.object(verify, "source", lambda name: source(name).replace(
                ":= necessary_and_sufficient", ":= sufficient") if name == "Statements" else source(name)):
            with self.assertRaisesRegex(ValueError, "statement inventory"):
                verify.inventory()


if __name__ == "__main__":
    unittest.main()
