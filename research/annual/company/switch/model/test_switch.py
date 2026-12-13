"""Focused checks of the assumptions, published unknown and signed arithmetic."""
from datetime import date
from fractions import Fraction
from unittest import TestCase

from arithmetic import CUTOFF, PREVIOUS, Costs, calculate, project, report, worked


class SwitchTests(TestCase):
    def test_two_directions_and_control(self):
        cases = worked()
        for name in ("reversal", "common-input"):
            x = cases[name]
            _, current, _, _, both = calculate(x, CUTOFF)
            self.assertEqual(both - current, 6000000)
        x = cases["common-input"]
        self.assertEqual(calculate(x, CUTOFF), calculate(x, PREVIOUS))
        self.assertEqual(len(set(calculate(x, CUTOFF)[1:])), 4)

    def test_current_bounds(self):
        first = worked()["reversal"]
        second = worked()["common-input"]
        self.assertGreater(calculate(first, CUTOFF)[-1], first.new_uk)
        self.assertGreater(calculate(second, CUTOFF)[-1], Fraction(4, 5) * second.new_world)
        # The original formula need not even respect the new worldwide total.
        x = Costs(500, 300, 400, 100, 90)
        self.assertEqual(calculate(x, PREVIOUS)[-1], 180)
        self.assertEqual(calculate(x, CUTOFF)[-1], 90)

    def test_one_day(self):
        x = worked()["reversal"]
        self.assertEqual(calculate(x, date(2025, 11, 25)), (40000000, 18000000, 53000000, -22000000, 13000000))
        self.assertEqual(calculate(x, date(2025, 11, 26)), (40000000, 18000000, 64000000, -22000000, 24000000))

    def test_old_uk_can_be_larger(self):
        x = worked()["larger-uk"]
        self.assertEqual(calculate(x, CUTOFF)[-1] - calculate(x, PREVIOUS)[-1], -10000000)

    def test_hidden(self):
        x = worked()["hidden"]
        self.assertNotEqual(x.old_uk, x.old_europe)
        self.assertEqual(calculate(x, PREVIOUS), calculate(x, CUTOFF))
        self.assertEqual(calculate(x, CUTOFF)[1], calculate(x, CUTOFF)[-1])

    def test_unknown(self):
        x = worked()["company-b"]
        with self.assertRaisesRegex(ValueError, "old UK amount"):
            calculate(x, PREVIOUS)
        self.assertEqual(calculate(x, CUTOFF), (80000000, 60000000, 150000000, -20000000, 70000000))
        self.assertEqual(project(calculate(x, CUTOFF)[-1]), 23800000)

    def test_signed(self):
        base = calculate(worked()["negative"], PREVIOUS)[-1]
        self.assertEqual(base, -20000000)
        self.assertIsNone(project(base))
        self.assertEqual(project(0), 0)

    def test_subpenny(self):
        x = Costs(6, 5, 4, 5, 3)
        e, c, p, only4, both = calculate(x, CUTOFF)
        self.assertEqual((e, c, p, only4, both), (Fraction(24, 5), 3, 8, Fraction(-9, 5), Fraction(16, 5)))
        self.assertEqual(project(both), Fraction(136, 125))

    def test_zero_and_equality(self):
        self.assertEqual(calculate(Costs(0, 0, 0, 0, 0), CUTOFF), (0, 0, 0, 0, 0))
        for e, v in ((4, 5), (4, 3), (3, 4), (5, 4)):
            _, current, _, _, both = calculate(Costs(5, e, e, 5, v), CUTOFF)
            self.assertEqual(current, both)

    def test_bad_costs(self):
        for values in ((1, 2, 0, 1, 1), (1, 1, 2, 1, 1), (1, 1, 1, 1, 2), (0, -1, 0, 0, 0),
                       (1, 1, -1, 1, 1), (1, 1, True, 1, 1), (1, 1, 1, 1, 0.5)):
            with self.subTest(values=values), self.assertRaises(ValueError):
                Costs(*values)

    def test_grid(self):
        summary, requests, answers = report()
        self.assertEqual(summary["histories"], dict(small=1911, near=243, example=5, unknown=5, large=1))
        self.assertEqual(len(requests.splitlines()), 4330)
        self.assertEqual(len(answers.splitlines()), 4330)
