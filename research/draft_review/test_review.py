"""Adverse controls for the seven second readings. These tests are offline."""
from copy import deepcopy
from datetime import date, datetime, timedelta
import gzip
import importlib.util
from pathlib import Path
import runpy
import unittest
import xml.etree.ElementTree as ET

SPEC = importlib.util.spec_from_file_location("draft_review_verify", Path(__file__).with_name("verify.py"))
v = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(v)
s = v.src


class DraftReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = v.replay()
        cls.notes = v.read(v.NOTES)
        cls.work = runpy.run_path(str(v.R / "work/verify_rules.py"))
        cls.info = runpy.run_path(str(v.R / "information/test_refactors.py"))
        cls.place = runpy.run_path(str(v.R / "models/place/experiments.py"))
        cls.areas = v.holidays(s.evidence()[1])

    def test_replay_matches_artifact(self):
        self.assertEqual(self.report, v.read(v.RECORD))
        self.assertEqual(len(self.report["sources"]), 31)
        self.assertEqual(len(self.report["drafts"]), 7)

    def test_original_editions_immutable(self):
        for draft, note in self.notes.items():
            with self.subTest(draft=draft), self.assertRaisesRegex(ValueError, "Changed draft"):
                v.inspect_draft(draft, v.original(draft) + " ", note)

    def test_suggested_words_must_apply(self):
        for draft in v.EDITS:
            note = dict(self.notes[draft], replacement="Delete the provision.")
            with self.subTest(draft=draft), self.assertRaisesRegex(ValueError, "Proposed words"):
                v.inspect_draft(draft, v.original(draft), note)

    def test_unsupported_url_change(self):
        notes = deepcopy(self.notes)
        notes["CJ-D1"]["sources"][0]["url"] = notes["CJ-D1"]["sources"][1]["url"]
        with self.assertRaisesRegex(ValueError, "pinpoint URL"):
            s.check_citations(notes, self.report["sources"])

    def test_edited_medway_extract_even_if_rehashed(self):
        rec = v.read(v.HERE / "evidence/medway.json")
        rec["extract"] = rec["extract"].replace("12 May", "13 May")
        rec["extract_sha256"] = s.digest(rec["extract"].encode())
        with self.assertRaisesRegex(ValueError, "Re-read Medway"):
            s.check_medway(rec)

    def test_edition_and_ambiguous_anchors(self):
        key, pins = s.CHECKS["company"]
        filename, _, _ = s.receipt("company", key)
        root = ET.fromstring(gzip.decompress(filename.read_bytes()))
        with self.assertRaisesRegex(ValueError, "Wrong edition"):
            s.check_xml(root, key.replace("2025-01-01", "2026-12-01"), pins)
        node = root.find(".//*[@id='rule-6.5-3-b']")
        root.append(deepcopy(node))
        with self.assertRaisesRegex(ValueError, "Expected one"):
            s.check_xml(root, key, pins)

    def test_same_payroll_total_three_adjustments(self):
        rows = v.tax(self.work)["cases"]
        self.assertEqual([row["counted"] for row in rows], [4100, 4000, 4100])
        self.assertEqual([row["thresholds"] for row in rows], [False, True, False])
        with self.assertRaisesRegex(ValueError, "PAYE"):
            v.adjusted(4100, 4200, 0)

    def test_shifting_tax_equality_is_detected(self):
        altered = dict(self.work, restated_gate=lambda a, d: a - d > 100000 and 5 * (a - d) > a)
        with self.assertRaisesRegex(ValueError, "Tax threshold"):
            v.tax(altered)

    def test_receipt_day_does_not_depend_on_explicit_label(self):
        cases = v.review(self.info, self.areas)["controls"]
        self.assertEqual([c["reply_day"] for c in cases], [41, 41, 40, 40])
        self.assertEqual([c["late"] for c in cases], [True, True, False, True])
        self.assertEqual([c["day_40"] for c in cases[::2]], ["2025-03-03", "2025-03-04"])

    def test_earlier_possible_finish_independently_fails(self):
        # The legal finding is an input. Suppressing it should break the control.
        def omit_promptness(case):
            return {"time to notify"} if case.notification_day > 40 else set()

        changed = dict(self.info, draft_review=omit_promptness)
        with self.assertRaisesRegex(ValueError, "review obligations"):
            v.review(changed, self.areas)

    def test_regional_calendar_switch(self):
        both = deepcopy(self.areas)
        both["england-and-wales"].add(date(2025, 3, 17))
        with self.assertRaisesRegex(ValueError, "Regional holiday"):
            v.service(self.work, both)

    def test_handing_to_someone_is_insufficient(self):
        stamp = datetime(2025, 3, 14, 16, 29, 59)
        london = self.areas["england-and-wales"]
        self.assertEqual(v.personal(stamp, True, london), "2025-03-14")
        self.assertEqual(v.personal(stamp + timedelta(seconds=1), True, london), "2025-03-17")
        self.assertEqual(v.personal(stamp, False, london), "no date by this route")
        self.assertEqual(v.personal(stamp, None, london), "check recipient")

    def test_no_receipt_yet_different_attempts(self):
        cases = v.repairs(self.info)
        self.assertEqual([r["short_term"] for r in cases["at_review"]], [None, None])
        self.assertEqual([r["attempt"] for r in cases["at_review"]], [True, False])
        self.assertEqual([r["limit"] for r in cases["arithmetic"]], [None, "2024-03-08", "2024-03-12"])

    def test_inclusive_pause_and_impossible_order(self):
        with self.assertRaisesRegex(ValueError, "Invalid repair"):
            v.short_deadline(date(2024, 3, 1), date(2024, 2, 23), date(2024, 2, 22))
        def seven_days(limit, request, received):
            return received + 7 if received else None

        with self.assertRaisesRegex(ValueError, "Repair clock"):
            v.repairs(dict(self.info, draft_rejection_limit=seven_days))

    def test_deposit_and_repayment_are_independent(self):
        first, second = v.housing(self.place)
        self.assertEqual(first["paragraph_7_date"], second["paragraph_7_date"])
        self.assertEqual(first["day_30"], second["day_30"])
        self.assertIsNone(first["paragraph_4c_end"])
        self.assertEqual(second["paragraph_4c_end"], "2024-03-21")
        self.assertEqual(v.holding_case(date(2024, 3, 1), date(2024, 3, 15)), "review the deadline itself")

    def test_losing_minutes_or_the_saving(self):
        rows = v.planning(self.place)["cases"]
        self.assertEqual(rows[0]["statement"][:10], rows[1]["statement"][:10])
        self.assertEqual([r["condition_met"] for r in rows], [False, True])
        # A routine discarding all earlier notices loses the good reply.
        def drop(*args):
            parts = self.place["planning"](*args).split(",")
            parts[2] = parts[-1]
            return ",".join(parts)

        with self.assertRaisesRegex(ValueError, "Written route"):
            v.planning(dict(self.place, planning=drop))

    def test_unknown_sequence_cannot_authorise(self):
        notice = datetime(2025, 5, 30, 10)
        start = datetime(2025, 6, 2)
        self.assertEqual(v.written_route(notice, None, start), "check sequence")
        self.assertFalse(v.written_route(notice, notice, start))
        self.assertFalse(v.written_route(notice, start, start))

    def test_order_independent_mixed_ages(self):
        rows = v.convictions(self.report["sources"])
        self.assertEqual([r["table"] for r in rows], [2, 2, 1, 1])
        self.assertEqual([r["pounds"] for r in rows], [21, 21, 16, 16])
        self.assertEqual({r["version"] for r in rows}, {"2019-06-28"})
        with self.assertRaisesRegex(ValueError, "Outside the age"):
            v.surcharge([(13, 17), (14, 17)], {"1": 16, "2": 21})

    def test_table_row_shift_is_detected(self):
        receipts = deepcopy(self.report["sources"])
        receipts["prices"]["tables"]["1"] = 21
        with self.assertRaisesRegex(ValueError, "2019 entries"):
            v.convictions(receipts)


if __name__ == "__main__":
    unittest.main()
