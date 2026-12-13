"""Checks on source identity, the paired selections and attainable overlap."""
from collections import Counter, defaultdict
from copy import deepcopy
from pathlib import Path
import unittest
from unittest.mock import patch

import verify


POINTS = "agreements/results.json"
REVIEWS = "review/results.json"
PRIMARY = "objections/primary/answers.json"
COMPARISON = "objections/comparison/answers.json"
POTANINA = "[2024] UKSC 3"
GEORGE = "[2024] UKSC 19"
LIPTON = "[2024] UKSC 24"
SECRETARY = "[2025] UKSC 47"
EVANS = "[2025] UKSC 48"
ADOPTION = "[2026] UKSC 13"
GREAT_ASIA = "[2026] UKSC 23"


def find(rows, cite):
    return next(r for r in rows if r["citation"] == cite)


def exchange(files, first, second):
    a, b = (find(files[POINTS], c) for c in (first, second))
    a["authority"], b["authority"] = b["authority"], a["authority"]


class Intersection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = verify.sources()
        cls.report = verify.project(cls.files)
        cls.rows = {r["citation"]: r for r in cls.report["records"]}

    def test_register_and_periods(self):
        verify.check(self.report)
        self.assertEqual(len(self.rows), 57)
        fields = ("both_yes", "same_point", "shared_target", "both_held",
                  "same_shared", "same_held", "shared_held", "all_three", "bounds")
        for period, expected in (
            ("2024", (24, 22, 22, 23, 21, 21, 21, 20, [20, 21])),
            ("2025", (18, 15, 15, 16, 15, 14, 14, 14, [14, 14])),
            ("2026", (15, 14, 13, 15, 13, 14, 13, 13, [13, 13])),
            ("all", (57, 51, 50, 54, 49, 49, 48, 47, [47, 49])),
        ):
            with self.subTest(period=period):
                counts = self.report["summary"][period]
                self.assertEqual(tuple(counts[k] for k in fields), expected)
        self.assertEqual(self.report["stratified_bounds"], [47, 48])

    def test_four_different_exceptions_among_the_same_points(self):
        same = {c for c, r in self.rows.items() if r["overlap"] == "same"}
        lines = {c for c in same if self.rows[c]["authority"] != "shared"}
        opens = {c for c in same if any(self.rows[c][a] == "open" for a in verify.ARMS)}
        self.assertEqual(lines, {POTANINA, ADOPTION})
        self.assertEqual(opens, {GEORGE, SECRETARY})
        for cite in lines:
            row = self.rows[cite]
            self.assertEqual((row["authority"], row["web"], row["paper"]), ("line", "holds", "holds"))
        for cite in opens:
            row = self.rows[cite]
            self.assertEqual((row["authority"], row["web"], row["paper"]), ("shared", "open", "open"))
        self.assertEqual(len(same - lines - opens), 47)

    def test_other_six_pairs_and_the_two_referee_records(self):
        others = {c: (r["overlap"], r["authority"], r["web"], r["paper"])
                  for c, r in self.rows.items() if r["overlap"] != "same"}
        self.assertEqual(others, {
            "[2024] UKSC 1": ("distinct", "line", "holds", "holds"),
            LIPTON: ("distinct", "shared", "holds", "holds"),
            "[2025] UKSC 33": ("distinct", "line", "holds", "holds"),
            "[2025] UKSC 42": ("distinct", "line", "holds", "holds"),
            EVANS: ("distinct", "different", "open", "holds"),
            GREAT_ASIA: ("part", "line", "holds", "holds"),
        })
        overlap = {r["citation"] for r in self.files[REVIEWS] if r["group"] == "referee"} & self.rows.keys()
        self.assertEqual(overlap, {"[2025] UKSC 33", EVANS})
        self.assertEqual(self.rows[EVANS]["review_id"], "objections-2025-48")
        self.assertEqual(Counter(r[a] for r in self.rows.values() for a in verify.ARMS),
                         {"holds": 109, "open": 5})

    def test_join_uses_citations_even_if_every_register_reverses(self):
        files = {k: v[::-1] if isinstance(v, list) else v for k, v in self.files.items()}
        self.assertEqual(verify.project(files), self.report)

    def test_exchanging_the_line_preserves_both_margins_but_changes_the_intersection(self):
        files = deepcopy(self.files)
        exchange(files, POTANINA, GEORGE)
        changed = verify.project(files)
        for period in ("2024", "all"):
            before, after = (p["summary"][period] for p in (self.report, changed))
            for key in ("same_point", "same_shared", "same_held", "bounds"):
                self.assertEqual(before[key], after[key])
            self.assertEqual(after["all_three"], before["all_three"] + 1)
        self.assertEqual(changed["summary"]["all"]["all_three"], 48)
        with self.assertRaisesRegex(ValueError, "Changed intersection register"):
            verify.check(changed)

    def test_exchanging_sources_can_even_preserve_every_count(self):
        files = deepcopy(self.files)
        exchange(files, POTANINA, "[2024] UKSC 2")
        changed = verify.project(files)
        self.assertEqual(changed["summary"], self.report["summary"])
        with self.assertRaisesRegex(ValueError, "Changed intersection register"):
            verify.check(changed)

    def test_coverage_and_uniqueness_in_every_join(self):
        for name in ("paper2024/answers.json", "web2025/manifest.json", POINTS, PRIMARY, COMPARISON, REVIEWS):
            for change, error in (("drop", "Wrong membership"), ("duplicate", "Repeated citation")):
                with self.subTest(name=name, change=change):
                    files = deepcopy(self.files)
                    rows = files[name]
                    row = next(r for r in rows if name != REVIEWS or r["group"] == "objections")
                    if change == "drop":
                        rows.remove(row)
                    else:
                        rows.append(row)
                    with self.assertRaisesRegex(ValueError, error):
                        verify.join(files)

    def test_reject_displaced_groups_and_changed_denominator(self):
        files = deepcopy(self.files)
        files[PRIMARY][0], files[COMPARISON][0] = files[COMPARISON][0], files[PRIMARY][0]
        with self.assertRaisesRegex(ValueError, "Wrong membership in objections/primary"):
            verify.join(files)
        for label in ("open", "none"):
            files = deepcopy(self.files)
            find(files["web2024/answers.json"], GEORGE)["answer"] = label
            with self.subTest(label=label), self.assertRaisesRegex(ValueError, "Wrong membership in agreements"):
                verify.join(files)

    def test_open_is_a_distinct_outcome_for_each_example(self):
        for label in ("yes", "none", "fails", False):
            files = deepcopy(self.files)
            find(files[COMPARISON], GEORGE)["web"] = label
            with self.subTest(label=label), self.assertRaisesRegex(ValueError, "Unknown objection answer"):
                verify.join(files)
        files = deepcopy(self.files)
        find(files[PRIMARY], EVANS).update(web="holds", paper="open")
        with self.assertRaisesRegex(ValueError, "Review does not match source records"):
            verify.join(files)

    def test_correspondence_between_the_three_registers(self):
        for name, field, value, error in (
            (POINTS, "overlap", "part", "Review does not match"),
            (POINTS, "authority", "related", "Unknown comparison"),
            (POINTS, "pin", [39, 57], "Missing web focus"),
            (COMPARISON, "pin", [39, 57], "Missing web focus"),
            ("web2024/answers.json", "focus", True, "Missing web focus"),
            ("paper2024/manifest.json", "file", "different.pdf", "Mismatched editions"),
            (REVIEWS, "id", "referee-2024-3", "Review does not match"),
            (REVIEWS, "initial", {"web": "open", "paper": "yes"}, "Review does not match"),
        ):
            with self.subTest(name=name, field=field):
                files = deepcopy(self.files)
                find(files[name], POTANINA)[field] = value
                with self.assertRaisesRegex(ValueError, error):
                    verify.join(files)

    def test_digests_cover_inputs_even_when_only_whitespace_changes(self):
        original = Path.read_bytes
        for name in ("seals.json", "protocol.md", "paper2024/answers.json", "web2025/manifest.json",
                     "web2026/method.md", "agreements/criteria.md", POINTS, PRIMARY, COMPARISON,
                     "objections/primary/method.md", "review/inputs.json", REVIEWS):
            def changed(path):
                return original(path) + (b" " if path == verify.WHOLE / name else b"")
            with self.subTest(name=name), patch.object(Path, "read_bytes", changed):
                with self.assertRaisesRegex(ValueError, "Changed input " + name):
                    verify.sources()

    def test_bounds_are_sharp_by_exhaustive_enumeration(self):
        for size in range(7):
            possible = defaultdict(set)
            for a in range(1 << size):
                for b in range(1 << size):
                    possible[a.bit_count(), b.bit_count()].add((a & b).bit_count())
            for (a, b), observed in possible.items():
                low, high = verify.bounds(size, a, b)
                self.assertEqual(observed, set(range(low, high + 1)))
        for margins in ((5, 6, 0), (3, 0, -1)):
            with self.assertRaisesRegex(ValueError, "Impossible margins"):
                verify.bounds(*margins)


if __name__ == "__main__":
    unittest.main()
