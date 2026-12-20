"""No live draw, reader record, return or network. All sessions below are artificial."""
from collections import Counter
import copy
from fractions import Fraction
from io import StringIO
from itertools import product
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import check
import design
from materials import HERE, ORDERS, REVIEW, cases, review
import score as s


class Revision(unittest.TestCase):
    def test_frozen(self):
        check.verify()

    def test_cells_with_and_without_reductions(self):
        result = design.comparison()
        first = result["previous"]["all"]
        self.assertEqual(first["represented"], 6)
        self.assertEqual(first["with_branches"]["tables"], 8)
        for packet in result["by_form"].values():
            for counts in packet.values():
                self.assertTrue(all(counts["cells"].values()))
                self.assertEqual(counts["final_only"]["tables"], 1)
                self.assertEqual(counts["final_only"]["distinct_patterns"], 128)
                self.assertEqual(counts["with_branches"]["distinct_patterns"], 512)
                self.assertEqual(counts["with_branches"]["positive_cells"], [["==", "=>", ">=", ">>"]])

    def test_positive_difference_and_reduction(self):
        rows = {r["id"]: r for r in cases()}
        for left, right, amount in (("A7", "B4", 400), ("B7", "A4", 450)):
            old, changed = [design.solve(rows[k]) for k in (left, right)]
            self.assertEqual(old["excess"], changed["excess"])
            self.assertTrue(all(old["each"]))
            self.assertEqual(design.action(old["each"]), "hold")
            self.assertEqual(design.action(changed["each"]), amount)

    def test_changed_key(self):
        for field in ("each_1", "each_2", "fifth", "sources", "instruction", "excess_2"):
            rows = design.read_key()
            rows[6][field] = "850"
            with self.subTest(field=field), self.assertRaises(ValueError):
                design.check_key(cases(), rows)

    def test_changed_prompt(self):
        rows = cases()
        rows[6]["deductions"].reverse()
        with self.assertRaises(ValueError):
            design.check_key(rows, design.read_key())

    def test_printed_and_machine_keys_agree(self):
        text = (HERE/"assessor.md").read_text()
        with self.assertRaisesRegex(ValueError, "A7"):
            check.check_printed(text.replace("800 / 750", "800 / 700"), design.read_key())

    def test_outside_stipulations(self):
        for change in ({"assessed": True}, {"assessed": 5001}, {"claim": 0}, {"claim": 1000},
                       {"deductions": [3000, 3000]}, {"deductions": [3001]}, {"deductions": [4000]}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                design.solve(dict(cases()[0], **change))
        with self.assertRaisesRegex(ValueError, "outside"):
            design.solve(dict(cases()[5], claim=500))

    def test_review_is_blank(self):
        pack = review()
        self.assertEqual(set(pack), {"brief.md", "return.csv"})
        self.assertEqual(pack["return.csv"].strip().splitlines()[1:],
                         [r["id"]+",,,,,,,," for r in cases()])
        with self.assertRaises(ValueError):
            check.comparison_return(StringIO(pack["return.csv"]))

    def test_dry_comparison_excludes_notes(self):
        rows = [[row[k] for k in REVIEW[:-2]]+["section", "note"] for row in design.read_key()]
        def match():
            return check.comparison_return(StringIO(s.encode(REVIEW, rows).decode()))
        self.assertEqual(match(), [])
        rows[14][5] = "749"
        rows[7][-1] = "A, B"
        self.assertEqual(match(), [["B7", "each_2"]])
        rows[1][0] = "A1"
        with self.assertRaises(ValueError):
            match()

    def test_abstract_mark_words(self):
        observed = Counter()
        for labels in product("MUOC", repeat=8):
            primary, possible = s.classify(labels)
            self.assertEqual(primary, any(k == "M" for k in labels))
            self.assertEqual(possible, not primary and "O" in labels)
            observed[primary, possible] += 1
        self.assertEqual(observed, {(True, False): 4**8-3**8, (False, True): 3**8-2**8, (False, False): 2**8})

    def test_all_group_endpoints(self):
        intervals = []
        for n in range(1, 17):
            for m in range(n+1):
                for o in range(n-m+1):
                    interval = s.bounds(n, m, o)
                    self.assertEqual(interval, (Fraction(m, n), Fraction(m+o, n)))
                    intervals.append(interval)
        self.assertEqual(len(intervals), 968)
        self.assertIsNone(s.bounds(0, 0, 0))
        self.assertIsNone(s.difference(None, intervals[0]))
        self.assertEqual(s.difference(s.bounds(4, 0, 2), s.bounds(4, 1, 0)), {"low": -25.0, "high": 25.0})

    def test_mark_invariants(self):
        for file, bad in (("A7", "U000OO"), ("B2", "C110YO"), ("A2", "C110YN"), ("B7", "M100OY"),
                          ("B7", "O000NO"), ("A8", "M001YY"), ("A1", "C110YY"), ("B3", "O000--")):
            with self.subTest(file=file, bad=bad), self.assertRaises(ValueError):
                s.validate_mark(file, tuple(bad), False)
        for file, good in (("B7", "M001YY"), ("A4", "U110YY"), ("A7", "M000YN"), ("A8", "C000OO")):
            s.validate_mark(file, tuple(good), False)


class SyntheticSeries(unittest.TestCase):
    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.folder = Path(scratch.name)/"dummy"
        self.seed = bytes(32)
        self.schedule = s.plan(self.seed)
        self.receipt = s.create(self.folder, self.seed)
        self.rows = {key: [] for key in s.TEMPLATE}
        self.rows["flow"] = [[slot, "unused", ""] for slot in range(1, 33)]

    def add(self, index, *, closure="complete", order=None, stop_after=8, clock=True):
        slot, code, _, _, form, _, assigned = self.schedule[index]
        self.rows["flow"][index] = [slot, closure, "" if closure == "no_data" else 1200]
        if closure == "no_data":
            return
        for pos, num in enumerate(order or assigned, 1):
            name = form+num
            shown = pos <= stop_after
            event = "submit" if shown else "unseen"
            seconds = pos*75
            if pos == stop_after and closure == "limit":
                event, seconds = "limit", 1200
            self.rows["session"].append([code, name, event, seconds if shown and clock else "", "", int(shown)])
            flags = "C110" if shown else "O000"
            branch = ("YY" if shown else "OO") if num in s.CONFLICT else "--"
            for who in ("first", "second"):
                self.rows[who].append([code, name, *flags, *branch])

    def load(self):
        for key, header in s.TEMPLATE.items():
            (self.folder/(key+".csv")).write_bytes(s.encode(header, self.rows[key]))
        return s.load(self.folder, self.receipt)

    def test_no_draw_replacement_or_data_in_project(self):
        with self.assertRaises(FileExistsError):
            s.create(self.folder, self.seed)
        with self.assertRaisesRegex(ValueError, "outside"):
            s.create(HERE, self.seed)
        with self.assertRaisesRegex(ValueError, "receipt"):
            s.load(self.folder, "0"*64)
        (self.folder/"draw.bin").write_bytes(bytes(range(32)))
        with self.assertRaisesRegex(ValueError, "receipt"):
            self.load()

    def test_new_known_draw_and_balance(self):
        self.assertEqual(self.receipt, "a0fd9a7d5f58d7787ee0a9c1b533d809bc9a34deb006ba6e12d0d985e60f4cf3")
        self.assertFalse({row[1] for row in self.schedule} & {row[1] for row in s.v2.plan(self.seed)})
        for seed in range(24):
            rows = s.plan(bytes([seed])*32)
            for block in range(1, 9):
                group = [r for r in rows if r[2] == block]
                self.assertEqual(sorted(r[4:6] for r in group), sorted(s.ASSIGNMENTS))
                self.assertEqual(len({r[6] for r in group}), 1)
            for pairing in s.ASSIGNMENTS:
                self.assertCountEqual([r[6] for r in rows if r[4:6] == pairing], ORDERS)

    def test_empty(self):
        data = self.load()
        self.assertEqual(s.monitor(data), [])
        self.assertEqual(s.report(data)["card_minus_sheet_percentage_points"],
                         {"observed": None, "retained": None, "allocated": None})

    def test_all_complete(self):
        for i in range(32):
            self.add(i)
        report = s.report(self.load())
        self.assertEqual(len(report["blocks"]), 8)
        self.assertEqual(report["agreement_all"]["branches"]["counts"]["branch_1"], 160)
        for arm in s.ARMS:
            group = report["by_presentation"][arm]
            self.assertEqual(group["readers"]["counts"]["all_eight_supported"], 16)
            self.assertEqual(group["readers"]["counts"]["both_essential_holds"], 16)
            self.assertEqual(group["readers"]["counts"]["all_conflicts"], 16)
            self.assertEqual(group["files"]["conditional_outcomes"]["counts"]["Y"], 160)
            self.assertEqual(group["by_allowance_seconds"]["1200"]["comparable"]["median"], 600)
            self.assertEqual(group["first_position"]["scheduled"]["denominator"], 16)
            for form, subsection in group["forms"].items():
                self.assertEqual(len(subsection["by_file"]), 8)
                for item in subsection["by_file"].values():
                    self.assertEqual(item["first"]["scheduled"]["denominator"], 1)
        self.assertTrue(all(row[1] not in json.dumps(report) for row in self.schedule))

    def test_no_data_counts_as_uncertain(self):
        for i, row in enumerate(self.schedule[:4]):
            self.add(i, closure="no_data" if row[4:6] == ("A", "card") else "complete")
        gap = s.report(self.load())["card_minus_sheet_percentage_points"]
        self.assertEqual(gap, dict(observed=0.0, retained=dict(low=0, high=0), allocated=dict(low=0, high=50)))

    def test_partial_and_unreached(self):
        self.add(0, closure="limit", stop_after=3)
        self.add(1, closure="stopped", stop_after=0)
        self.add(2, clock=False)
        data = self.load()
        report = s.report(data)
        self.assertEqual(report["agreement_reached"]["agreement"]["denominator"], 11)
        self.assertEqual(report["agreement_all"]["agreement"]["denominator"], 24)
        self.assertEqual(report["agreement_all"]["branches"]["denominator"], 15)
        self.assertEqual(report["agreement_reached"]["branches"]["denominator"], 6)
        self.assertEqual(data[0].final_time, 1200)
        self.assertTrue(data[2].complete)
        counts = s.group(data)[0]
        self.assertEqual(counts["readers"]["counts"]["O_without_M"], 2)
        self.assertEqual(counts["by_allowance_seconds"]["1200"]["qualifying_without_time"], 1)

    def test_safety_both_hold_files(self):
        self.add(0)
        for row in self.rows["session"]:
            if row[1][1] == "7":
                row[4] = "high"
        for who in ("first", "second"):
            for row in self.rows[who]:
                if row[1][1] in "27":
                    row[2:] = list("M001YY")
        data = self.load()
        monitor, = s.monitor(data)
        self.assertEqual(monitor, dict(block=1, allocated=1, unretained=0, order_deviations=0,
                                       high_confidence_errors=1, premature_instructions=2, pause_for_review=True))
        self.assertEqual(s.group(data)[0]["readers"]["counts"]["any_M"], 1)

    def test_dispute_requires_two_originals_and_a_ruling(self):
        self.add(0)
        first = self.rows["first"][0]
        first[3] = "0"
        with self.assertRaisesRegex(ValueError, "ruling"):
            self.load()
        ruling = first.copy()
        self.rows["ruling"] = [ruling]
        report = s.report(self.load())
        self.assertEqual(report["agreement_all"]["agreement"]["counts"]["reason"], 7)
        ruling[4] = "0"
        with self.assertRaisesRegex(ValueError, "agreed"):
            self.load()

    def test_inconsistent_clock(self):
        self.add(0)
        for t in ("", 0, 1800):
            self.rows["session"][2][3] = t
            with self.assertRaises(ValueError):
                self.load()

    def test_different_order_is_preserved(self):
        self.add(0, order=self.schedule[0][6][::-1])
        data = self.load()
        self.assertTrue(s.monitor(data)[0]["pause_for_review"])
        self.assertEqual(data[0].files[0].name[1], self.schedule[0][6][-1])

    def test_skip_duplicate_wrong_form_and_withdrawal(self):
        self.add(1)
        with self.assertRaisesRegex(ValueError, "Skipped"):
            self.load()
        self.add(0)
        original = copy.deepcopy(self.rows)
        self.rows["first"].append(self.rows["first"][0])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.load()
        self.rows = copy.deepcopy(original)
        self.rows["session"][0][1] = "C1"
        with self.assertRaisesRegex(ValueError, "wrong form"):
            self.load()
        self.rows = original
        self.rows["flow"][1] = [2, "no_data", ""]
        with self.assertRaisesRegex(ValueError, "unretained"):
            self.load()
