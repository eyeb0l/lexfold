"""Regression tests and exhaustive checks of small labelled partitions."""

from collections import defaultdict
from copy import deepcopy
from itertools import product
import json
import re
import unittest

from comparison import HERE, Judgment, VIEWS, calculate, inputs, observe, projection, tally, withheld
from verify import compare_lines, controls, declarations, same


SOURCE = (HERE / "Language.lean").read_text()
STUDY = json.loads((HERE.parent / "results.json").read_text())
ROWS = inputs(STUDY)
RESULT, TRANSCRIPT = calculate(ROWS, projection(ROWS, SOURCE))


class IntegrityTests(unittest.TestCase):
    def test_missing_last_judgment_or_repeated_citation(self):
        for records in (STUDY["records"][:-1], STUDY["records"][:1] + STUDY["records"][:-1]):
            with self.assertRaisesRegex(ValueError, "frame"):
                inputs(dict(STUDY, records=records))

    def test_wrong_vote_type_and_wide_narrow_confusion(self):
        changed = deepcopy(STUDY)
        record = changed["records"][0]
        self.assertTrue(record["second"]["wide"])
        self.assertFalse(record["direct"])
        for wrong in (1, "yes", record["direct"]):
            record["second"]["wide"] = wrong
            with self.assertRaisesRegex(ValueError, "wide vote"):
                inputs(changed)
        with self.assertRaisesRegex(ValueError, "type"):
            same({"vote": 1}, {"vote": True}, "type")

    def test_same_totals_cannot_hide_exchanged_votes(self):
        changed = deepcopy(STUDY)
        a, b = changed["records"][:2]
        a["group"], b["group"] = b["group"], a["group"]
        a["second"]["wide"], b["second"]["wide"] = False, True
        with self.assertRaisesRegex(ValueError, "projection"):
            projection(inputs(changed), SOURCE)

    def test_wrong_expression_or_order_with_identical_family_counts(self):
        for change in ("[11, 10]", "[12, 11]"):
            wrong = SOURCE.replace("2024, 23, .both, [11, 12]", "2024, 23, .both, " + change)
            with self.assertRaisesRegex(ValueError, "projection"):
                projection(ROWS, wrong)

    def test_lost_record_in_proof_or_repeated_word_code(self):
        for wrong in (SOURCE.replace("  ⟨2024, 23, .both, [11, 12]⟩,\n", ""),
                      SOURCE.replace('(12, "overruling")', '(11, "overruling")')):
            with self.assertRaises(ValueError):
                projection(ROWS, wrong)

    def test_missing_or_changed_theorem_and_control(self):
        with self.assertRaisesRegex(ValueError, "inventory"):
            declarations(SOURCE.replace("theorem lower_bound", "theorem weakened"))
        with self.assertRaisesRegex(ValueError, "mutation site"):
            controls(SOURCE.replace("x.year != r.year", "x.year == r.year"))

    def test_bad_rows_and_totals_cannot_pass(self):
        lines = TRANSCRIPT.splitlines(keepends=True)
        self.assertEqual(len(lines), 1876 + 28)
        for changed in (lines[:-1], lines[1:], lines + lines[:1],
                        [lines[1], lines[0]] + lines[2:], [lines[0].replace("11,56", "10,57")] + lines[1:]):
            with self.assertRaisesRegex(ValueError, "Lean row"):
                compare_lines("".join(changed), TRANSCRIPT)


