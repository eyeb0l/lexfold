"""Independent data audit and targeted negative checks. No network or Lean needed."""

import csv
import json
import unittest
from bisect import bisect_right
from copy import deepcopy
from datetime import date, time
from itertools import product
from runpy import run_path

import calendars
import sources
from proofs import HERE
from sources import DAY, FIRST, LAST, RESEARCH, SPECIAL


class Audit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.docs, _ = sources.statutes()
        cls.parts = sources.publications()
        cls.api = json.loads(cls.parts["calendar.json"])
        cls.closed = {
            key: {date.fromisoformat(row["date"]) for row in value["events"]}
            for key, value in cls.api.items()
        }

    def test_all_csv_values_by_bisection(self):
        """Use global ordered lists, independently of the finite-window search."""
        uk = set.union(*self.closed.values())
        whole = [FIRST + i * DAY for i in range((LAST - FIRST).days + 1)]
        days = [d for d in whole if d.weekday() < 5]
        local = [d for d in days if d not in self.closed["england-and-wales"]]
        national = [d for d in days if d not in uk]
        counterfactual = [d for d in days if d not in uk - {SPECIAL}]
        with (HERE / "dates.csv").open(newline="", encoding="ascii") as stream:
            records = csv.reader(stream)
            self.assertEqual(tuple(next(records)), calendars.COLUMNS)
            for row, t in zip(records, whole[:638], strict=True):
                i, j = bisect_right(local, t), bisect_right(national, t)
                due, next_day = national[j + 39], national[j + 40]
                expected = [
                    t,
                    local[bisect_right(local, t + DAY)],
                    local[i + 1],
                    t if t in local else local[i],
                    local[i],
                    due,
                    next_day,
                    local[i + 39],
                    counterfactual[bisect_right(counterfactual, t) + 39],
                    (next_day - due).days - 1,
                ]
                self.assertEqual(row, list(map(str, expected)))

    def test_arbitrary_service_calendars(self):
        for flags in product((False, True), repeat=7):
            working = [i for i, b in enumerate(flags) if b] + [7, 8]
            post = calendars.service(working, "post", time(10), 1)
            claim = [i for i in working if i > 1][1]
            self.assertEqual(post == claim, flags[2])
            if not flags[2]:
                self.assertEqual(claim, min(i for i in working if i > post))
            self.assertEqual(
                calendars.service(working, "electronic", time(16, 29, 59), 1) == 1, flags[1]
            )
            self.assertGreater(calendars.service(working, "electronic", time(16, 30), 1), 1)

    def test_distinct_fax_inputs(self):
        self.assertEqual(calendars.service([0, 1, 2], "fax", time(16, 30), 0), 1)
        self.assertEqual(calendars.service([0, 1, 2], "fax", time(16, 30), 1), 2)

    def test_old_checks_conflate_friday_and_monday(self):
        old = run_path(str(RESEARCH / "information/test_refactors.py"))
        uk = set.union(*self.closed.values())
        trigger = date(2025, 1, 17)
        for day, expected in [(14, 40), (15, 40), (16, 40), (17, 40), (18, 41)]:
            end = date(2025, 3, day)
            span = [trigger + i * DAY for i in range(1, (end - trigger).days + 1)]
            total = sum(d.weekday() < 5 and d not in uk for d in span)
            self.assertEqual(total, expected)
            for a, n in [(total, 0), (0, total)]:
                facts = old["Review"](True, a, n, False, True, False, False, (False,) * 3)
                for fn in ("source_review", "draft_review"):
                    self.assertEqual(bool(old[fn](facts)), day == 18)
            self.assertEqual(end <= date(2025, 3, 14), day == 14)

    def test_non_numeric_requirements_survive(self):
        old = run_path(str(RESEARCH / "information/test_refactors.py"))
        case = old["Review"](True, 2, 39, True, True, False, True, (True, True, False))
        for fn in ("source_review", "draft_review"):
            self.assertEqual(old[fn](case), {"time to notify", "remedial notice"})

    def test_missing_extra_holiday(self):
        bad = deepcopy(self.api)
        events = bad["scotland"]["events"]
        events.remove(next(e for e in events if e["date"] == "2026-06-15"))
        with self.assertRaisesRegex(ValueError, "Reconcile scotland"):
            sources.reconcile(bad)

    def test_wrong_location_even_if_uk_union_unchanged(self):
        bad = deepcopy(self.api)
        ni = bad["northern-ireland"]["events"]
        moved = next(e for e in ni if e["date"] == "2025-03-17")
        ni.remove(moved)
        bad["england-and-wales"]["events"].append(moved)
        with self.assertRaisesRegex(ValueError, "Reconcile england-and-wales"):
            sources.reconcile(bad)

    def test_wrong_proclamation(self):
        bad = dict(self.parts)
        bad["5040417.xhtml"] = bad["4889639.xhtml"]
        with self.assertRaisesRegex(ValueError, "5040417"):
            sources.holiday_record(self.docs, bad)

    def test_wrong_insertion_in_court_publication(self):
        bad = dict(self.parts)
        bad["part6.html"] = bad["part6.html"].replace(
            b"claim form, served within the United Kingdom",
            b"claim form within the United Kingdom, served",
        )
        with self.assertRaisesRegex(ValueError, "Court-rule publication"):
            sources.service_history(self.docs, bad)

    def test_wrong_control_date(self):
        bad = dict(self.docs)
        bad[sources.RULE + "/2011-04-06"] = self.docs[sources.RULE + "/2011-04-05"]
        with self.assertRaisesRegex(ValueError, "2011-04-06"):
            sources.service_history(bad, self.parts)

    def test_swapped_decisions(self):
        bad = dict(self.parts)
        bad["bromley.stream"] = bad["yorkshire.stream"]
        with self.assertRaisesRegex(ValueError, "bromley"):
            sources.cases(bad)

    def test_csv_refuses_non_dates(self):
        with self.assertRaisesRegex(ValueError, "only dates"):
            calendars.csv_bytes([("=1+1", *([FIRST] * 8), 0)])


if __name__ == "__main__":
    unittest.main()
