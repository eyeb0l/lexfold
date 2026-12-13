"""Offline regression tests for the history records and the savings calculation."""

import re
import unittest
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urldefrag
from xml.etree import ElementTree as ET

from capture import paragraph
from check_lean import evaluate, examples
from verify import (
    HERE,
    HISTORY,
    RECEIPTS,
    RECORDS,
    all_events,
    check_history,
    citations,
    digest,
    iso,
    judicial_entries,
    read,
    verify,
    word_test,
    xml_text,
)


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.data = read(RECORDS)
        self.receipts = read(RECEIPTS)
        self.events = {event["id"]: event for event in all_events(self.data)}

    def rejected(self, reason):
        with self.assertRaisesRegex(ValueError, reason):
            verify(self.data, self.receipts)

    def test_complete_bundle(self):
        verify(self.data, self.receipts)
        self.assertEqual(19, len(self.events))
        self.assertEqual(43, sum(1 for _ in citations(self.data)))
        self.assertEqual(24, len(self.data["sources"]))
        self.assertEqual(
            {
                key
                for key, row in self.events.items()
                if row["date"] > self.data["baseline"]
            },
            {
                "afshar-appeal",
                "jwanczuk-practice",
                "jwanczuk-merits",
                "augustine-facts",
                "augustine-test",
            },
        )

    def test_essay_has_direct_evidence_and_all_three_routes(self):
        links = set(
            re.findall(
                r"\]\(([^)]+)\)", (HERE / "essay.md").read_text(encoding="utf-8")
            )
        )
        routes = {f"histories.html#{row['id']}" for row in self.data["histories"]}
        routes.add("downloads/History.lean")
        self.assertTrue(routes <= links)
        sources = {row["url"] for row in self.data["sources"].values()}
        other = {
            "https://lexifina.com/blog/formalizing-all-us-case-law-in-lean",
            "https://publications.parliament.uk/pa/ld200607/ldjudgmt/jd071017/johns-1.htm",
            "https://caselaw.nationalarchives.gov.uk/ewca/civ/2023/1156",
        }
        # The worked readings use a negative control, a later tribunal decision
        # and a second edition of the Supreme Court judgment. These are not
        # additional events in the frozen three histories.
        examples = {
            "https://supremecourt.uk/uploads/uksc_2021_0159_judgment_f4870aba65.pdf#page=1",
            "https://assets.publishing.service.gov.uk/media/6a6348602dc18ebe4c3b2b96/"
            "Mr_M_Palanki_v_The_Big_Table_Group_Limited_-_3315213-2023_7_3304904-2023__-__Judgment.pdf#page=8",
            "https://supremecourt.uk/cases/judgments/uksc-2023-0152",
        }
        self.assertTrue(examples <= links)
        self.assertEqual(
            other | {urldefrag(url)[0] for url in examples},
            {urldefrag(url)[0] for url in links - routes} - sources,
        )

    def test_earlier_event_with_post_baseline_testimony(self):
        baseline = self.data["baseline"]
        later = {
            (event["id"], ref["source"])
            for event, ref in citations(self.data)
            if event["date"] <= baseline
            and self.data["sources"][ref["source"]].get("date", "") > baseline
        }
        self.assertEqual({("jwanczuk-follow", "jwanczuk")}, later)

    def test_decisions_and_their_witnesses(self):
        rows = re.findall(
            r'⟨"([^"]+)", "([^"]+)", \d+, "([^"]+)", \d+,',
            judicial_entries(self.data),
        )
        self.assertEqual(16, len(rows))
        self.assertEqual(
            [
                ("rothwell-damage", "rothwell", "axa"),
                ("jwanczuk-follow", "jwanczuk-ewca", "jwanczuk"),
            ],
            [row for row in rows if row[1] != row[2]],
        )
        self.assertIn(("jwanczuk-practice", "jwanczuk", "jwanczuk"), rows)
        self.assertIn(("jwanczuk-merits", "jwanczuk", "jwanczuk"), rows)

    def test_reporting_court_substituted_for_original_court(self):
        for original, report in (
            ("rothwell-damage", "axa-scope"),
            ("jwanczuk-follow", "jwanczuk-practice"),
        ):
            with self.subTest(original=original):
                event = self.events[original]
                actor = event["actor"]
                event["actor"] = self.events[report]["actor"]
                self.rejected(f"{original}: wrong opinion attributed")
                event["actor"] = actor

    def test_wrong_court_with_same_judge(self):
        self.events["jwanczuk-follow"]["actor"] = "Supreme Court · Underhill LJ"
        self.rejected("jwanczuk-follow: wrong opinion attributed")

    def test_earlier_report_with_wrong_witness(self):
        self.events["jwanczuk-follow"]["evidence"][0]["source"] = "augustine"
        self.rejected("expected a later account")

    def test_lean_actor_and_witness_swap_preserves_both_dates(self):
        code = HISTORY.read_text(encoding="utf-8")
        for point, actor, day, witness in (
            ("rothwell-damage", "rothwell", 732966, "axa"),
            ("jwanczuk-follow", "jwanczuk-ewca", 738804, "jwanczuk"),
        ):
            with self.subTest(point=point):
                original = f'⟨"{point}", "{actor}", {day}, "{witness}",'
                swapped = f'⟨"{point}", "{witness}", {day}, "{actor}",'
                self.assertEqual(1, code.count(original))
                with self.assertRaisesRegex(ValueError, "Lean judicial entries differ"):
                    check_history(self.data, code.replace(original, swapped))

    def test_duplicate_json_keys(self):
        with TemporaryDirectory() as folder:
            file = Path(folder) / "duplicate.json"
            file.write_text('{"claim":"one","claim":"two"}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicate key"):
                read(file)

    def test_approved_and_rejected_points_cannot_swap_places(self):
        self.events["agnew-link"]["target"] = "bear-gap"
        self.events["agnew-gap"]["target"] = "bear-link"
        self.rejected("kind of treatment changed")

    def test_later_report_is_not_the_original_ruling(self):
        self.events["deksne-report"]["relation"] = "rejects"
        self.rejected("kind of treatment changed")

    def test_circular_link(self):
        self.events["agnew-gap"]["target"] = "agnew-gap"
        self.rejected("circular target")

    def test_blank_claim(self):
        self.events["agnew-link"]["claim"] = "   "
        self.rejected("incomplete statement")

    def test_changed_judge(self):
        self.events["agnew-gap"]["actor"] = "Supreme Court · Lady Simler"
        self.rejected("wrong opinion attributed")

    def test_reporting_date_and_event_date(self):
        self.events["rothwell-damage"]["date"] = "2008-10-17"
        self.rejected("expected a later account")

    def test_relabelled_later_account(self):
        self.events["jwanczuk-follow"]["scope"] = "Great Britain"
        self.rejected("expected a later account")

    def test_wrong_decision_date(self):
        self.events["deksne-report"]["date"] = "2024-10-16"
        self.rejected("event date differs")

    def test_royal_assent_substituted_for_commencement(self):
        self.events["scots-change"]["date"] = "2009-04-17"
        self.rejected("wrong commencement")

    def test_commencement_substituted_for_application(self):
        self.events["wages-limit"]["date"] = "2015-01-08"
        self.rejected("wrong presentation date")

    def test_wrong_document_version(self):
        self.data["sources"]["gbwages"]["url"] = self.data["sources"]["gbwages"][
            "url"
        ].removesuffix("/2025-01-01")
        self.rejected("source titles, dates or URLs changed")

    def test_altered_judgment_quote(self):
        row = self.events["agnew-link"]["evidence"][0]
        row["quote"] = row["quote"].replace("unimpeachable", "wrong")
        self.rejected("quote mismatch")

    def test_genuine_quote_attached_to_wrong_point(self):
        rejected = self.events["agnew-gap"]["evidence"]
        approved = self.events["agnew-link"]["evidence"]
        rejected[0], approved[0] = approved[0], rejected[0]
        self.rejected("wrong event or locator")

    def test_wrong_pdf_page(self):
        row = self.events["agnew-link"]["evidence"][0]
        row["href"] = row["href"].replace("page=37", "page=36")
        self.rejected("wrong PDF page")

    def test_nested_paragraph_numbers_do_not_confuse_the_source(self):
        pages = [""] * 28
        pages[11] = "79. Earlier quotation\n80. End"
        pages[27] = "79. Judge speaking\n80. Next point"
        self.assertEqual("Judge speaking", paragraph("demello", pages, 79))
        pages[27] += "\n79. A second candidate on the same page"
        with self.assertRaisesRegex(ValueError, "expected one paragraph start"):
            paragraph("demello", pages, 79)

    def test_heading_does_not_count_as_judicial_reasoning(self):
        pages = [""] * 26
        pages[25] = "78. One series.\n(4) Issues about a series\n79. Next point."
        self.assertEqual("One series.", paragraph("agnew", pages, 78))

    def test_working_time_comparison_covers_both_provisions(self):
        report = self.receipts["judgments"]["agnew"]["workingTime"]["[73]"]
        report["regulations"].pop()
        self.rejected("recheck the two working time provisions")

    def test_cannot_count_the_following_heading(self):
        report = self.receipts["judgments"]["agnew"]["workingTime"]["[78]"]
        report["seriesCount"] += 1
        self.rejected("recheck the two working time provisions")

    def test_offset_outside_passage(self):
        row = self.receipts["judgments"]["agnew"]["extracts"]["[121]"]
        row["offset"] = row["characters"]
        self.rejected("outside paragraph")

    def test_missing_positive_control(self):
        words = self.receipts["judgments"]["agnew"]["window"]["vocabulary"]
        words.remove(digest("scotland"))
        self.rejected("missing positive controls")

    def test_false_negative_in_the_positive_window(self):
        words = self.receipts["judgments"]["deksne"]["window"]["vocabulary"]
        words.remove(digest("overruled"))
        self.rejected("unexpected literal search")

    def test_search_only_in_named_passages(self):
        self.assertEqual(
            {"agnew": False, "demello": False, "deksne": True}, word_test(self.receipts)
        )
        self.assertEqual(
            {"agnew": True, "demello": True, "deksne": False},
            word_test(self.receipts, "error"),
        )
        self.receipts["judgments"]["agnew"]["window"]["paragraphs"] = [121, 122]
        self.rejected("changed test passage")

    def test_changed_statutory_source_digest(self):
        self.receipts["xml"]["ni"] = "0" * 64
        self.rejected("source digest mismatch")

    def test_deleted_citation_even_if_source_still_present(self):
        self.events["scots-change"]["evidence"].pop(1)
        self.rejected("anchors changed")

    def test_wrong_statutory_locator(self):
        self.events["scots-change"]["evidence"][0]["pinpoint"] = "s 1(1)"
        self.rejected("wrong printed locator")

    def test_wrong_statutory_value(self):
        self.events["ni-change"]["evidence"][1]["quote"] = (
            "a claim which is settled after"
        )
        self.rejected("quote missing or ambiguous")

    def test_ambiguous_structural_locator(self):
        root = ET.fromstring('<root><part id="x"/><part id="x"/></root>')
        with self.assertRaisesRegex(ValueError, "ambiguous XML address"):
            xml_text(root, "x")


class SavingsTests(unittest.TestCase):
    def test_appointed_day_is_not_before_itself(self):
        self.assertEqual("notExcepted", evaluate(100, 100, 100, "absent"))
        self.assertEqual("notExcepted", evaluate(100, 100, "absent", 100))
        self.assertEqual("excepted", evaluate(100, 100, "absent", 99))

    def test_incomplete_evidence_can_still_be_decisive(self):
        self.assertEqual("excepted", evaluate(100, 100, 99, "missing"))
        self.assertEqual("excepted", evaluate(100, 100, "missing", 99))
        self.assertEqual("unresolved", evaluate(100, 100, 100, "missing"))
        self.assertEqual("unresolved", evaluate(100, 100, "missing", "missing"))
        self.assertEqual("notInForce", evaluate(100, 99, 98, "missing"))

    def test_every_day_across_both_cutoffs(self):
        start = date(2009, 6, 17).toordinal()
        end = date(2011, 12, 14).toordinal()
        baseline = date(2025, 1, 1).toordinal()
        days = range(start - 366, end + 366)
        differences = [
            day
            for day in days
            if evaluate(start, baseline, day, "absent")
            != evaluate(end, baseline, day, "absent")
        ]
        self.assertEqual(list(range(start, end)), differences)
        self.assertEqual(910, len(differences))
        self.assertIn(iso("2010-07-01").toordinal(), differences)

    def test_lean_comparison_inputs(self):
        claims = list(examples(read(RECORDS)))
        self.assertEqual(216, len(set(claims)))
        self.assertEqual(
            {".notInForce", ".excepted", ".notExcepted", ".unresolved"},
            {line.split(" = ")[1].split(" :=")[0] for line in claims},
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
