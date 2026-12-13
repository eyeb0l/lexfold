"""Check the bridge to the sealed rows and the implications of using a common choice."""
from copy import deepcopy
from fractions import Fraction
from itertools import product
import unittest

from counts import PHRASE, Row, check_literals, choices, pair, period, project, reference
from verify import alternatives, change, claims, source


class Inputs(unittest.TestCase):
    def setUp(self):
        web = dict(citation="[2025] UKSC 1", answer="yes")
        paper = dict(citation="[2025] UKSC 1", answer="none")
        hits = [dict(expression="overruled", family="overrule"),
                dict(expression="depart further from", family="depart"),
                dict(expression="overrule", family="overrule")]
        case = dict(web=web, paper=paper,
                    html=dict(handed="2025-01-29", url="web"),
                    pdf=dict(handed="2025-01-29", url="pdf"),
                    article=dict(sha256="web-hash", matches=deepcopy(hits)))
        search = dict(citation="[2025] UKSC 1", key="2025-1", handed="2025-01-29", year=2025,
                      html=["web"], pdf="pdf", narrow=True, matches=hits)
        doc = dict(sha256="pdf-hash", matches=deepcopy(hits))
        mask = "x overruled. x depart x from x. overrule x"
        self.args = case, search, doc, {"web-hash": mask, "pdf-hash": mask}

    def test_repeated_tokens_open_one_judgment(self):
        row = pair(2025, 1, *self.args)
        self.assertEqual(row.trace(), "2025-1|yes|none|depart,overrule|2025012|?|true|true")

    def test_order_and_multiplicity_must_match_both_editions(self):
        for key in ("web-hash", "pdf-hash"):
            for mask in ("x depart x from x overruled overrule", "overrule depart from"):
                with self.subTest(key=key, mask=mask), self.assertRaisesRegex(ValueError, "ordered"):
                    args = deepcopy(self.args)
                    args[3][key] = mask
                    pair(2025, 1, *args)

    def test_missing_projection_cannot_count_as_an_empty_search(self):
        del self.args[3]["web-hash"]
        with self.assertRaisesRegex(ValueError, "Missing search projection"):
            pair(2025, 1, *self.args)

    def test_relabelled_expression_or_inconsistent_narrow_flag(self):
        for i, edit in ((0, "family"), (1, "narrow"), (2, "answer")):
            with self.subTest(field=edit), self.assertRaises(ValueError):
                args = deepcopy(self.args)
                if i == 0:
                    args[2]["matches"][0]["family"] = "depart"
                if i == 1:
                    args[1]["narrow"] = 1
                if i == 2:
                    args[0]["web"]["answer"] = "no"
                pair(2025, 1, *args)

    def test_identity_mismatches(self):
        for key in ("handed", "citation", "key", "html", "pdf", "year"):
            with self.subTest(field=key), self.assertRaisesRegex(ValueError, "Mismatched"):
                args = deepcopy(self.args)
                args[1][key] = "different"
                pair(2025, 1, *args)

    def test_search_boundaries(self):
        for s in ("overrules", "overruling", "disapproves", "disapproving", "wrongly decided",
                  "should no longer be followed", "should not be followed", "departed x x x from"):
            self.assertTrue(PHRASE.fullmatch(s), s)
        for s in ("overrulingx", "xoverrule", "should be followed", "wrongly x decided",
                  "departs x x x x from", "depart x. from"):
            self.assertIsNone(PHRASE.search(s), s)


