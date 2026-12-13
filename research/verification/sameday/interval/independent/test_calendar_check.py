"""Run locally with unittest discovery. No PDFs or other implementation needed."""

from datetime import date, timedelta
from itertools import product
import json
from pathlib import Path
import unittest
from unittest.mock import patch

if __package__:
    from . import calendar_check as check
else:
    import calendar_check as check


class GridTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.requests, cls.answers = check.grid()

    def test_exact_coverage_and_order(self):
        # Strict order, admissibility and the exact count give coverage per block.
        blocks = [
            ("T", 285, 738330, 738338, 738334, 738334, 8),
            ("T", 1344, 1, 7, 1, 8, 7),
            ("C", 2730, 738330, 738343, None, None, None),
            ("C", 2730, 738939, 738952, None, None, None),
            ("C", 2730, 739609, 739622, None, None, None),
        ]
        for text in (self.requests, self.answers):
            self.assertTrue(text.isascii() and text.endswith("\n"))
            self.assertNotIn("\r", text)
            self.assertEqual(text.count("\n"), 9819)
        rows = iter(self.requests.splitlines())
        for tag, size, low, high, first_c, last_c, bound in blocks:
            previous = ()
            for _ in range(size):
                line = next(rows)
                self.assertRegex(line, rf"^{tag}(?:,(?:0|[1-9][0-9]*)){{4}}$")
                values = tuple(map(int, line[2:].split(",")))
                self.assertGreater(values, previous)
                previous = values
                if tag == "T":
                    p, u, c, n = values
                    self.assertTrue(low <= p <= u <= high and first_c <= c <= last_c)
                    self.assertTrue(u - p <= n <= bound)
                else:
                    p, a, r, e = values
                    self.assertTrue(low <= p < a < e <= high and p < r <= e)
        self.assertIsNone(next(rows, None))

    def test_grid_against_arithmetic_identities(self):
        for request, answer in zip(self.requests.splitlines(), self.answers.splitlines(), strict=True):
            self.assertRegex(answer, r"^(?:0|[1-9][0-9]*)(?:,(?:0|[1-9][0-9]*)){5}$")
            fields = map(int, request[2:].split(","))
            actual = tuple(map(int, answer.split(",")))
            if request.startswith("T"):
                p, u, c, n = fields
                self.assertEqual(actual, (p < c, u < c, p >= c, u >= c,
                                          p < c <= p + n, max(1, u - n) < c <= u))
            else:
                p, a, r, e = fields
                days, delay, candidate, capped, release, expiry = actual
                self.assertEqual((days, delay), (r - p, a - p - 1))
                self.assertEqual(candidate, a + days - 1)
                self.assertEqual(candidate, release)
                self.assertEqual(release - capped, max(0, release - e))
                self.assertEqual(expiry - e, delay)
                self.assertEqual(capped == release and expiry == e, delay == 0)

    def test_both_projections(self):
        # Each pair chooses one event for the earlier test and one for the later.
        for line in self.answers.splitlines()[:1629]:
            b = tuple(map(int, line.split(",")))
            pairs = {(b[i], b[j]) for i, j in product((0, 1), (2, 3))}
            self.assertEqual(len(pairs), 4 if b[0] != b[1] else 1)
            self.assertEqual(len({later for _, later in pairs}), 2 if b[0] != b[1] else 1)
            self.assertNotEqual((b[1], b[2]), (1, 1))

    def test_cutoff_boundaries(self):
        self.assertEqual(check.replay("T,1,1,1,7\n"), "0,0,1,1,0,0\n")
        self.assertEqual(check.replay("T,1,2,2,1\n"), "1,0,0,1,1,1\n")
        self.assertEqual(check.replay("T,1,1,2,1\n"), "1,1,0,0,1,0\n")
        self.assertEqual(check.replay("T,2,2,2,1\n"), "0,0,1,1,0,1\n")
        self.assertEqual(check.replay("T,2,2,2,0\n"), "0,0,1,1,0,0\n")

    def test_calendar_boundaries(self):
        self.assertEqual(check.replay("C,1,2,2,3\n"), "1,0,2,2,2,3\n")
        self.assertEqual(check.replay("C,1,3,3,4\n"), "2,1,4,4,4,5\n")
        self.assertEqual(check.replay("C,1,3,4,4\n"), "3,1,5,4,5,5\n")
        self.assertEqual(check.replay("C,1,5,2,7\n"), "1,3,5,5,5,10\n")
        leap = date(2024, 2, 29).toordinal()
        got = check.replay(f"C,{leap-1},{leap+1},{leap},{leap+2}\n")
        self.assertEqual(got, f"1,1,{leap+1},{leap+1},{leap+1},{leap+3}\n")

    def test_reject_malformed_or_out_of_domain(self):
        good = "T,1,2,2,1\n"
        for row in (
            "", "\n", good[:-1], good + "\n", good + "x", good.replace("\n", "\r\n"),
            "\ufeff" + good, " " + good, "# " + good, good + "C,1,2,3\n",
            "T,1,,2,1\n", "T,1,2,2,1,\n", "T,1,2,2,1,0\n", "X,1,2,2,1\n",
            *[f"T,{s},2,2,1\n" for s in ("01", "+1", "-1", "1.0", "1e0", '"1"', "１", "1 ")],
            "T,0,1,1,1\n", "T,1,1,0,1\n", "T,2,1,1,2\n", "T,1,3,1,1\n",
            "C,0,1,2,3\n", "C,1,1,2,3\n", "C,1,2,1,3\n", "C,1,3,2,3\n", "C,1,2,4,3\n",
        ):
            with self.subTest(row=row), self.assertRaises(ValueError):
                check.replay(row)


class ExampleTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(Path(__file__).with_name("examples.json").read_text(encoding="utf-8"))
        self.cases = {case["id"]: case for case in self.data["examples"]}

    def test_all_eight_examples(self):
        reports = {item["id"]: item for item in check.check_examples()}
        self.assertEqual([r["days"] for r in reports.values()], [467, 222, 240, 251, 238, 611, 202, 260])
        self.assertEqual(sum(len(row["physical_pages"]) for row in self.cases.values()), 18)
        self.assertIsNone(reports["earlier-467"]["release"])
        self.assertIsNone(reports["earlier-467"]["expiry"])
        self.assertEqual([k for k, r in reports.items() if r.get("capped")], ["earlier-3"])
        self.assertEqual(reports["2026-8"]["extra_days"], 186)
        self.assertEqual(reports["2026-8"]["last"], "2022-04-16")
        self.assertNotIn("last", self.cases["2026-8"]["published"])
        self.assertIn("16/04/20222", self.cases["2026-8"]["misprint"])

    def test_wrong_custody_endpoint_fails(self):
        self.cases["earlier-467"]["inputs"]["custody"] = "2025-03-07"
        with patch.object(Path, "read_text", return_value=json.dumps(self.data)):
            with self.assertRaisesRegex(ValueError, "earlier-467"):
                check.check_examples()

    def test_ordinary_addition_and_omitted_gap_fail(self):
        for key, field in [("2026-7", "release"), ("2026-8", "initial_release")]:
            case = self.cases[key]
            day = date.fromisoformat(case["inputs"]["custody"])
            ordinary = day + timedelta(days=case["published"]["days"])
            reported = date.fromisoformat(case["published"][field])
            self.assertEqual(ordinary, reported + timedelta(days=1))
        case = self.cases["2026-8"]
        case["published"]["expiry"] = case["inputs"]["expiry"]
        with patch.object(Path, "read_text", return_value=json.dumps(self.data)):
            with self.assertRaisesRegex(ValueError, "2026-8 expiry"):
                check.check_examples()


if __name__ == "__main__":
    unittest.main()
