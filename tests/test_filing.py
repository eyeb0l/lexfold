"""Replay the examples given to the static reader against the calendar study."""
from copy import deepcopy
from dataclasses import replace
from datetime import date, timedelta
from itertools import combinations, product
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "research/annual/company/timing"))

import filing
from calendar_check import Facts, evaluate, worked


class PublishedExamples(unittest.TestCase):
    def test_four_crossings(self):
        rows = filing.expiry()
        self.assertEqual({r["key"] for r in rows}, {"30-19", "30-20", "31-19", "31-20"})
        self.assertEqual(len(rows), 4)
        for row in rows:
            start = date(2024, 10, int(row["start"]))
            claim = date(2025, 3, int(row["filed"]))
            f = Facts(start, date(2024, 12, 31), claim, claim, date(2022, 2, 1),
                      "expiry", date(2025, 2, 1), False, "pre", "interim", True, "open")
            f.check(worked=True)
            answer = evaluate(f)
            self.assertEqual(row["regime"], answer["regime"])
            self.assertEqual(answer["provisional"], row["outcome"] == "Yes, for now")
            self.assertEqual(answer["survives"], row["key"] == "30-20")
            # Completion failure defeats even the favourable result.
            self.assertEqual(evaluate(replace(f, completion="failed"))["result"], "failed")

    def test_each_example_exactly_once(self):
        stored = worked()
        rows = [r for _, group in filing.examples() for r in group]
        self.assertEqual(len(rows), 18)
        self.assertCountEqual([r["id"] for r in rows], list(stored))
        for row in rows:
            outcome = evaluate(stored[row["id"]])
            self.assertEqual(row["verdict"], filing.OUTCOMES[outcome["result"]])
            self.assertEqual(row["rule"], filing.REGIMES[outcome["regime"]])
            self.assertEqual(row["expect"], outcome)

    def test_changing_the_claim_date_requires_a_fresh_reading(self):
        records = filing.read(filing.STUDY / "timing/cases.json")
        records[0]["claim"] = "2025-03-20"
        with patch.object(filing, "read", return_value=records), self.assertRaisesRegex(ValueError, "claim date"):
            filing.examples()

    def test_effective_days_and_first_day_out(self):
        panel = filing.filing_cases()
        self.assertEqual(len(panel["cases"]), 6)
        for row in panel["cases"]:
            start = date.fromisoformat(row["effective"])
            stop = date.fromisoformat(row["next_day"])
            self.assertEqual(stop - timedelta(days=1), date.fromisoformat(row["through"]))
            first, last, sent, submitted = [date.fromisoformat(row[key])
                                             for key in ("start","last","upload","filed")]
            self.assertEqual([start <= d < stop for d in (last, sent, submitted)], row["facts"])
            event = "supersession" if row["scheme"] == "film" else "expiry"
            f = Facts(first, last, submitted, submitted, start, event, stop,
                      False, "pre", "interim", True, "open")
            f.check(worked=True)
            self.assertEqual(evaluate(f)["provisional"], row["passes"][0])

    def test_five_rules_and_an_extra_rival(self):
        panel = filing.filing_cases()
        rows = panel["cases"]
        rules = [r["values"] for r in panel["rules"]]
        self.assertEqual(len(rules), 5)
        for i, bits in enumerate([(1,0,0), (1,1,0), (0,1,0), (1,1,1), (0,0,0), (0,1,1)]):
            self.assertEqual(rows[i]["facts"], list(map(bool, bits)))

        def separates(candidates, chosen):
            return len({tuple(c[i] for i in chosen) for c in candidates}) == len(candidates)

        with_end = rules + [[r["facts"][0] for r in rows]]
        for number in range(7):
            for chosen in combinations(range(6), number):
                self.assertEqual(separates(rules, chosen), {0,1,2}.issubset(chosen))
                self.assertEqual(separates(with_end, chosen), {0,1,2,5}.issubset(chosen))
        for i, j in product(range(6), range(5)):
            self.assertEqual(rules[j][i], rows[i]["passes"][j])

    def test_film_files_identify_the_same_rule_in_both_modes(self):
        panel = filing.conversion()
        rows = panel["files"]
        self.assertEqual([r["letter"] for r in rows], list("ABCDEF"))
        self.assertEqual(len(panel["rules"]), 12)
        self.assertEqual(len(panel["steps"]), 23)
        visited = set()
        for index, rule in enumerate(panel["rules"]):
            expected = []
            for row in rows:
                dates = row["dates"]
                first = "ordinary_" + rule["first"].lower()
                second = rule["later"].lower()
                passes = dates[first] < "2024-10-30" and dates[second] <= f'2025-04-{rule["last"]}'
                self.assertIs(row["values"][index], passes)
                if passes:
                    expected.append(row["letter"])
            self.assertEqual(rule["passes"], ", ".join(expected) or "None")
            path = ""
            while "letter" in (step := panel["steps"][path]):
                visited.add(path)
                path += "Y" if step["letter"] in expected else "N"
                self.assertLessEqual(len(path), 4)
            visited.add(path)
            self.assertEqual((step["rule"], path), (index + 1, rule["path"]))
        self.assertEqual(visited, set(panel["steps"]))
        self.assertEqual(panel["rules"][0]["path"], "YNYY")

    def test_bad_film_exercises_fail_before_publication(self):
        record = filing.read(filing.STUDY / "conversion/cases.json")
        for fault, reason in [("date", "Shared dates"), ("end", "boundaries"),
                              ("count", "rule count"), ("answer", "answers"),
                              ("tree", "endpoint"), ("unreachable", "Unreachable")]:
            data = deepcopy(record)
            file_a = data["experiment"]["cases"]["1000"]
            if fault == "date":
                file_a["events"]["ordinary_application"] = "2024-09-05"
            elif fault == "end":
                data["calendar"]["last"] = "2025-04-30"
            elif fault == "count":
                data["experiment"]["rules"].pop()
            elif fault == "answer":
                file_a["passes"][0] = not file_a["passes"][0]
            elif fault == "tree":
                data["adaptive"]["steps"]["YNYY"]["rule"] = 2
            else:
                data["adaptive"]["steps"]["YYYYN"] = {}
            with self.subTest(fault=fault), patch.object(filing, "read", return_value=data):
                with self.assertRaisesRegex(ValueError, reason):
                    filing.conversion()

    def test_bad_answers_and_missing_observations_stop_the_build(self):
        for edit in ("missing", "answer", "expiry"):
            data = filing.read(filing.STUDY / "procedure/model/cases.json")
            if edit == "missing":
                data.pop()
            elif edit == "answer":
                data[0]["passes"][0] = False
            else:
                data[1]["through"] = "2025-01-14"
            with patch.object(filing, "read", return_value=data), self.assertRaises(ValueError):
                filing.filing_cases()


if __name__ == "__main__":
    unittest.main()
