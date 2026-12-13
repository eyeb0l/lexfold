"""Synthetic fixtures only. All files are created in disposable directories outside the project."""
from fractions import Fraction
from itertools import pairwise, permutations, product
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from unittest.mock import patch
import json
import subprocess
import sys

import study

DEMO = bytes(range(32))
RECEIPT = "2cc2bf775d383feec82e048eb97098fb9459d583bce3559a3d359d435430adc1"


class Design(TestCase):
    def test_balanced_draws_and_neighbours(self):
        for i in range(64):
            plan = study.plan(bytes([i]) * 32)
            self.assertEqual([r[0] for r in plan], list(range(1, 25)))
            self.assertEqual(len(set(r[1] for r in plan)), 24)
            for block in range(1, 7):
                slots = [r for r in plan if r[2] == block]
                self.assertEqual(len({r[3] for r in slots}), 1)
                self.assertCountEqual((r[4:6] for r in slots), study.ASSIGNMENTS)
            for assignment in study.ASSIGNMENTS:
                orders = [r[-1] for r in plan if r[4:6] == assignment]
                for position in zip(*orders, strict=True):
                    self.assertCountEqual(position, "123456")
                self.assertCountEqual((pair for row in orders for pair in pairwise(row)), permutations("123456", 2))

    def test_shuffle_rejects_incomplete_last_interval(self):
        # 2^256 is not divisible by three. The first word must be discarded.
        with patch.object(study, "digest", side_effect=[b"\xff" * 32, bytes(32), bytes(32)]) as words:
            self.assertEqual(study.shuffle(DEMO, "probe", "abc"), ["b", "c", "a"])
            self.assertEqual(words.call_count, 3)

    def test_all_six_mark_words(self):
        for marks in product("MUOC", repeat=6):
            possible = {int(any(x == "M" for x in marks))}
            if "O" in marks:
                possible.add(1)
            m, o = study.classify(marks)
            self.assertEqual((int(m), int(m + o)), (min(possible), max(possible)))

    def test_sharp_for_all_group_counts(self):
        # Independently enumerate all possible numbers of extra readers with an error.
        counts = [(n, m, o) for n in range(1, 13) for m in range(n + 1) for o in range(n - m + 1)]
        self.assertEqual(len(counts), 454)
        for n, m, o in counts:
            attainable = {Fraction(m + i, n) for i in range(o + 1)}
            self.assertEqual(study.bounds(n, m, o), (min(attainable), max(attainable)))
        # Every possible group pair, including unequal sizes. Round the exact difference once.
        for (n, m, o), (s, t, u) in product(counts, repeat=2):
            denomin = n * s
            actual = study.difference(study.bounds(n, m, o), study.bounds(s, t, u))
            expected = dict(low=float(round(Fraction(100 * (m * s - (t + u) * n), denomin), 2)),
                            high=float(round(Fraction(100 * ((m + o) * s - t * n), denomin), 2)))
            if actual != expected:
                self.fail(f"Incorrect result for {(n, m, o)} and {(s, t, u)}")

    def test_impossible_totals(self):
        for args in ((4, 2, 3), (4, -1, 0), (-1, 0, 0), (4, 1, -1)):
            with self.assertRaises(ValueError):
                study.bounds(*args)


