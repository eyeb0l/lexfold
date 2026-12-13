"""Check the saved examples and optimise again without ranking losses."""

import csv
from fractions import Fraction
import gzip
from io import StringIO
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import verify

HERE = Path(__file__).resolve().parent
TARGET = ("Q3 2024", "Q3 2025")
ARCHIVE = "National Archives"


def independent_maxima(rows):
    """Try every count pair locally, then combine exact fall counts by addition."""
    early = sum(a[0] for a, b in rows.values())
    late = sum(b[0] for a, b in rows.values())
    best = {0: 0}
    costs = {}
    for name, ((n, lo, hi), (m, low, high)) in rows.items():
        scores = {}
        for x in range(lo, hi + 1):
            for y in range(low, high + 1):
                fell = y * n < x * m
                score = y * early - x * late
                if fell not in scores or score > scores[fell]:
                    scores[fell] = score
        if True in scores:
            costs[name] = max(scores.values()) - scores[True]
        combined = {}
        for count, total in best.items():
            for change, score in scores.items():
                k = count + change
                combined[k] = max(total + score, combined.get(k, total + score))
        best = combined
    return {k: Fraction(s, early * late) for k, s in best.items()}, costs


def weighted_rate(rows, side, endpoint, weight):
    numerator, denominator = Fraction(), 0
    for pair in rows.values():
        share = 1 if weight is None else pair[weight][0]
        numerator += Fraction(pair[side][endpoint] * share, pair[side][0])
        denominator += share
    return numerator / denominator


