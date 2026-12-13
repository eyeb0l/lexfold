"""Challenge the two pairs, controls, wider domain and exact penny scale."""
from unittest import TestCase

from compare import Costs, LARGE_UNIT, VIEWS, evaluate, group, histories, inspect, key, worked


class InputTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = worked()
        cls.scaled = list(histories([10], LARGE_UNIT))

    def limits(self, name, view):
        rows = group(self.scaled, view)[key(self.cases[name], view)]
        low, high = inspect(rows, LARGE_UNIT)[2:]
        return low, high

    def test_two_pairs(self):
        a, b, c = [self.cases[k] for k in ("at-limit", "more-europe", "shifted-uk")]
        for narrow in (False, True):
            for x, view in ((a, (False, True, narrow)), (c, (True, False, narrow))):
                self.assertEqual(key(x, view), key(b, view))
                self.assertEqual((x.original, b.original), (200000000, 200000000))
                self.assertEqual((x.revised, b.revised), (300000000, 350000000))
                self.assertNotEqual(key(x, (True, True, narrow)), key(b, (True, True, narrow)))
        self.assertEqual(a.mixed, c.mixed)

    def test_old_allocations(self):
        # Thousand pounds in both, European only, UK only and neither.
        for name, cells in (("at-limit", (600, 200, 0, 200)), ("more-europe", (600, 300, 0, 100)),
                            ("shifted-uk", (700, 200, 0, 100)), ("larger-uk", (700, 0, 200, 100))):
            x = self.cases[name].x
            self.assertEqual(sum(cells)*100000, x.old_world)
            self.assertEqual((cells[0]+cells[1])*100000, x.old_europe)
            self.assertEqual((cells[0]+cells[2])*100000, x.old_uk)

    def test_exact_endpoints(self):
        for r, v, breadth, narrow in ((0, 0, (200, 800), (400, 800)), (0, 1, (600, 800), (600, 800)),
                                     (1, 0, (300, 800), (400, 800)), (1, 1, (700, 700), (700, 700))):
            for constrained, pair in enumerate((breadth, narrow)):
                self.assertEqual(self.limits("more-europe", (r, v, constrained)), tuple(k*500000 for k in pair))

    def test_cap_and_equality(self):
        a, b = self.cases["cap-met"], self.cases["cap-exceeded"]
        self.assertLess(a.x.old_europe, b.x.old_europe)
        self.assertEqual(key(a, (False, True, True)), key(b, (False, True, True)))
        self.assertEqual(self.limits("cap-met", (False, True, False)), (400000000, 400000000))

    def test_below_cap(self):
        for narrow in (False, True):
            self.assertEqual(self.limits("below-limit", (False, True, narrow)), (300000000, 300000000))

    def test_old_can_match_or_miss(self):
        match, x, high = self.cases["old-answer"], self.cases["more-europe"], self.cases["larger-uk"]
        self.assertEqual(key(match, (True, False, True)), key(x, (True, False, True)))
        self.assertEqual(match.revised, x.original)
        self.assertLess(x.original, self.limits("more-europe", (False, True, True))[0])
        self.assertGreater(high.original, self.limits("larger-uk", (False, True, False))[1])
        with self.assertRaisesRegex(ValueError, "exceeds"):
            key(high, (False, True, True))

    def test_fractional_caps(self):
        # At 4.8p the smallest whole-penny R is 5p. Step 3 caps at 6.4p.
        rows = [evaluate(Costs(6, r, 0, 2, 1)) for r in (5, 6)]
        self.assertEqual(inspect(rows, 1), (6, 7, 6, 8))
        self.assertEqual({r.revised for r in rows}, {6, 8})
        self.assertEqual(rows[0].original, -19)

    def test_zero(self):
        row = evaluate(Costs(0, 0, 0, 0, 0))
        for view in VIEWS:
            self.assertEqual(inspect(group([row], view)[key(row, view)], 1), (0, 0, 0, 0))