class Synthetic(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory(prefix="tx01-synthetic-")
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name) / "demo"
        self.assertEqual(study.create(self.directory, DEMO), RECEIPT)
        self.plan = study.plan(DEMO)
        self.tables = {name: [] for name in study.TEMPLATE}
        self.tables["flow"] = [[n, "unused", ""] for n in range(1, 25)]

    def packet(self, slot, codes="CCCCCC", events=None, closure="complete", allowance=900, clock=True):
        # File marks are indexed by the printed number. Events follow the actual order.
        _, code, _, _, form, _, order = self.plan[slot - 1]
        self.tables["flow"][slot - 1] = [slot, closure, "" if closure == "no_data" else allowance]
        if closure == "no_data":
            return
        for i, (event, number) in enumerate(zip(events or ["submit"] * 6, order, strict=True), 1):
            decision = codes[int(number) - 1] if event != "unseen" else "O"
            entered = int(event != "unseen" and decision != "O")
            time = allowance if event == "limit" else 60 * i
            seconds = time if clock and event != "unseen" else ""
            rating = "" if event == "unseen" else "medium"
            self.tables["session"].append([code, form + number, event, seconds, rating, entered])
            for name in ("first", "second"):
                self.tables[name].append([code, form + number, decision, entered, entered, 0])

    def load(self):
        for stem, header in study.TEMPLATE.items():
            (self.directory / (stem + ".csv")).write_bytes(study.encode(header, self.tables[stem]))
        return study.load(self.directory)

    def test_no_replacement_draw(self):
        with self.assertRaises(FileExistsError):
            study.create(self.directory, DEMO)
        with self.assertRaisesRegex(ValueError, "outside the project"):
            study.create(study.ROOT, DEMO)

    def test_tampered_plan(self):
        for file in ("draw.bin", "draw.sha256", "allocation.csv"):
            path = self.directory / file
            old = path.read_bytes()
            path.write_bytes(bytes([old[0] ^ 1]) + old[1:])
            with self.assertRaisesRegex(ValueError, "Allocation changed"):
                self.load()
            path.write_bytes(old)

    def test_no_readers_means_no_estimate(self):
        report = study.report(self.load())
        self.assertEqual(report["card_minus_sheet_percentage_points"], dict(observed=None, retained=None, allocated=None))
        self.assertIsNone(report["by_presentation"]["sheet"]["readers"]["percentages"]["any_M"])
        self.assertEqual(report["blocks"], [])

    def test_no_retained_card_readers(self):
        self.packet(1)
        self.packet(2, closure="no_data")
        gap = study.report(self.load())["card_minus_sheet_percentage_points"]
        self.assertEqual(gap, dict(observed=None, retained=None, allocated=dict(low=0, high=100)))

    def test_withdrawals_and_unequal_denominators(self):
        self.packet(1, codes="MCCCCC")
        self.packet(2)
        self.packet(3, closure="no_data")
        self.packet(4, codes="COCCCC")
        report = study.report(self.load())
        self.assertEqual(report["card_minus_sheet_percentage_points"],
                         dict(observed=-100, retained=dict(low=-100, high=-50), allocated=dict(low=-100, high=0)))
        self.assertEqual(report["by_presentation"]["sheet"]["unretained"], 1)
        self.assertEqual(report["blocks"][0]["unretained"], 1)

    def test_example_and_missing_outcome(self):
        for i, (_, _, _, _, _, arm, _) in enumerate(self.plan[:8], 1):
            codes = "OCCCCC" if arm == "card" and i <= 4 else "MCCCCC" if i == 1 else "CCCCCC"
            self.packet(i, codes=codes)
        report = study.report(self.load())
        self.assertEqual(report["card_minus_sheet_percentage_points"],
                         dict(observed=-25, retained=dict(low=-25, high=25), allocated=dict(low=-25, high=25)))
        self.assertEqual(report["by_presentation"]["card"]["readers"]["counts"]["O_without_M"], 2)

    def test_first_position_and_file_pairs(self):
        self.packet(1, codes="CCMUCM")
        sheet = study.report(self.load())["by_presentation"]["sheet"]
        self.assertEqual(sheet["first_position"]["scheduled"]["counts"]["M"], 1)
        self.assertEqual(sheet["forms"]["A"]["by_file"]["A6"]["first"]["scheduled"]["denominator"], 1)
        self.assertEqual(sheet["forms"]["A"]["by_file"]["A1"]["first"]["scheduled"]["denominator"], 0)
        self.assertEqual(sheet["readers"]["counts"]["any_M"], 1)
        self.assertEqual(sheet["readers"]["counts"]["any_U"], 1)
        self.assertEqual(sheet["readers"]["counts"]["both_2_3"], 0)
        self.assertEqual(sheet["readers"]["counts"]["both_4_5"], 0)
        self.assertEqual(sheet["readers"]["counts"]["upper_M"], 1)

    def test_partial_timeout_preserves_wrong_instruction(self):
        self.packet(1, codes="MCCCCC", events=["pass", "limit"] + ["unseen"] * 4, closure="limit")
        sheet = study.report(self.load())["by_presentation"]["sheet"]
        self.assertEqual(sheet["readers"]["counts"]["O_without_M"], 0)
        self.assertEqual(sheet["files"]["scheduled"]["counts"]["M"], 1)
        self.assertEqual(sheet["files"]["scheduled"]["counts"]["unseen"], 4)
        self.assertEqual(sheet["files"]["scheduled"]["counts"]["pass"], 1)
        self.assertEqual(sheet["files"]["reached"]["denominator"], 2)
        self.assertIsNone(sheet["by_allowance_seconds"]["900"]["comparable"])
        self.assertEqual(sheet["by_allowance_seconds"]["900"]["others"]["median"], 900)

    def test_stops_and_clock_failure(self):
        for i, events in enumerate((["stop"] + ["unseen"] * 5, ["submit"] + ["unseen"] * 5,
                                    ["unseen"] * 6), 1):
            self.packet(i, events=events, closure="stopped")
        self.packet(4, clock=False)
        report = study.report(self.load())["by_presentation"]
        self.assertEqual(report["sheet"]["files"]["scheduled"]["counts"]["stop"], 1)
        self.assertEqual(report["sheet"]["by_allowance_seconds"]["900"]["unavailable"], 1)
        self.assertEqual(report["card"]["by_allowance_seconds"]["900"]["qualifying_without_time"], 1)
        self.assertIsNone(report["card"]["by_allowance_seconds"]["900"]["comparable"])

    def test_timing_strata_and_supported_submissions(self):
        self.packet(1)
        self.packet(2)
        self.packet(3, allowance=1200)
        self.packet(4, events=["submit"] * 5 + ["limit"], closure="limit")
        self.tables["session"][5][3] = 900   # submission just at the boundary
        self.tables["session"][17][3] = 1040
        report = study.report(self.load())["by_presentation"]
        self.assertEqual(report["sheet"]["by_allowance_seconds"]["1200"]["comparable"]["median"], 1040)
        self.assertEqual(report["sheet"]["by_allowance_seconds"]["900"]["comparable"]["median"], 900)
        self.assertEqual(report["card"]["readers"]["counts"]["all_six_supported"], 2)
        self.assertEqual(report["card"]["readers"]["counts"]["fully_supported_submissions"], 1)
        self.assertEqual(report["card"]["by_allowance_seconds"]["900"]["comparable"]["n"], 1)

    def test_independent_marks_and_masked_safety_review(self):
        self.packet(1, codes="CMCCCM")
        self.tables["session"][0][4] = "high"
        self.tables["first"][0][2] = "C"
        self.tables["second"][3][-1] = 1  # A2 in fourth position
        with self.assertRaisesRegex(ValueError, "ruling"):
            self.load()
        self.tables["ruling"] = [self.tables["second"][0], self.tables["second"][3]]
        records = self.load()
        self.assertEqual(study.monitor(records), [dict(block=1, allocated=1, unretained=0,
                         order_deviations=0, high_confidence_errors=1, premature_instructions=1, pause_for_review=True)])
        internal = study.report(records)
        self.assertEqual(internal["agreement_all"]["agreement"]["counts"]["decision"], 5)
        self.assertEqual(internal["agreement_all"]["decision_disagreements"], {"C/M": 1})
        self.assertNotIn(self.plan[0][1], json.dumps(internal))

    def test_confidence_on_another_file_and_referral_only(self):
        self.packet(1, codes="MCCCCC")
        self.packet(2, codes="UCCCCC")
        self.tables["session"][0][4] = "high"
        self.assertFalse(study.monitor(self.load())[0]["pause_for_review"])
        card = study.report(self.load())["by_presentation"]["card"]
        self.assertEqual(card["readers"]["counts"]["any_U"], 1)
        self.assertEqual(card["readers"]["counts"]["upper_M"], 0)

    def test_adjudication_cannot_overwrite_agreed_decision(self):
        self.packet(1)
        self.tables["second"][0][3] = 0
        ruling = self.tables["second"][0].copy()
        ruling[2] = "M"
        self.tables["ruling"] = [ruling]
        with self.assertRaisesRegex(ValueError, "agreed field"):
            self.load()

    def test_no_response_reassignment_or_silent_loss(self):
        self.packet(1)
        for name in ("session", "first", "second"):
            row = self.tables[name].pop()
            with self.assertRaisesRegex(ValueError, "Missing case"):
                self.load()
            self.tables[name].extend([row, row])
            with self.assertRaisesRegex(ValueError, "duplicate"):
                self.load()
            self.tables[name].pop()
        self.tables["flow"][0] = [1, "no_data", ""]
        with self.assertRaisesRegex(ValueError, "Unexpected rows"):
            self.load()

    def test_order_deviation_is_visible_and_uses_actual_first_position(self):
        self.packet(1, codes="MCCCCC")
        rows = self.tables["session"]
        rows[0][1], rows[1][1] = rows[1][1], rows[0][1]
        sessions = self.load()
        self.assertTrue(study.monitor(sessions)[0]["pause_for_review"])
        sheet = study.report(sessions)["by_presentation"]["sheet"]
        self.assertEqual(sheet["order_deviations"], 1)
        self.assertEqual(sheet["first_position"]["scheduled"]["counts"]["M"], 1)

    def test_no_skipped_slots(self):
        self.packet(2)
        with self.assertRaisesRegex(ValueError, "Skipped allocation"):
            self.load()

    def test_invalid_marks_and_premature_flags(self):
        for attempt in (("A2", ("U", "0", "0", "0")), ("A2", ("C", "0", "0", "1")),
                        ("B1", ("M", "0", "0", "1")), ("A1", ("C", "2", "0", "0"))):
            with self.assertRaises(ValueError):
                study.validate_mark(*attempt, blank=False)
        with self.assertRaisesRegex(ValueError, "blank"):
            study.validate_mark("B2", ("M", "0", "0", "1"), blank=True)

    def test_invalid_events_clocks_and_ratings(self):
        self.packet(1)
        for index, field, value in ((2, 3, "35"), (2, 3, "-2"), (2, 3, "2.5"), (2, 3, ""),
                                    (5, 3, "901"), (0, 2, "unseen"), (0, 2, "stop"),
                                    (0, 4, "certain"), (0, 5, "0")):
            row = self.tables["session"][index]
            original = row[field]
            row[field] = value
            with self.assertRaises(ValueError):
                self.load()
            row[field] = original

    def test_full_series_and_cli_closure(self):
        for slot in range(1, 25):
            self.packet(slot)
        self.load()
        args = [sys.executable, "-B", "-S", study.__file__]
        refused = subprocess.run([*args, "report", self.directory], capture_output=True, text=True)
        self.assertEqual(refused.returncode, 2)
        self.assertIn("--closed", refused.stderr)
        check = subprocess.check_output([*args, "monitor", self.directory], text=True)
        self.assertEqual(len(json.loads(check)), 6)
        self.assertNotIn("card", check)
        self.assertNotIn("sheet", check)
        result = json.loads(subprocess.check_output([*args, "report", self.directory, "--closed"], text=True))
        for arm in result["by_presentation"].values():
            self.assertEqual(arm["readers"]["denominator"], 12)
            self.assertEqual(arm["files"]["scheduled"]["denominator"], 72)
            self.assertEqual(arm["first_position"]["scheduled"]["denominator"], 12)
            self.assertEqual(arm["by_allowance_seconds"]["900"]["comparable"]["n"], 12)


if __name__ == "__main__":
    main()
