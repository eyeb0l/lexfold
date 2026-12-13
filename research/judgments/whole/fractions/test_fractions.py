"""Concrete boundary cases for the synthetic enumeration."""
from fractions import Fraction
from itertools import permutations
import unittest

from crosscheck import choices, report, trial


class Fractions(unittest.TestCase):
    def test_no_positive_possible(self):
        for digits in ((), (0, 1, 2)):
            with self.subTest(digits=digits):
                self.assertEqual(list(choices(digits)), [(0, 0, 0)])
                self.assertEqual(trial(digits)[0].split(" | ")[1:], ["0,0,0,0 -"] * 3)

    def test_only_unresolved_hits(self):
        cells = trial((8, 8))[0].split(" | ")
        self.assertEqual(cells[1:], ["0,0,2,0 2/2 2/2"] * 2 + ["0,0,0,2 0/2 0/2"])

    def test_only_unresolved_misses(self):
        self.assertEqual(trial((6, 6))[0].split(" | ")[1:], ["0,0,0,2 0/2 0/2"] * 3)

    def test_empty_choice_excluded_from_shares(self):
        points = {(0, 0), (1, 0), (0, 1), (1, 1)}
        self.assertEqual(report(points), ("0,0,1,1 0/1 1/1", (Fraction(0), Fraction(1))))

    def test_equal_rows_are_independent(self):
        self.assertEqual(list(choices((7, 7))), [(0, 0, 0), (0, 1, 1), (0, 1, 1), (0, 2, 2)])
        with self.assertRaisesRegex(ValueError, "rectangle"):
            report({(0, 0), (2, 0)})

    def test_same_assignment_for_both_searches(self):
        for digits in permutations((5, 4, 6)):
            with self.subTest(digits=digits):
                self.assertEqual(trial(digits)[0].split(" | ")[1:],
                                 ["1,1,0,1 1/3 1/2",
                                  "2,0,0,1 2/3 2/2", "1,1,0,1 1/3 1/2"])
                pairs = {(Fraction(a, n), Fraction(b, n)) for a, b, n in choices(digits)}
                self.assertEqual(pairs, {(Fraction(1, 2), Fraction(1)), (Fraction(1, 3), Fraction(2, 3))})
                self.assertEqual({b - a for a, b in pairs}, {Fraction(1, 3), Fraction(1, 2)})

    def test_positive_may_be_opened_only_by_wider_search(self):
        self.assertEqual(trial((4,))[0], "4 | 0,1,0,0 0/1 0/1 | 1,0,0,0 1/1 1/1 | 1,0,0,0 1/1 1/1")


if __name__ == "__main__":
    unittest.main()
