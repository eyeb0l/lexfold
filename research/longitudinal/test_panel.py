"""Independent arithmetic, audit checks, and deliberate failures for the FOI panel."""

from dataclasses import replace
import csv
from fractions import Fraction
from io import StringIO
import json
from math import comb
import unittest

from analyse import bounds, calculate, panel_csv
from capture import DATA, FIELDS, QUARTERS, read_csv
from observations import (
    ARCHIVE,
    NEW,
    OLD,
    Counts,
    extract,
    integer,
    read_file,
    reconstruct,
)
from verify import enumerate_small, verify_table


def fixture(rows):
    buffer = StringIO(newline="")
    writer = csv.writer(buffer)
    writer.writerow(FIELDS)
    writer.writerows(rows)
    return buffer.getvalue().encode()


class Panel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.panel, cls.annual, cls.audit = reconstruct()
        cls.analysis = calculate(cls.panel, cls.annual, cls.audit)
        cls.returns = cls.analysis["quarters"]
        cls.comparisons = cls.analysis["comparisons"]
        cls.receipts = json.loads((DATA / "manifest.json").read_text())["quarterly"]

    def test_fixed_panel_and_vintages(self):
        self.assertEqual(
            (len(self.panel), sum(map(len, self.panel.values()))), (12, 468)
        )
        self.assertEqual(self.audit["raw_labels"], 40)
        self.assertEqual(self.audit["release_rows"], 39 * sum(range(1, 13)))
        self.assertEqual(self.audit["original_rows"], 78)
        self.assertEqual(len(self.audit["reused_labels"]), 4)
        self.assertEqual(len(self.audit["count_differences"]), 1)
        self.assertEqual(self.audit["dates"]["Q2 2026"]["returns"], "August 2026")
        self.assertEqual(self.audit["dates"]["Q2 2026"]["publication"], "2026-09-16")

    def test_original_and_new_counts(self):
        # Rebuild over all bodies without using the dataclass arithmetic helpers.
        for q, expected in {
            "Q3 2023": (14763, 18499),
            "Q3 2024": (14873, 19786),
            "Q3 2025": (21647, 24027),
            "Q2 2026": (17099, 19615),
        }.items():
            rows = list(self.panel[q].values())
            n = sum(r.received - r.held for r in rows)
            self.assertEqual((n - sum(r.late for r in rows), n), expected)
            self.assertTrue(
                all(not x.held for k, x in self.panel[q].items() if k != ARCHIVE)
            )

    def test_single_removals_by_cross_products(self):
        # Independent recount from the retained rows for every deletion,
        # avoiding subtraction of a body from the published aggregate.
        observed = []
        for row in self.comparisons:

            def compare_only(removed):
                def fraction(q):
                    rows = [z for k, z in self.panel[q].items() if k != removed]
                    return sum(z.met + z.extended for z in rows), sum(
                        z.processed + z.pending for z in rows
                    )

                a, b = fraction(row["start"])
                c, d = fraction(row["end"])
                return c * b - a * d

            direction = compare_only(None)
            self.assertNotEqual(direction, 0)
            opposite = []
            for key in self.panel[row["start"]]:
                change = compare_only(key)
                self.assertNotEqual(change, 0)
                if change * direction < 0:
                    opposite.append(key)
            self.assertEqual(opposite, [z["body"] for z in row["all"]["reversed_by"]])
            observed.extend(opposite)
        self.assertEqual(observed, [ARCHIVE] * 6)

    def test_omission_does_not_measure_each_body(self):
        row = self.comparisons[4]["all"]
        self.assertEqual((row["rose"], row["fell"], row["level"]), (13, 23, 3))
        self.assertAlmostEqual(row["change_pp"], 14.925165, places=6)
        self.assertAlmostEqual(row["equal_weights_pp"], 0.117745, places=6)
        only = self.comparisons[0]["others"]["reversed_by"]
        self.assertEqual(len(only), 1)
        self.assertEqual(only[0]["body"], "Department for Education")
        self.assertAlmostEqual(only[0]["change_pp"], -0.104664, places=6)

    def test_weight_and_denominator_sensitivities(self):
        def opposed(key):
            return sum(
                row["all"][key] * row["others"][key] < 0 for row in self.comparisons
            )

        self.assertEqual(opposed("change_pp"), 6)
        self.assertEqual(opposed("pooled_weights_pp"), 6)
        self.assertEqual(opposed("deadline_only_pp"), 6)
        self.assertEqual(opposed("all_received_pp"), 5)
        self.assertEqual(self.comparisons[4]["stable_others"]["n"], 32)
        self.assertAlmostEqual(
            self.comparisons[4]["stable_others"]["change_pp"], -4.348581
        )

    def test_parent_lists(self):
        changes = self.audit["scope_changes"]
        switches = [
            (r["parent"], r["listed"])
            for r in changes
            if r["quarter"] == "Q2 2026" and r["body"] == "Skills England"
        ]
        self.assertCountEqual(
            switches,
            [
                ("Department for Education", False),
                ("Department for Work and Pensions", True),
            ],
        )
        self.assertEqual(len(self.analysis["sensitivity_exclusions"]), 6)

    def test_archives_independent_series(self):
        source = self.audit["archive_types"]
        self.assertEqual(
            [s["difference_from_cabinet_office"] for s in source], [1, 0, 2, 1]
        )
        self.assertEqual(
            [s["types"]["MOD service records"]["percent"] for s in source],
            [42, 99, 97, 92],
        )
        self.assertEqual(
            [s["types"]["Other archival records"]["percent"] for s in source],
            [94, 93, 93, 93],
        )

    def test_pending_floor(self):
        for i, expected in [(4, 180), (11, 200)]:
            observations = self.panel[self.returns[i]["quarter"]].values()
            self.assertEqual(
                sum(max(0, z.timely - z.processed) for z in observations), expected
            )
            self.assertEqual(self.returns[i]["all"]["pending_timely_min"], expected)
        self.assertEqual(self.returns[4]["archive"]["pending_timely_min"], 106)

    def test_broad_result_and_full_counterexample(self):
        a, b = self.returns[4]["all"], self.returns[8]["all"]
        self.assertEqual((a["broad"]["hi"], b["broad"]["lo"]), (5282, 6955))
        self.assertGreater(
            Fraction(6955, 24027) - Fraction(5282, 19786), Fraction(225, 10000)
        )
        self.assertLess(Fraction(4201, 24027), Fraction(3509, 19786))
        self.assertEqual(
            [
                k["end"]
                for k in self.comparisons
                if k["all"]["broad"]["direction"] == "up"
            ],
            ["Q2 2025", "Q3 2025", "Q4 2025", "Q1 2026"],
        )
        report = self.comparisons[4]["all"]["full"]
        self.assertLess(report["closed_lo_pp"], 0)
        self.assertGreater(report["closed_hi_pp"], 0)

    def test_annual_detail_and_revisions_are_different_experiments(self):
        annual = self.analysis["calendar_years"]
        self.assertEqual(
            annual["2025"]["broad_lower_loss_by_body"],
            {ARCHIVE: 3133, "Health and Safety Executive": 92},
        )
        for d in annual.values():
            for k in ("eligible", "received", "timely", "full_count", "partial_count"):
                self.assertEqual(d["quarterly_sum"][k], d["quarterly_by_body"][k])
        self.assertGreater(
            annual["2025"]["quarterly_sum"]["broad"]["lo_pct"],
            annual["2024"]["quarterly_sum"]["broad"]["hi_pct"],
        )
        self.assertLess(
            annual["2025"]["quarterly_by_body"]["broad"]["lo_pct"],
            annual["2024"]["quarterly_by_body"]["broad"]["hi_pct"],
        )
        self.assertLess(
            annual["2025"]["annual"]["broad"]["closed_lo_pct"],
            annual["2024"]["annual"]["broad"]["hi_pct"],
        )
        self.assertEqual(annual["2025"]["annual"]["eligible"], 93736)
        self.assertEqual(annual["2025"]["quarterly_sum"]["eligible"], 94250)
        self.assertEqual(self.audit["annual_correction"]["met"], [223, 239])

    def test_conflicting_snapshot(self):
        alt = self.analysis["alternate_snapshot"]
        self.assertEqual(alt["quarter"], "Q4 2024")
        self.assertEqual(alt["changed_by"], 35)
        self.assertEqual(alt["reversals"], self.analysis["reversals"])

    def test_spreadsheet_export(self):
        reader = csv.DictReader(StringIO(panel_csv(self.panel)))
        exported = list(reader)
        self.assertEqual(len(exported), 468)
        self.assertEqual(len({(r["quarter"], r["body"]) for r in exported}), 468)
        for r in exported:
            self.assertEqual(
                integer(r["broad_hi"]),
                min(integer(r["timely"]), integer(r["partial"]) + integer(r["full"])),
            )
            self.assertEqual(
                integer(r["full_lo"]), max(0, integer(r["full"]) - integer(r["late"]))
            )

    def test_canonical_whole_export_and_no_formula_cells(self):
        rows = list(csv.reader(StringIO(panel_csv(self.panel))))
        self.assertEqual(len(rows), 469)
        self.assertEqual(set(map(len, rows)), {25})
        for row in rows:
            for cell in row:
                self.assertTrue(cell[0].isascii() and cell[0].isalnum())
                self.assertFalse(any(ord(c) < 32 for c in cell))
        for row in rows[1:]:
            self.assertTrue(all(v.isdecimal() for v in row[2:]))
        for unsafe in ("=1+1", "+0", "@test", "-1234", "\t1"):
            changed = dict(self.panel)
            q = QUARTERS[0]
            changed[q] = {unsafe: self.panel[q][ARCHIVE]}
            with self.assertRaisesRegex(ValueError, "spreadsheet"):
                panel_csv(changed)

    def test_projection_from_final_csv_and_timing_equations(self):
        # Compare every integer field with a fresh read of the complete final
        # file using column positions rather than the analysis dataclass.
        source = read_file(self.receipts["Q2 2026"]["data"]).decode("utf-8-sig")
        direct = {}
        for r in list(csv.reader(StringIO(source)))[1:]:
            if r[0] in QUARTERS:
                direct[r[0], NEW if r[1] == OLD else r[1]] = r
        extracted = csv.DictReader(StringIO(panel_csv(self.panel)))
        names = (
            "received",
            "processed",
            "held",
            "pending",
            "eir",
            "eligible",
            "met",
            "extended",
            "late",
            "eligible",
            "advice",
            "absent",
            "resolvable",
            "full",
            "partial",
            "withheld",
            "pending",
        )
        for item in extracted:
            raw = direct.pop((item["quarter"], item["body"]))
            self.assertEqual(
                [int(item[n]) for n in names], list(map(int, raw[2:11] + raw[13:21]))
            )
            self.assertEqual(
                int(item["met"]) + int(item["extended"]), int(item["timely"])
            )
        self.assertFalse(direct)

    def test_manifest_digest_rejects_tamper(self):
        meta = self.receipts["Q2 2026"]["data"]
        with self.assertRaisesRegex(ValueError, "Changed archive"):
            read_file({**meta, "sha256": "0" * 64})

    def test_duplicate_alias_is_rejected(self):
        data = read_file(self.receipts["Q3 2023"]["data"])
        row = next(r for r in read_csv(data) if r[1] == OLD)
        second = row.copy()
        second[1] = NEW
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            extract(fixture([row, second]), ["Q3 2023"])

    def test_misaligned_outcome_breaks_correspondence(self):
        z = self.panel["Q3 2025"][ARCHIVE]
        broken = replace(z, unanswered=z.unanswered + 1, full=z.full - 1)
        with self.assertRaisesRegex(ValueError, "Counts disagree"):
            broken.check("misaligned")

    def test_fractional_missing_and_invalid_counts(self):
        for value in ("-1", "+1", "4.1", "2e3", "nan", "4,000", "", "-", " 0"):
            with self.assertRaises(ValueError):
                integer(value)
        self.assertEqual(integer("45.0"), 45)
        with self.assertRaisesRegex(ValueError, "Truncated"):
            list(read_csv(fixture([["Q3 2024", "Truncated"]])))

    def test_all_small_tables(self):
        # Stars and bars with an extra slack cell counts tables of size <= 7.
        result = enumerate_small(7)
        self.assertEqual(result["tables"], comb(16, 9))
        self.assertEqual(result["sets_of_margins"], 5322)

    def test_constraints_can_tighten(self):
        row = Counts(4, 2, 0, 2, 0, 4, 2, 1, 1, 4, 0, 0, 4, 2, 0, 0, 2)
        row.check("small")
        self.assertEqual(bounds(row, False), (1, 2, 2))
        loose = (1, 1, 0, 0, 1, 0, 1, 0, 0)
        verify_table((2, 1, 1, 2, 2), 1, loose, False)
        with self.assertRaisesRegex(ValueError, "Outstanding"):
            verify_table((2, 1, 1, 2, 2), 1, loose, True)
        with self.assertRaisesRegex(ValueError, "joint"):
            verify_table((2, 1, 1, 2, 2), 2, loose, False)


if __name__ == "__main__":
    unittest.main()
