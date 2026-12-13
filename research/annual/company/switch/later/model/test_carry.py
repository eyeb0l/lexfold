"""Small examples with directly specified outcomes in fifths of a penny."""
from itertools import product
import unittest

from ledger import calculate, worked


class Claims(unittest.TestCase):
    def test_first_and_later_claims(self):
        costs = [(100, 90), (100, 60), (100, 95)]
        self.assertEqual(calculate(costs, [True, True]), (400, 1200, 800, 800, 800, 0, 750, 450, 25, 775))
        self.assertEqual(calculate(costs, [False, True]), (400, 1200, 800, 1200, 450, 350, 750, 450, 25, 775))

    def test_earlier_figures(self):
        self.assertEqual([name for name, *_ in worked()], ["earlier"]*6 + ["extension"]*2)

    def test_first_claim_can_be_last(self):
        self.assertEqual(calculate([(100, 90), (100, 60)], [True]), (400, 750, 350, 350, 350, 0))
        costs = [(100, 90), (100, 60), (100, 95), (100, 70), (100, 65)]
        for flags in product((False, True), repeat=3):
            row = calculate(costs, (*flags, True))
            self.assertEqual(row[:4], (400, 1900, 1500, 1500 if flags[0] else 1900))
            self.assertEqual(row[5], sum(d for d, claim in zip([350, 450, 375], flags) if not claim))

    def test_flat_unclaimed_step(self):
        self.assertEqual(calculate([(10, 5), (1, 0), (5, 4)], [False, True])[:6], (25, 45, 20, 45, 20, 0))

    def test_zero_offset_does_not_imply_zero_loss(self):
        row = calculate([(100, 0), (100, 100), (100, 100)], [False, True])
        self.assertEqual(row[2:4], (1000, 1000))
        self.assertEqual(row[-1], 800)

    def test_old_limit_attained_at_either_end(self):
        for costs, loss in [([(100, 95), (100, 90), (100, 95)], 80),
                            ([(100, 95), (100, 75), (100, 70)], 95),
                            ([(100, 50), (100, 95), (100, 95)], 80),
                            ([(100, 80), (100, 80), (100, 80)], 80)]:
            row = calculate(costs, [True, True])
            self.assertEqual(row[7] - row[8], 5*loss)

    def test_fractional_cap_and_signed_restart(self):
        self.assertEqual(calculate([(1, 1)]*3, [False, True]), (4, 12, 8, 12, 4, 4, 8, 4, 0, 8))
        self.assertEqual(calculate([(100, 80), (100, 80), (10, 10)], [True, True])[7:9], (40, -360))

    def test_invalid_history(self):
        for costs, flags in [([], []), ([(1, 1)], []), ([(0, 1), (1, 1)], [True]),
                             ([(10, 1), (2, -1)], [True]), ([(0, 0), (1, 1)], [False]),
                             ([(1, 0), (True, 1)], [True]), ([(1, 0), (2, 1)], [1]),
                             ([(1, 0), (2.0, 1)], [True]), ([(1, 1)]*3, [True])]:
            with self.subTest(costs=costs, flags=flags), self.assertRaises(ValueError):
                calculate(costs, flags)


if __name__ == "__main__":
    unittest.main()