class Choices(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, cls.occurrences = project()
        cls.summary, cls.transcript = reference(cls.rows)

    def test_seals_inventory_and_proof_coverage(self):
        self.assertEqual((len(self.rows), self.occurrences), (130, 320))
        check_literals(self.rows, source("Opening"))
        self.assertEqual([c["name"].split(".")[-1] for c in claims()],
                         ["least_margin", "primary", "previous", "through_december_first", "combined"])
        self.assertEqual(len(self.transcript.splitlines()), 130 + 4 + 32 + 8 + 4 + 1024)

    def test_all_pairs_of_readings(self):
        for a, b in product(("yes", "none", "open"), repeat=2):
            with self.subTest(web=a, paper=b):
                x = Row(2025, 1, a, b, ())
                possibilities = {k for _, (_, _, k) in choices([x])}
                expected = {("yes", "yes"): {1}, ("none", "none"): {0}}.get((a, b), {0, 1})
                self.assertEqual(possibilities, expected)

    def test_same_aggregates_wrong_citations(self):
        first, second = [r for r in self.rows if r.year == 2025][:2]
        swapped = self.rows.copy()
        swapped[swapped.index(first)] = first._replace(web=second.web, paper=second.paper)
        swapped[swapped.index(second)] = second._replace(web=first.web, paper=first.paper)
        revised, trace = reference(swapped)
        self.assertEqual(revised, self.summary)
        mismatch = [x.split("|")[0] for x, y in zip(
            self.transcript.splitlines(), trace.splitlines(), strict=True) if x != y]
        self.assertEqual(mismatch, ["2025-1", "2025-2"])
        forced, switched, _ = alternatives(source("Opening"))
        check_literals(swapped, switched)
        for altered in (forced, switched):
            with self.assertRaisesRegex(ValueError, "entire Lean table"):
                check_literals(self.rows, altered)

    def test_control_must_act_on_one_unambiguous_site(self):
        for text in ("abc", "aa", ""):
            with self.assertRaisesRegex(ValueError, "control site"):
                change(text, "a", "a" if text == "abc" else "b")

    def test_free_rows_and_joint_triples(self):
        for key, expected in {
            "2024": (24, 16, 3, 8, 6),
            "2025": (18, 26, 5, 32, 12),
            "2026": (15, 21, 2, 4, 3),
            "all": (57, 63, 10, 1024, 60),
        }.items():
            summary = self.summary[key]
            self.assertEqual((summary["fixed_in"], summary["fixed_out"], len(summary["free"]),
                              summary["choices"], summary["distinct_triples"]), expected)

    def test_primary_bounds_are_attained_together_with_their_count_denominators(self):
        primary = self.summary["2025"]
        self.assertEqual(primary["coverage"], {"narrow": [[6, 23], [6, 18]],
                                               "wide": [[10, 20], [13, 21]],
                                               "gain": [[4, 20], [7, 21]]})
        rows = [r for r in self.rows if r.year == 2025]
        points = {p for _, p in choices(rows)}
        self.assertIn((6, 10, 20), points)
        self.assertIn((6, 13, 21), points)
        actual = {Fraction(b - a, k) for a, b, k in points}
        self.assertNotIn(Fraction(10, 20) - Fraction(6, 18), actual)
        self.assertNotIn(Fraction(13, 21) - Fraction(6, 23), actual)

    def test_coverage_and_yield_have_different_denominators(self):
        for key, expected in {"2024": (5, 52), "2025": (8, 21),
                              "2026": (13, 60), "all": (163, 871)}.items():
            s = self.summary[key]
            self.assertEqual(Fraction(*s["minimum_yield_advantage"]), Fraction(*expected))
            self.assertGreater(s["minimum_missed_by_wide"], 0)
        self.assertEqual(self.summary["2025"]["attaining_inclusions"],
                         [f"[2025] UKSC {n}" for n in (15, 30, 43)])

    def test_separate_yield_extremes_can_also_be_incompatible(self):
        # In 2024, reaching 18 wider positives requires the one unresolved
        # narrow hit. It cannot be combined with the minimum of six narrow hits.
        rows = [r for r in self.rows if r.year == 2024]
        self.assertNotIn((6, 18), {(a, b) for _, (a, b, _) in choices(rows)})
        self.assertLess(Fraction(6, 8) - Fraction(18, 26), Fraction(5, 52))

    def test_insufficient_denominators_and_a_counterexample_to_generalisation(self):
        a = Row(2024, 1, "yes", "yes", ("overrule",))
        b = Row(2024, 2, "yes", "yes", ("depart",))
        c = Row(2024, 3, "yes", "yes", ())
        with self.assertRaisesRegex(ValueError, "denominators"):
            period([a], "one")
        # Equal yields in this invented list, even though the wider search
        # opens more positive judgments and still misses a third.
        with self.assertRaisesRegex(ValueError, "comparison"):
            period([a, b, c], "equal yield")


if __name__ == "__main__":
    unittest.main()
