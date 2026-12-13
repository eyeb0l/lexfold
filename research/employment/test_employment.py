"""Offline adverse and regression checks for the published comparison."""

from copy import deepcopy
from dataclasses import replace
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from compare_tables import (CONTEXTS, FACTS, WITNESSES, analyse, contexts, corrected,
                            equivalence, involvement_table, separates)
from evidence import RECEIPT, check, ranges
from workbook import (BOOK, HERE, MATRIX, SUMMARY, contract_sheet, decisions, exact_route,
                      matching_tables, read_sheets, selection_sheet)


class WorkbookTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = read_sheets()

    def setUp(self):
        self.sheets = deepcopy(self.original)

    def test_foreign_bytes(self):
        with TemporaryDirectory() as folder:
            other = Path(folder) / "other.ods"
            other.write_bytes(BOOK.read_bytes() + b"x")
            with self.assertRaisesRegex(ValueError, "Different ODS"):
                read_sheets(other)

    def test_two_selected_bands(self):
        self.sheets[MATRIX][1][3] = "Selected"
        with self.assertRaisesRegex(ValueError, "multiple answers"):
            matching_tables(self.sheets)

    def test_missing_band(self):
        self.sheets[MATRIX][2][3] = "Not Selected"
        with self.assertRaisesRegex(ValueError, "invalid matrix band"):
            matching_tables(self.sheets)

    def test_missing_marker(self):
        self.sheets["Personal_Service"][2][3] = ""
        with self.assertRaisesRegex(ValueError, "unexplained marker"):
            decisions(self.sheets)

    def test_duplicate_route_name(self):
        self.sheets[SUMMARY][0][2] = "Route 1"
        with self.assertRaisesRegex(ValueError, "duplicated route"):
            matching_tables(self.sheets)

    def test_duplicate_rating_tuple(self):
        for row in self.sheets[MATRIX][1:-1]:
            row[4] = row[3]
        with self.assertRaisesRegex(ValueError, "duplicate input"):
            matching_tables(self.sheets)

    def test_same_outcome_different_rating(self):
        self.sheets[SUMMARY][2][1] = "High"
        with self.assertRaisesRegex(ValueError, "Ratings disagree"):
            matching_tables(self.sheets)

    def test_different_outcome_same_rating(self):
        self.sheets[SUMMARY][-1][41] = "IR35/employed"
        with self.assertRaisesRegex(ValueError, "Results disagree at route 41"):
            matching_tables(self.sheets)

    def test_same_wrong_answer_on_both_sheets(self):
        # Sheet reconciliation alone would pass. Removing the distinctive
        # middle response must instead break the pair used in the proof.
        self.sheets[SUMMARY][-1][41] = "IR35/employed"
        self.sheets[MATRIX][-1][43] = "IR35/employed"
        self.assertEqual(matching_tables(self.sheets)["HHMMM"], (41, "E"))
        with self.assertRaisesRegex(ValueError, "no longer separate"):
            analyse(self.sheets)

    def test_no_selected_answer_is_not_no(self):
        name = "Personal_Service"
        table = selection_sheet(name, self.sheets[name])
        fixture = json.loads((HERE / "example.json").read_text(encoding="utf-8"))[name]
        self.assertEqual(exact_route(table, fixture).number, 8)
        fixture["paid_substitute"] = "No"
        with self.assertRaisesRegex(ValueError, "No unique printed route"):
            exact_route(table, fixture)

    def test_duplicate_business_key(self):
        summary = self.sheets["WC_Summary"]
        for row in summary[1:-1]:
            row[2] = row[1]
        with self.assertRaisesRegex(ValueError, "duplicate contract"):
            contract_sheet(summary)

    def test_involvement_overlap(self):
        name = "Worker_Involvement"
        fields, routes = selection_sheet(name, self.sheets[name])
        routes[0] = replace(routes[0], selected=(None, None, None))
        with self.assertRaisesRegex(ValueError, "ambiguous involvement"):
            involvement_table((fields, routes))


class ComparisonTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.analysis, cls.transcript = analyse()
        sheets = read_sheets()
        tables, _, matrix = decisions(sheets)
        cls.rows = contexts(matrix)
        cls.profiles = involvement_table(tables["Worker_Involvement"])

    def test_manual_trace(self):
        pair = self.analysis["worked_pair"]
        for trace, personal, final, outcome in zip(pair, (8, 7), (41, 56), ("U", "E"), strict=True):
            self.assertEqual(list(trace["question_routes"].values()), [personal, 98, 75, 3, 3, 4, 6, 1, 1])
            self.assertEqual((trace["contract_output"], trace["final_route"], trace["outcome"]),
                             (137, final, outcome))
        self.assertEqual(self.rows["HHMM"], {"H": (71, "E"), "M": (41, "U"), "L": (38, "U")})
        self.assertEqual(self.rows["MHMM"], {"H": (59, "E"), "M": (56, "E"), "L": (53, "U")})

    def test_all_adjacent_pairs(self):
        edges = self.analysis["ratings"]
        self.assertEqual(edges["adjacent_pairs"], 204)
        self.assertEqual(len(edges["changes"]), 65)
        self.assertEqual([(e["from"], e["to"]) for e in edges["changes"] if e["results"] == "EU"],
                         [(56, 41)])
        self.assertEqual(self.analysis["outcome_counts"], {"E": 33, "S": 5, "U": 34})

    def test_unchanged_contexts_and_alternatives(self):
        patterns = self.analysis["involvement"]["pattern_counts_HML"]
        self.assertEqual(patterns, {"EEE": 8, "UUU": 8, "SSS": 1, "EEU": 3, "EUU": 3, "USS": 1})
        audit = self.analysis["involvement"]
        self.assertEqual((audit["tested_pairs"], len(audit["separating"]),
                          len(audit["without_example_rows"])), (276, 12, 6))
        self.assertFalse(any(separates(self.rows, [k]) for k in CONTEXTS))

    def test_presentation_and_two_corrections(self):
        # The same High can mean Yes on either question. A single withdrawal
        # leaves two Yes answers indistinguishable until both are withdrawn.
        self.assertEqual(corrected(self.profiles, (1, 0, 0), (1, 0)), "M")
        self.assertEqual(corrected(self.profiles, (0, 1, 0), (1, 0)), "H")
        self.assertEqual(corrected(self.profiles, (1, 1, 0), (1, 0)), "H")
        self.assertEqual(corrected(self.profiles, (1, 1, 0), (1, 1)), "M")
        self.assertEqual(corrected(self.profiles, (1, 1, 1), (1, 1)), "L")

    def test_replies_with_and_without_example(self):
        remaining = [k for k in CONTEXTS if k not in WITNESSES]
        for limit, expected in enumerate((3, 7, 8)):
            groups = equivalence(self.profiles, self.rows, CONTEXTS, limit)
            self.assertEqual(len(groups), expected)
            self.assertEqual(sorted(f for group in groups for f in group), list(FACTS))
            self.assertEqual(groups, equivalence(self.profiles, self.rows, remaining, limit))
        self.assertEqual(len(self.transcript.splitlines()), 32)

    def test_wrong_edition(self):
        evidence = json.loads(RECEIPT.read_text(encoding="utf-8"))
        records = evidence["sources"]
        records["corrected"]["sections"] = records["reasons"]["sections"]
        with self.assertRaisesRegex(ValueError, "Different edition"):
            check(evidence)

    def test_corrupted_unamended_text(self):
        evidence = json.loads(RECEIPT.read_text(encoding="utf-8"))
        evidence["sources"]["corrected"]["sections"]["111–120"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "Different edition"):
            check(evidence)

    def test_missing_or_duplicate_pdf_anchor(self):
        with self.assertRaisesRegex(ValueError, "Ambiguous range"):
            ranges(["1\n1. This case was listed. 110. I explain. 110. I explain. "
                    "111. I have. Qualifying Disclosure 121."])
        with self.assertRaisesRegex(ValueError, "leading page"):
            ranges(["2\n1. This case was listed."])


if __name__ == "__main__":
    unittest.main()