class CalculationTests(unittest.TestCase):
    def test_exhaustive_rules_on_all_partitions_through_five_rows(self):
        # Restricted growth strings name each set partition once.
        checked = 0
        for n in range(1, 6):
            rows = [Judgment(str(i), 2025, "", (), ()) for i in range(n)]
            for keys in product(range(n), repeat=n):
                if any(k > 1 + max(keys[:i], default=-1) for i, k in enumerate(keys)):
                    continue
                groups = defaultdict(list)
                for k, r in zip(keys, rows, strict=True):
                    groups[k].append(r.key)
                selections = [{r.key for r, k in zip(rows, keys, strict=True) if include[k]}
                              for include in product((False, True), repeat=len(groups))]
                for truth in product((False, True), repeat=n):
                    positive = {r.key for r, yes in zip(rows, truth, strict=True) if yes}
                    _, got = tally(rows, groups, positive)
                    self.assertEqual(got["minimum_errors"], min(len(s ^ positive) for s in selections))
                    self.assertEqual(got["minimum_opened"], min(len(s) for s in selections if positive <= s))
                    checked += 1
        self.assertEqual(checked, 2 + 8 + 40 + 240 + 1664)

    def test_mixed_groups_are_exactly_the_two_examples(self):
        positive = set(RESULT["resolutions"][0]["positives"])
        pair = ["2024-33", "2024-43"]
        triple = ["2024-23", "2026-19", "2026-38"]
        for view, expected in (("five", [triple, pair]), ("order", [triple]), ("wording", [])):
            groups = RESULT["features"][view]["partition"]
            mixed = [g["judgments"] for g in groups if positive.intersection(g["judgments"])
                     and set(g["judgments"]) - positive]
            self.assertEqual(mixed, expected)

    def test_context_is_separate_from_direct_vote(self):
        stenner = next(r for r in STUDY["records"] if r["key"] == "2026-38")
        self.assertEqual(stenner["second"]["context"], "yes")
        self.assertNotIn("2026-38", RESULT["resolutions"][0]["positives"])

    def test_only_repeated_expression_lists_are_negative_departures(self):
        repeated = [g for g in RESULT["features"]["wording"]["partition"] if len(g["judgments"]) > 1]
        self.assertEqual(len(repeated), 4)
        positive = set(RESULT["resolutions"][-1]["positives"])
        for group in repeated:
            self.assertFalse(positive.intersection(group["judgments"]))
            self.assertTrue(all(w.startswith("depart") for w in group["value"]))

    def test_exactly_which_judgments_survive_hiding_a_year(self):
        values = {r.key: observe(r)["five"] for r in ROWS}
        positives = set(RESULT["resolutions"][0]["positives"])
        reused, wider, _ = withheld(ROWS, values, positives)
        self.assertEqual(reused, {"2026-19", "2026-38"})
        self.assertEqual(len(wider), 29)
        self.assertEqual(positives - wider, {"2024-23"})

    def test_unseen_means_absent_from_the_reference_periods(self):
        positive = set(RESULT["resolutions"][0]["positives"])
        expected = {"total": (32, 0, 39, 1), "wording": (0, 0, 49, 11)}
        for view, counts in expected.items():
            values = {r.key: observe(r)[view] for r in ROWS}
            repeat, wider, _ = withheld(ROWS, values, positive)
            self.assertEqual((len(repeat), len(repeat & positive), len(wider), len(wider & positive)), counts)
            if view == "wording":
                # These repeat within 2024 but have no reference instance in the other periods.
                self.assertEqual(values["2024-20"], values["2024-37"])
                self.assertTrue({"2024-20", "2024-37"} <= wider)

    def test_all_resolutions_and_periods(self):
        expected = ((11, 2, 14), (12, 3, 18), (12, 2, 15), (13, 3, 19))
        for case, counts in zip(RESULT["resolutions"], expected, strict=True):
            five = case["views"]["five"]
            self.assertEqual((len(case["positives"]), five["minimum_errors"], five["minimum_opened"]), counts)
            self.assertEqual(case["positive_totals"], {"2024": [2, 4, 16], "2025": [1], "2026": [5, 7, 19]})
            for view in list(VIEWS)[2:]:
                self.assertEqual(case["views"][view]["withheld"]["all"]["found"], 0)

    def test_article_table_and_examples(self):
        article = (HERE / "essay.md").read_text()
        lines = article.split("| Information available |", 1)[1].split("\n\n", 1)[0].splitlines()[2:]
        for view, line in zip(VIEWS, lines, strict=True):
            stats = RESULT["resolutions"][0]["views"][view]
            cells = line.strip("|").split("|")[1:]
            self.assertEqual(list(map(int, cells)), [RESULT["features"][view]["groups"],
                             stats["minimum_errors"], stats["minimum_opened"]])
        links = re.findall(r"decisions\.html#uksc-([0-9-]+)", article)
        self.assertEqual(set(links), {"2024-23", "2024-33", "2024-43", "2026-19", "2026-38",
                                      "2025-3", "2025-12", "2024-40", "2026-37"})
        for link in ("judgments.html", "downloads/Language.lean", "downloads/limits.json"):
            self.assertIn(f"]({link})", article)


if __name__ == "__main__":
    unittest.main()
