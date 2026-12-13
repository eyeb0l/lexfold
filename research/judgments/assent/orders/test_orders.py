"""Closed-cohort checks, including mistakes that keep the earlier result code intact."""

from copy import deepcopy
from hashlib import sha256
import re
import unittest
from unittest.mock import Mock

import verify as study


def select(rows, citation):
    return next(c for c in rows if c["citation"] == citation)


class Orders(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry, cls.locations, cls.readers = study.materials()
        cls.rows = study.read(study.HERE / "readings.json")
        cls.press = study.read(study.HERE / "summaries.json")
        cls.result = study.verify()
        cls.decisions = cls.result["judgments"]

    def reconcile(self, rows, summaries=None):
        return study.rebuild(rows, self.registry, self.locations, self.readers,
                             self.press if summaries is None else summaries)

    def test_complete_frame(self):
        s = self.result["summary"]
        self.assertEqual([s[k] for k in ("judgments", "case_ids", "opinions", "proposals")], [22, 28, 52, 66])
        self.assertEqual([s[k] for k in ("panel_places", "memberships", "panel_places_by_id")], [116, 123, 150])
        self.assertEqual(s["panel_divisions"], {"5-0": 13, "7-0": 2, "4-1": 5, "3-2": 5, "6-1": 3})
        self.assertEqual(s["methods"]["all"]["results"], {"allow": 13, "dismiss": 14, "part": 1})
        self.assertEqual(s["earlier_groups"], {"majority": 22, "split": 1, "aligned": 18, "opposed": 11})
        self.assertEqual(s["readings"]["same_pins"], 23)
        self.assertEqual(s["readings"]["overlapping_pins"], 52)
        self.assertEqual(s["readings"]["same_support"], 9)
        self.assertEqual(s["readings"]["same_both_lists"], 5)
        self.assertEqual([s["distinct_paragraphs"], s["paragraphs_across_editions"]], [385, 501])

    def test_every_case_in_readable_guide_matches_the_data(self):
        files = {f["url"]: (c, f) for c in self.decisions for f in c["files"]}
        labels = {"allow": "Allow", "dismiss": "Dismiss", "part": "Allow in part"}
        year = None
        for line in (study.HERE / "cases.md").read_text(encoding="utf-8").splitlines():
            if line.startswith("## "):
                year = int(line[3:])
            if not re.match(r"^\| \d+", line):
                continue
            number, links, result, note = (p.strip() for p in line.strip("|").split("|"))
            urls = re.findall(r"\((https:[^)]*)\)", links)
            self.assertTrue(urls)
            pins = re.search(r"\[([0-9, –]+)\]$", note)[1]
            for url in urls:
                c, f = files.pop(url)
                self.assertEqual(c["citation"], f"[{year}] UKSC {number}")
                votes = f["counts"][f["result"]]
                self.assertEqual(result, f'{labels[f["result"]]} {votes}–{len(c["panel"]) - votes}')
                register = self.registry[c["citation"]]
                for interval in pins.split(", "):
                    ends = [int(n) for n in interval.split("–")]
                    study.check_pins(list(range(ends[0], ends[-1] + 1)), register, self.locations)
        self.assertFalse(files)

    def test_appeal_by_appeal(self):
        c = select(self.decisions, "[2025] UKSC 30")
        self.assertEqual(c["views"][1]["earlier_group"], "split")
        self.assertEqual([(f["id"], f["counts"]) for f in c["files"]],
                         [("UKSC/2024/0045", {"dismiss": 4, "allow": 1}), ("UKSC/2024/0055", {"dismiss": 5})])

    def test_mixed_code_survives_reversing_the_two_results(self):
        rows = deepcopy(self.rows)
        c = select(rows, "[2025] UKSC 30")
        c["views"][1]["votes"].reverse()
        opinions = study.byline_reads(c, self.registry[c["citation"]], self.locations, self.readers)
        self.assertEqual(opinions[1]["earlier_group"], "split")
        with self.assertRaisesRegex(ValueError, "summary result"):
            self.reconcile(rows)

    def test_swap_appeal_identity_even_with_same_result(self):
        rows = deepcopy(self.rows)
        select(rows, "[2024] UKSC 41")["files"].reverse()
        with self.assertRaisesRegex(ValueError, "Case ID order"):
            self.reconcile(rows)

    def test_duplicate_judgment_does_not_preserve_frame(self):
        rows = deepcopy(self.rows)
        rows[-1] = rows[-2]
        with self.assertRaisesRegex(ValueError, "coverage"):
            self.reconcile(rows)

    def test_missing_case_in_consolidated_appeal(self):
        rows = deepcopy(self.rows)
        select(rows, "[2024] UKSC 1")["views"][1]["votes"].pop()
        with self.assertRaisesRegex(ValueError, "Directions missing"):
            self.reconcile(rows)

    def test_repeated_judges_never_count_twice(self):
        c = select(self.decisions, "[2024] UKSC 36")
        self.assertEqual(len(c["overlap"]), 5)
        self.assertEqual(c["files"][0]["counts"], {"part": 5})
        with self.assertRaisesRegex(ValueError, "Incompatible"):
            study.count(c["panel"], c["views"], ["part", "allow"])

    def test_no_conflicting_subsidiary_answer_for_repeated_judge(self):
        rows = deepcopy(self.rows)
        c = select(rows, "[2026] UKSC 5")
        positions = c["issues"][0]["positions"]
        positions[2]["answer"] = positions[1]["answer"]
        with self.assertRaisesRegex(ValueError, "Incompatible"):
            self.reconcile(rows)

    def test_first_heading_cannot_supply_the_majority_in_ccc(self):
        c = select(self.decisions, "[2026] UKSC 5")
        f = c["files"][0]
        self.assertEqual(f["counts"], {"allow": 4, "dismiss": 1})
        self.assertEqual(f["tests"]["first"], {"allow": 2, "open": 3})
        self.assertEqual(study.winner(f["tests"]["first"]), "open")
        self.assertEqual(c["issues"][0]["counts"], {"Assess damages": 3, "Decide whether and how much": 1,
                                                    "Dismiss": 1})

    def test_liability_and_assessment_are_separate(self):
        c = select(self.decisions, "[2024] UKSC 19")
        self.assertEqual(c["files"][0]["counts"], {"allow": 3, "dismiss": 2})
        self.assertEqual([q["counts"] for q in c["issues"]], [{"Yes": 5}, {"No": 3, "Yes": 2}])

    def test_no_implied_answer_to_an_unnecessary_question(self):
        c = select(self.decisions, "[2026] UKSC 25")
        self.assertEqual(c["issues"][0]["counts"], {"Left open": 3, "No": 2})

    def test_one_heading_can_understate_endorsement(self):
        c = select(self.decisions, "[2025] UKSC 21")
        self.assertEqual(c["views"][1]["agree"], [])
        self.assertEqual(c["views"][0]["links"][0]["there"], [209, 266])
        self.assertEqual(c["issues"][0]["counts"], {"Yes": 7})

    def test_implicit_agreement_and_its_limit(self):
        s = self.result["summary"]["methods"]
        self.assertEqual([s[r]["unassigned"] for r in study.RULES], [0, 3, 63, 41])
        self.assertEqual([s[r]["unanimous"] for r in ("all", "express")], [15, 12])
        self.assertEqual(s["all"]["results"], s["express"]["results"])
        self.assertEqual(s["authors"]["results"]["open"], 15)
        self.assertEqual(s["first"]["results"]["open"], 1)
        incomplete = {f["id"] for c in self.decisions for f in c["files"] if "open" in f["tests"]["express"]}
        self.assertEqual(incomplete, {"UKSC/2025/0165", "UKSC/2023/0052", "UKSC/2023/0053"})
        sales = select(self.decisions, "[2026] UKSC 20")
        self.assertEqual(sales["issues"][0]["counts"], {"Rejects it": 4, "No separate answer": 1})

    def test_agreement_without_an_identified_disposition(self):
        rows = deepcopy(self.rows)
        del select(rows, "[2025] UKSC 15")["views"][1]["links"]
        with self.assertRaisesRegex(ValueError, "express proposal"):
            self.reconcile(rows)

    def test_pin_borrowed_from_another_opinion(self):
        rows = deepcopy(self.rows)
        select(rows, "[2024] UKSC 28")["views"][2]["pins"].insert(0, 85)
        with self.assertRaisesRegex(ValueError, "Wrong author for paragraph 85"):
            self.reconcile(rows)

    def test_cross_reference_needs_correct_speaker(self):
        rows = deepcopy(self.rows)
        select(rows, "[2024] UKSC 28")["views"][2]["links"][0]["order"] = 2
        with self.assertRaisesRegex(ValueError, "Wrong author for paragraph 85"):
            self.reconcile(rows)

    def test_location_must_hold_across_all_copies(self):
        register = self.registry["[2024] UKSC 1"]
        last = register["editions"][-1]
        self.assertNotEqual(last, register["url"])
        positions = {**self.locations, last: {**self.locations[last], 251: 0}}
        with self.assertRaisesRegex(ValueError, "Wrong location"):
            study.check_pins([251], register, positions, 2)

    def test_press_check_cannot_double_count_one_case(self):
        press = deepcopy(self.press)
        ids = select(press, "[2024] UKSC 41")["observations"][0]["ids"]
        ids[-1] = ids[0]
        with self.assertRaisesRegex(ValueError, "Unmatched case"):
            self.reconcile(self.rows, press)

    def test_later_check_is_disjoint_and_complete(self):
        first = self.result["press"]
        rest = self.result["remaining_press"]
        appearances = [c["citation"] for c in first + rest]
        self.assertEqual([len(first), len(rest)], [9, 13])
        self.assertCountEqual(appearances, self.registry.keys())
        s = self.result["summary"]
        self.assertEqual(s["press_summaries"]["matching_divisions"], 15)
        self.assertEqual(s["remaining_summaries"]["matching_divisions"], 12)
        self.assertEqual(s["remaining_summaries"]["unresolved"], ["UKSC/2023/0101"])

    def test_urs_is_unanimous_by_named_judges(self):
        press = select(self.result["remaining_press"], "[2025] UKSC 21")
        record, = press["observations"]
        self.assertEqual((record["evidence"], record["support"]), ("named judges", 7))

    def test_cannot_copy_the_judgment_count_into_a_conflicting_summary(self):
        press = deepcopy(self.result["remaining_press"])
        record, = select(press, "[2025] UKSC 2")["observations"]
        record["support"] = 4
        with self.assertRaisesRegex(ValueError, "Do not infer"):
            study.challenge(self.decisions, press, remainder=True)

    def test_bank_summary_cannot_be_counted_as_written(self):
        c = select(self.decisions, "[2025] UKSC 2")
        s = self.result["bank"]
        p = s["as_printed"]
        self.assertEqual(s["counts"], {"dismiss": 4, "allow": 1})
        self.assertEqual(s["domestic"], {"Yes": 5})
        self.assertEqual((s["conflict"], len(c["panel"])), (["Lord Briggs"], 5))
        bad = [{"authors": [p["lead"]], "agree": p["agree"]}, {"authors": p["dissent"], "agree": []}]
        with self.assertRaisesRegex(ValueError, "Incompatible"):
            study.count(c["panel"], bad, ["dismiss", "allow"])

    def test_no_silent_correction_of_the_source(self):
        original = study.read(study.HERE / "bank.json")
        original["as_printed"]["agree"].remove("Lord Briggs")
        with self.assertRaisesRegex(ValueError, "double assignment"):
            study.bank(original, self.decisions, self.result["remaining_press"])

    def test_two_mentions_can_be_valid_in_another_case(self):
        c = select(self.decisions, "[2024] UKSC 1")
        self.assertEqual(c["overlap"], ["Lord Sales"])
        self.assertEqual(study.count(c["panel"], c["views"], ["dismiss", "allow", "dismiss"]),
                         {"dismiss": 6, "allow": 1})

    def test_same_count_changed_prose_is_detected(self):
        altered = deepcopy(self.result)
        c = select(altered["judgments"], "[2024] UKSC 19")
        c["views"][0]["note"] = c["views"][1]["note"]
        with self.assertRaisesRegex(ValueError, "results.json"):
            study.check_product(altered)

    def test_boolean_cannot_replace_a_vote_count(self):
        altered = deepcopy(self.result)
        altered["bank"]["counts"]["allow"] = True
        self.assertEqual(self.result, altered)  # Python compares True and 1 as equal.
        with self.assertRaisesRegex(ValueError, "results.json"):
            study.check_product(altered)


class PriorAuthorities(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry, cls.locations, _ = study.materials()
        cls.inputs = study.read(study.HERE / "authorities.json")
        cls.receipts = study.read(study.HERE / "receipts.json")

    def check(self, data):
        return study.authority(data, self.receipts, self.registry, self.locations)

    def test_unanimity_and_conditional_agreement(self):
        result = self.check(self.inputs)
        self.assertEqual(result["counts"], {"proposal": {"allow": 7}, "applies": {"yes": 4, "no": 3},
                                            "adoption": {"preferred": 4, "conditional": 3}})
        self.assertEqual((result["pages"], len(result["differences"])), (24, 3))

    def test_every_link_to_a_pdf_uses_a_checked_page(self):
        guide = (study.HERE / "scope.md").read_text(encoding="utf-8")
        urls = {receipt["url"]: name for name, receipt in self.receipts.items()}
        links = re.findall(r"\((https:[^)]*?\.pdf)#page=(\d+)\)", guide)
        self.assertEqual({u for u, p in links}, set(urls))
        for url, page in links:
            self.assertIn(page, self.inputs["pdfs"][urls[url]]["checks"])

    def test_cannot_use_unanimity_to_erase_the_condition(self):
        data = deepcopy(self.inputs)
        data["earlier_case"]["views"][1]["adoption"] = "preferred"
        with self.assertRaisesRegex(ValueError, "Earlier summary"):
            self.check(data)

    def test_two_judgments_share_one_case_number(self):
        data = deepcopy(self.inputs)
        data["scope"][0]["earlier"] = "fii-2020.pdf"
        with self.assertRaisesRegex(ValueError, "Reversed authorities"):
            self.check(data)

    def test_unchecked_pdf_page(self):
        data = deepcopy(self.inputs)
        data["scope"][0]["references"][0]["pages"] = [34]  # Printed number, PDF page 35.
        with self.assertRaisesRegex(ValueError, "Unchecked PDF"):
            self.check(data)

    def test_changed_file_rejected_before_importing_pdf_libraries(self):
        path = Mock()
        path.read_bytes.return_value = b"%PDF-"
        name = "fii-2020.pdf"
        with self.assertRaisesRegex(ValueError, "Changed PDF"):
            study.read_pdf(path, self.receipts[name], self.inputs["pdfs"][name])

    def test_tolerate_only_the_observed_character_at_the_recorded_offset(self):
        check = {"sha256": sha256(b"well-founded").hexdigest(), "hyphens": [4]}
        study.compare_page("well- founded", "well\x02founded", check)
        for second in ("well_founded", "we\x02l-founded", "well-founded", "wellfounded"):
            with self.subTest(second=second), self.assertRaises(ValueError):
                study.compare_page("well-founded", second, check)


if __name__ == "__main__":
    unittest.main()
