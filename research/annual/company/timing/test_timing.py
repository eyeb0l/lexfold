"""Counterexamples and negative controls for the certificate calendar."""
from dataclasses import replace
from datetime import date
from itertools import product
import json
import unittest

from calendar_check import (ASSENT, DAY, HERE, LAST_START, case, evaluate, grid, probes,
                            subsequent, unique, worked)
from sources_timing import L, M, captures, node, one, verify


class CalendarTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = worked()

    def test_assent_and_amended_return(self):
        old, new = self.rows["grant-before"], self.rows["grant-after"]
        self.assertEqual(replace(old, claim=ASSENT, filed=ASSENT), new)
        self.assertEqual((evaluate(old)["result"], evaluate(new)["result"]), ("failed", "open"))
        # Use a later effective date to show the filing-day boundary itself.
        self.assertTrue(evaluate(replace(new, effective=new.filed))["dateTest"])
        self.assertFalse(evaluate(replace(new, effective=new.filed + DAY))["dateTest"])

    def test_context_is_not_a_validity_check(self):
        x = self.rows["grant-after"]
        for f in (replace(x, accompanies=False), replace(x, certificate="final")):
            self.assertTrue(evaluate(f)["dateTest"])
            self.assertFalse(evaluate(f)["survives"])

    def test_ordinary_expiry_differs_from_both_other_readings(self):
        x = self.rows["expiry-transition"]
        self.assertEqual(x.start, LAST_START)
        self.assertEqual(x.claim, ASSENT)
        for facts, expect in [(x, True), (replace(x, start=LAST_START + DAY), False),
                              (replace(x, claim=ASSENT - DAY), False)]:
            self.assertEqual(evaluate(facts)["survives"], expect)
        self.assertTrue(evaluate(self.rows["expiry-before"])["dateTest"])
        self.assertTrue(evaluate(self.rows["expiry-before"])["loss6"])
        self.assertFalse(evaluate(x)["loss6"])

    def test_expiry_at_filing_boundary(self):
        x = self.rows["later-expiry"]
        self.assertTrue(evaluate(x)["survives"])
        self.assertFalse(evaluate(replace(x, on=x.filed))["survives"])
        self.assertTrue(evaluate(replace(x, start=LAST_START, on=x.filed))["survives"])

    def test_historical_and_retrospective_effect(self):
        before = evaluate(self.rows["revoked-before"])
        self.assertTrue(before["atEnd"])
        self.assertFalse(before["dateTest"] or before["loss6"])
        after = evaluate(self.rows["revoked-after"])
        self.assertTrue(after["dateTest"] and after["provisional"] and after["loss6"])
        self.assertFalse(after["survives"])
        preserved = evaluate(self.rows["direction"])
        self.assertTrue(preserved["survives"])
        self.assertFalse(preserved["loss6"])

    def test_direction_does_not_create_later_days(self):
        x = self.rows["revoked-before"]
        self.assertTrue(evaluate(replace(x, direction=True))["survives"])
        self.assertFalse(evaluate(replace(x, direction=True, start=LAST_START + DAY))["survives"])

    def test_only_supersession_protects_the_old_interim(self):
        x = self.rows["replaced-before"]
        self.assertTrue(evaluate(x)["survives"])
        self.assertFalse(evaluate(replace(x, event="expiry"))["survives"])
        self.assertFalse(evaluate(replace(x, event="revocation"))["survives"])

    def test_completion_and_abandonment(self):
        x = self.rows["completed-final"]
        for phase, cert in product(("completed", "abandoned"), ("interim", "final")):
            verdict = evaluate(replace(x, phase=phase, certificate=cert))
            self.assertEqual(verdict["survives"], phase == "abandoned" or cert == "final")

    def test_grant_assumptions_in_worked_cases(self):
        x = replace(self.rows["abandoned-interim"], certificate="final")
        with self.assertRaisesRegex(ValueError, "presupposes actual completion"):
            x.check(worked=True)

    def test_subsequent_period_sensitivity(self):
        x = replace(self.rows["abandoned-interim"], start=LAST_START)
        later = date(2025, 1, 1), date(2026, 3, 20)
        self.assertEqual(subsequent(x, *later), (True, True))
        self.assertEqual(subsequent(replace(x, event="expiry", on=date(2025, 2, 1)), *later), (True, False))
        self.assertEqual(subsequent(replace(x, event="revocation", on=date(2025, 2, 1)), *later), (False, False))
        with self.assertRaises(ValueError):
            subsequent(self.rows["grant-after"], *later)

    def test_independent_completion_loss(self):
        x = self.rows["direction"]
        for state in ("met", "failed", "open"):
            answer = evaluate(replace(x, completion=state))
            self.assertTrue(answer["survives"])
            self.assertEqual(answer["result"], state)
        # Good completion cannot cure a missing certificate earlier.
        self.assertEqual(evaluate(replace(x, accompanies=False, completion="met"))["result"], "failed")

    def test_independent_probes(self):
        self.assertEqual([k for k, _, _ in probes()], ["claim", "filed", "start", "end"])
        for key, a, b in probes():
            self.assertEqual(replace(a, **{key: getattr(b, key)}), b)
            self.assertFalse(evaluate(a)["survives"])
            self.assertTrue(evaluate(b)["survives"])

    def test_grid_has_unique_inputs_and_no_missing_combinations(self):
        records = {f.wire() for f in grid()}
        self.assertEqual(len(records), 69660)
        self.assertEqual(sum(1 for _ in grid()), len(records))

    def test_invalid_calendars(self):
        x = self.rows["grant-after"]
        for bad in (replace(x, end=x.filed), replace(x, start=x.end + DAY), replace(x, direction=True),
                    replace(x, completion=None), replace(x, event="expiry"), replace(x, accompanies=1),
                    replace(x, event="expiry", on=x.effective),
                    replace(x, event="supersession", certificate="final", on=x.filed),
                    replace(x, event="revocation", on=x.filed)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                bad.check()

    def test_reject_changed_expectations_and_synthetic_examples(self):
        x = json.loads((HERE / "cases.json").read_text())[0]
        for bad in (dict(x, claim="2025-03-21"), dict(x, filed="20250319"),
                    dict(x, extra="unreviewed"), dict(x, expect=dict(x["expect"], atEnd=1))):
            with self.assertRaises(ValueError):
                case(bad)
        with self.assertRaises(ValueError):
            json.loads('{"filed": 0, "filed": 1}', object_pairs_hook=unique)


class SourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data, cls.index = captures()

    def change(self, n, old, new, diagnostic):
        # Exercise the semantic checks on the decoded evidence, after the hash check.
        target, attr = next((x, k) for x in n.iter() for k in ("text", "tail") if old in (getattr(x, k) or ""))
        saved = getattr(target, attr)
        try:
            setattr(target, attr, saved.replace(old, new))
            with self.assertRaisesRegex(ValueError, diagnostic):
                verify(self.data)
        finally:
            setattr(target, attr, saved)

    def test_positive(self):
        self.assertEqual(len(self.index), 10)
        self.assertEqual(verify(self.data)["changed"], {"1179DJ": [2, 3, 6, 7, 8], "1179FC": [2, 3, 6, 7, 8]})

    def test_false_commencement(self):
        d = one(self.data["act"], f".//{M}EnactmentDate")
        original = d.get("Date")
        try:
            d.set("Date", str(date(2025, 3, 21)))
            with self.assertRaisesRegex(ValueError, "Royal Assent"):
                verify(self.data)
        finally:
            d.set("Date", original)

    def test_exclude_boundary_and_replace_or(self):
        p = node(self.data["act"], "section-27-15")
        self.change(p, "on or before", "before", "Period threshold")
        self.change(p, "submitted, or", "submitted, and", "Alternative day")

    def test_claim_is_not_the_period_end(self):
        self.change(node(self.data["act"], "section-27-14"), "claims made", "periods ending", "Claim date")

    def test_commencement_does_not_follow_an_unrelated_link(self):
        p = node(self.data["act"], "section-27-14")
        link = one(p, f".//{L}InternalLink")
        before = verify(self.data)
        self.assertEqual(before["commencement_link"]["Ref"], "section-80")
        try:
            link.set("Ref", "section-27")
            after = verify(self.data)
            self.assertNotEqual(before.pop("commencement_link"), after.pop("commencement_link"))
            self.assertEqual(before, after)
        finally:
            link.set("Ref", "section-80")

    def test_both_sources_and_all_versions_matter(self):
        self.change(node(self.data["act"], "section-27-10"), "revoked", "expired", "Revocation insertion")
        self.change(node(self.data["later"], "section-1179DJ-8"), "submitted", "prepared", "Later receiving")
        self.change(node(self.data["prior"], "section-1179FC-7"), "superseded", "expired", "Former consequences")

    def test_issuer_and_procedure(self):
        self.change(node(self.data["film-assent"], "section-3-4"), "never", "always", "Film issuer")
        self.change(node(self.data["assent"], "section-1179FF-4"), "never", "always", "Issuer rules")
        self.change(node(self.data["claims-later"], "schedule-18-paragraph-83T-2"),
                    "or by amendment", "only", "Claim-bearing return")


if __name__ == "__main__":
    unittest.main()