class Distribution(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.results = json.loads((HERE / "results.json").read_text())
        cls.raw = {}
        path = HERE.parent / "evidence/2026-q2.csv.gz"
        with gzip.open(path, "rt", encoding="utf-8-sig", newline="") as data:
            source = csv.reader(data)
            cls.header = next(source)
            for row in source:
                q, name = row[:2]
                if q not in verify.QUARTERS:
                    continue
                if name == "Department for Levelling Up, Housing and Communities":
                    name = "Ministry of Housing, Communities and Local Government"
                cls.raw[q, name] = row
        cls.names = {name for q, name in cls.raw}
        with (HERE / "witness.csv").open(newline="") as stream:
            reader = csv.reader(stream)
            next(reader)
            cls.tables = {(q, k, end): tuple(map(int, cells)) for q, k, end, *cells in reader}
            cls.table_rows = reader.line_num - 1
        with (HERE / "choices.csv").open(newline="") as stream:
            cls.choices = list(csv.DictReader(stream))

    def bounds(self, q, k, mode):
        r = self.raw[q, k]
        n = int(r[2]) - int(r[4])
        s = int(r[17]) + (int(r[18]) if mode == "broad" else 0)
        in_time = int(r[8]) + int(r[9])
        return n, max(0, in_time - (n - s)), min(s, in_time)

    def test_witness_against_source_fields(self):
        self.assertEqual(len(self.raw), 468)
        self.assertEqual(self.table_rows, 1014)
        self.assertEqual(
            set(self.tables),
            {
                (q, k, end) for q, k in self.raw
                for end in (("lo", "hi", "closed_lo") if q in TARGET else ("lo", "hi"))
            },
        )
        for (q, k, end), counts in self.tables.items():
            r = self.raw[q, k]
            self.assertEqual(len(counts), 18)
            self.assertGreaterEqual(min(counts), 0)
            self.assertEqual([sum(counts[i:i + 6]) for i in (0, 6, 12)], list(map(int, r[8:11])))
            self.assertEqual(
                [sum(counts[i::6]) for i in range(6)],
                [int(r[i]) for i in (17, 18, 19, 14, 15, 20)],
            )
            self.assertEqual(sum(counts), int(r[7]))
            if end != "lo":
                self.assertEqual(counts[5], 0)
            for mode, indices in (("full", (0, 6)), ("broad", (0, 1, 6, 7))):
                _, lo, hi = self.bounds(q, k, mode)
                if end == "closed_lo":
                    self.assertIn(q, TARGET)
                    # Put excess pending cases in the late row before selected cases.
                    s = int(r[17]) + (int(r[18]) if mode == "broad" else 0)
                    lo = max(0, s - int(r[10]) + max(0, int(r[5]) - int(r[9])))
                self.assertEqual(sum(counts[i] for i in indices), hi if end == "hi" else lo)

    def test_all_weights_and_integer_frontiers(self):
        pairs = [(r["start"], r["end"]) for r in self.results]
        self.assertEqual(pairs, list(zip(verify.QUARTERS, verify.QUARTERS[4:])))
        self.assertEqual(len(self.choices), 114)
        for row in self.results:
            u, v = row["start"], row["end"]
            for mode in ("broad", "full"):
                for group, omitted in (("all", set()), ("others", {ARCHIVE})):
                    saved = row[mode][group]
                    rows = {
                        k: (self.bounds(u, k, mode), self.bounds(v, k, mode))
                        for k in self.names - omitted
                    }
                    best, costs = independent_maxima(rows)
                    cap = max(k for k, change in best.items() if change > 0)
                    self.assertEqual(saved["falls"], [min(best), max(best)])
                    self.assertEqual(saved["max_falls_if_rise"], cap)
                    self.assertEqual(saved["best_change_at_cap"], str(best[cap]))
                    next_best = str(best[cap + 1]) if cap + 1 in best else None
                    self.assertEqual(saved["best_change_one_more"], next_best)
                    for idx in (0, 1):
                        for key, a, b in (
                            ("actual", 0, 1),
                            ("fixed_early", 0, 0),
                            ("fixed_late", 1, 1),
                            ("equal", None, None),
                        ):
                            first = weighted_rate(rows, 0, 2 - idx, a)
                            last = weighted_rate(rows, 1, 1 + idx, b)
                            self.assertEqual(str(last - first), saved[key][idx])
                        large = sum(
                            20 * (a[2 - idx] * b[0] - b[1 + idx] * a[0]) >= a[0] * b[0]
                            for a, b in rows.values()
                        )
                        self.assertEqual(large, saved["falls_ge_5pp"][1 - idx])
                    if (u, v) == TARGET:
                        self.check_choices(rows, costs, mode, group)

    def check_choices(self, rows, costs, mode, group):
        earlier = sum(a[0] for a, b in rows.values())
        later = sum(b[0] for a, b in rows.values())
        chosen = [r for r in self.choices if (r["outcome"], r["group"]) == (mode, group)]
        self.assertEqual([r["body"] for r in chosen], sorted(costs, key=lambda k: (costs[k], k)))
        for i, r in enumerate(chosen, 1):
            k = r["body"]
            a, b = rows[k]
            x, y = int(r["early"]), int(r["late"])
            self.assertEqual(i, int(r["rank"]))
            self.assertTrue(a[1] <= x <= a[2] and b[1] <= y <= b[2])
            self.assertLess(y * a[0], x * b[0])
            self.assertEqual(int(r["loss_numerator"]), costs[k])
            self.assertEqual((b[2] - y) * earlier + (x - a[1]) * later, costs[k])

    def test_omissions_by_subtraction(self):
        for r in self.results:
            for mode in ("broad", "full"):
                start, end = r["start"], r["end"]
                a = [self.bounds(start, k, mode) for k in sorted(self.names)]
                b = [self.bounds(end, k, mode) for k in sorted(self.names)]
                n, m = sum(x[0] for x in a), sum(y[0] for y in b)
                x, y = sum(t[2] for t in a), sum(t[1] for t in b)
                switches = []
                for k, p, q in zip(sorted(self.names), a, b, strict=True):
                    positive = (y - q[1]) * (n - p[0]) > (x - p[2]) * (m - q[0])
                    if positive != (y * n > x * m):
                        switches.append(k)
                self.assertEqual(switches, r[mode]["all"]["omissions_changing_guaranteed_rise"])

    def test_common_examples(self):
        self.assertEqual(sum(self.tables[TARGET[1], k, "lo"][5] for k in self.names), 201)
        for start, end, expected_rises in ((*TARGET, 10), ("Q1 2025", "Q1 2026", 2)):
            rises, both_fell = set(), set()
            for k in self.names:
                a, x, high = self.bounds(start, k, "broad")
                b, low, y = self.bounds(end, k, "broad")
                if low * a > high * b:
                    rises.add(k)
                if low * a < high * b:
                    if self.bounds(end, k, "full")[1] * a < self.bounds(start, k, "full")[2] * b:
                        both_fell.add(k)
                self.assertNotEqual(low * a, high * b)
                self.assertNotEqual(y * a, x * b)
            self.assertEqual(len(rises), expected_rises)
            if start == "Q1 2025":
                self.assertEqual(rises, {ARCHIVE, "Scotland Office"})
            else:
                self.assertEqual(len(both_fell), 27)
        examples = self.results[4]["examples"]
        for end, minima, swaps in (
            ("lo", ([5282, 6955], [3509, 4013]), ([4766, 7195], [3128, 4253])),
            ("closed_lo", ([5282, 7156], [3509, 4201]), ([5147, 7370], [3374, 4415])),
        ):
            for name, counts in (("minimum", minima), ("swap_archive", swaps)):
                item = examples[end][name]
                self.assertEqual(item["broad"], dict(counts=counts[0], falls=29, falls_ge_5pp=25))
                self.assertEqual(item["full"], dict(counts=counts[1], falls=28, falls_ge_5pp=19))
                self.assertEqual(item["both_fell"], 27)
                full_gain = counts[1][1] * 19786 > counts[1][0] * 24027
                self.assertEqual(full_gain, name == "swap_archive")

    def test_strict_fall_and_strict_gain(self):
        band = verify.Band(1, 0, 1)
        result, _ = verify.compare({"a": (band, band), "b": (band, band)})
        self.assertEqual(result["max_falls_if_rise"], 0)
        self.assertEqual(result["best_change_one_more"], 0)
        tie = (verify.Band(2, 1, 1), verify.Band(4, 2, 2))
        result, _ = verify.compare({"tie": tie})
        self.assertEqual(result["falls"], [0, 0])
        self.assertIsNone(result["max_falls_if_rise"])
        five = (verify.Band(20, 3, 3), verify.Band(10, 1, 1))
        self.assertEqual(verify.changes({"five": five}, True)["falls_ge_5pp"], 1)

    def test_reject_changed_table(self):
        z = verify.load()[TARGET[1]][ARCHIVE]
        cells = list(self.tables[TARGET[1], ARCHIVE, "hi"])
        cells[0] += 1
        with self.assertRaisesRegex(ValueError, "margin"):
            verify.check_table(z, "hi", cells)
        cells = self.tables[TARGET[1], ARCHIVE, "lo"]
        with self.assertRaisesRegex(ValueError, "pending"):
            verify.check_table(z, "closed_lo", cells)
        cells = self.tables[TARGET[1], ARCHIVE, "closed_lo"]
        with self.assertRaisesRegex(ValueError, "endpoint"):
            verify.check_table(z, "hi", cells)

    def test_reject_duplicate_changed_label_and_zero_denominator(self):
        for error in ("Duplicate", "Unmatched", "Zero"):
            rows = [r.copy() for r in self.raw.values()]
            if error == "Duplicate":
                rows.append(rows[0])
            elif error == "Unmatched":
                rows[0][1] = "Replacement reporting body"
            else:
                rows[0][2:21] = ["0"] * 19
            stream = StringIO(newline="")
            csv.writer(stream).writerows([self.header, *rows])
            with patch.object(verify, "read_file", return_value=stream.getvalue().encode()):
                with self.assertRaisesRegex(ValueError, error):
                    verify.load()


if __name__ == "__main__":
    unittest.main()
