"""Contrast continuity of costs, a past claim and mere entitlement."""
from copy import deepcopy
from fractions import Fraction
from itertools import product
import unittest

from compare import (OUT, act, basis, branches, conditions, fields, in_pounds, replay,
                     reporting, serial, unique)


class Reading(unittest.TestCase):
    def test_register(self):
        self.assertEqual(serial(replay()), OUT.read_bytes())

    def test_altered_period_or_claim(self):
        for provision, old, new in [
            ("schedule-2-paragraph-21-2", "earliest", "latest"),
            ("schedule-2-paragraph-21-3", "AP2", "AP3"),
            ("schedule-2-paragraph-21-4", "AP2", "AP3"),
            ("section-1179CA-1", "and claimed", "or claimed"),
            ("section-1179C-5", "may", "must"),
        ]:
            with self.subTest(provision=provision):
                ordinary = deepcopy(act("evidence", "later.xml"))
                switch = deepcopy(act("procedure/transitions", "current.xml"))
                doc = switch if provision.startswith("schedule") else ordinary
                for node in unique(doc, provision).iter():
                    if node.text:
                        node.text = node.text.replace(old, new)
                    if node.tail:
                        node.tail = node.tail.replace(old, new)
                with self.assertRaisesRegex(ValueError, provision):
                    conditions(ordinary, switch, act("timing/evidence", "claims-later.xml"))

    def test_prior_period_or_prior_claim(self):
        terms = fields.fields(act("procedure/evidence", "december.xml"))[0]
        guidance = fields.description()
        changed = [x.replace("most recent accounting period", "immediately preceding period") for x in guidance]
        with self.assertRaisesRegex(ValueError, "CREC081400"):
            reporting(terms, changed)
        terms[3] = terms[3].replace("any previous accounting periods", "the previous period")
        with self.assertRaisesRegex(ValueError, "Table 1"):
            reporting(terms, guidance)


class Calculation(unittest.TestCase):
    def test_asymmetric_example(self):
        rows = branches((1000, 900), (1000, 600), (1000, 950))
        self.assertEqual((rows["old_E"], rows["AP2"]["capped"], rows["AP2"]["base"]),
                         (800, 1500, 700))
        full, recent = rows["AP3"]["with_AP1"], rows["AP3"]["without_AP1"]
        self.assertEqual((full["claimed_AP2"], recent["claimed_AP2"]), (900, 50))
        self.assertEqual((full["unclaimed_AP2"], recent["unclaimed_AP2"]), (2400, 1550))
        self.assertEqual(full["unclaimed_AP2_if_E_deducted"], 1600)

    def test_signed_reset(self):
        rows = branches((1000, 900), (1000, 600), (1000, 600))["AP3"]
        self.assertEqual(rows["with_AP1"]["claimed_AP2"], 600)
        self.assertEqual(rows["without_AP1"]["claimed_AP2"], -300)

    def test_do_not_round(self):
        self.assertEqual(basis((1, 1))[2], Fraction(4, 5))
        with self.assertRaisesRegex(ValueError, "whole pounds"):
            in_pounds(branches((1, 1), (1, 0), (1, 1)))

    def test_reject_bad_inputs(self):
        for pair in ((-1, 1), (0, 1), (1, -1), (5.0, 4), (True, True)):
            with self.subTest(pair=pair), self.assertRaises(ValueError):
                basis(pair)

    def test_three_period_invariants(self):
        # Whole inputs in [0, 4]. The reference works in fifths, by subtracting
        # disallowed costs from the world total and then deducting the excess.
        pairs = [(w, q) for w in range(5) for q in range(w + 1)]

        def capped(*periods):
            gross = sum(w for w, _ in periods)
            excluded = sum(w - q for w, q in periods)
            available = 5 * (gross - excluded)
            return available - max(0, available - 4 * gross)

        for a, b, c in product(pairs, repeat=3):
            rows = branches(a, b, c)
            full = rows["AP3"]["with_AP1"]
            recent = rows["AP3"]["without_AP1"]
            self.assertEqual(5 * full["claimed_AP2"], capped(a, b, c) - capped(a, b))
            self.assertEqual(5 * recent["claimed_AP2"], capped(b, c) - capped(a, b))
            self.assertEqual(5 * full["unclaimed_AP2"], capped(a, b, c))
            self.assertEqual(5 * recent["unclaimed_AP2"], capped(b, c))
            self.assertGreaterEqual(full["claimed_AP2"], 0)
            self.assertEqual(rows["AP2"]["base"] + full["claimed_AP2"],
                             full["unclaimed_AP2_if_E_deducted"])
            self.assertEqual(full["unclaimed_AP2"] - full["unclaimed_AP2_if_E_deducted"],
                             rows["old_E"])
            self.assertGreaterEqual(full["claimed_AP2"] - recent["claimed_AP2"], rows["old_E"])


if __name__ == "__main__":
    unittest.main()
