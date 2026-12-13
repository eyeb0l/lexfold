"""Adversarial checks on in-memory copies of the Civil Procedure Rules exhibits."""

from copy import deepcopy
from datetime import date, timedelta
import unittest

import check


class ServiceEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources = {
            name: check.receipt(check.HERE / "evidence", name, path, 200)
            for name, path in check.LOCAL.items() if name != "petition"
        }
        cls.corpus = check.xml(check.RAW, check.EDITION, check.CPR + "/" + check.DATE)
        cls.phrase = check.legislation(cls.sources)

    def test_frozen_findings(self):
        self.assertEqual(check.compare(), check.read(check.HERE / "results.json"))

    def test_old_anchor_alone_is_ambiguous(self):
        with self.assertRaisesRegex(ValueError, "2 matches"):
            check.by_id(self.corpus, "rule-73.3-8")

    def test_matching_label_and_uri_cannot_hide_changed_text(self):
        root = deepcopy(self.sources["after"])
        rule = check.by_id(root, "rule-73.7")
        last = check.paragraphs(rule)[-1]
        for piece in last.iter():
            if piece.text and "not required" in piece.text:
                piece.text = piece.text.replace("not required", "required")
        with self.assertRaisesRegex(ValueError, "differs from insertion"):
            check.check_location(root, "73.7", "2023-04-06", self.phrase)

    def test_missing_move_note(self):
        root = deepcopy(self.sources["after"])
        ref = check.by_id(root, "rule-73.3").find(".//{*}CommentaryRef")
        self.assertIsNotNone(ref)
        check.by_id(root, ref.get("Ref")).clear()
        with self.assertRaises(ValueError):
            check.check_location(root, "73.3", "2023-04-06", self.phrase)

    def test_silent_correction_of_made_rule(self):
        insert = deepcopy(self.sources["insert"])
        instruction = check.by_id(insert, "rule-30").find("./{*}P1para/{*}Text")
        instruction.text = instruction.text.replace("73.3", "73.7")
        with self.assertRaisesRegex(ValueError, "2022 instruction"):
            check.legislation({**self.sources, "insert": insert})

    def test_changed_order_of_table_entries(self):
        rule = deepcopy(check.by_id(self.corpus, "rule-2.1"))
        table = rule.find(".//{*}tbody")
        table[-2], table[-1] = table[-1], table[-2]
        with self.assertRaisesRegex(ValueError, "scope entries in order"):
            check.scope_table(rule)

    def test_mislabelled_response(self):
        with self.assertRaisesRegex(ValueError, "address or status"):
            check.receipt(check.OUTER, 15, f"1998/3132/rule/73.7/8/{check.DATE}", 200)
        with self.assertRaisesRegex(ValueError, "document identifier"):
            check.xml(check.RAW, check.EDITION, check.CPR + "/2023-04-05")

    def test_changed_hash_and_missing_http_error(self):
        with self.assertRaisesRegex(ValueError, "hash"):
            check.xml(check.RAW, "0" * 64, check.CPR + "/" + check.DATE)
        with self.assertRaisesRegex(ValueError, "address or status"):
            check.receipt(check.OUTER, 18, f"1998/3132/rule/73.7/8/{check.DATE}", 200)

    def test_dates_against_independent_counts(self):
        terms = check.service_terms(self.corpus)
        dates = {k: date.fromisoformat(s) for k, s in check.example_dates(terms).items()}
        self.assertEqual((dates["service_by"] - dates["order"]).days, 21)
        self.assertEqual((dates["file_by"] - dates["order"]).days, 28)
        self.assertEqual((dates["bank_objection_by"] - dates["bank_served"]).days, 28)
        for key, days in [("service_by", 21), ("objection_by", 7), ("filing_example", 2)]:
            first = dates[f"alternative_{key}"]
            stop = dates["alternative_hearing"]
            between = [first + timedelta(days=i) for i in range(1, (stop - first).days)]
            counted = [d for d in between if days > 5 or d.weekday() < 5]
            self.assertEqual(len(counted), days)
            if days == 2:
                # A Friday filing leaves Monday and Tuesday clear. The weekend is excluded.
                self.assertEqual(first, date(2024, 12, 13))
                self.assertEqual(counted, [date(2024, 12, 16), date(2024, 12, 17)])
            else:
                self.assertEqual(len(between[1:]), days - 1)

    def test_editorial_summary_links_and_dates(self):
        summary = check.read(check.HERE / "claims.json")
        self.assertEqual(summary["as_of"], check.DATE)
        self.assertEqual(summary["territory"], "England and Wales")
        claims = {c["id"]: c for c in summary["claims"]}
        self.assertEqual(len(claims), len(summary["claims"]))
        for claim in claims.values():
            self.assertTrue(claim["limit"] and claim["sources"])
            for source in claim["sources"]:
                self.assertTrue(source["label"] and source["url"].startswith("https://"))
        for key, day in check.example_dates(check.service_terms(self.corpus)).items():
            if key not in ("alternative_filing_example", "alternative_objection_by"):
                claim = "transfer" if key.startswith("alternative_") else "dates"
                self.assertIn(date.fromisoformat(day).strftime("%d %B").lstrip("0"), claims[claim]["finding"])


if __name__ == "__main__":
    unittest.main()
