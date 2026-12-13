"""Independent optimisation and adverse cases for agreement with the two print readings."""
from collections import Counter, defaultdict
from copy import deepcopy
from unittest import TestCase, main
from unittest.mock import patch

import crosscheck
import ledger
import verify


def optimal(rows, paragraph):
    # For every possible number of referrals, minimise mistakes by choosing
    # one of the three answers for each distinct input. No pairing assumption.
    groups = defaultdict(Counter)
    for row in rows.values():
        fields = ledger.COLUMNS + (("paragraph",) if paragraph else ())
        key = tuple(ledger.feature(row, field) for field in fields)
        groups[key][row["agreement"]] += 1
    costs = {0: 0}
    for counts in groups.values():
        choices = [(0, counts[True]), (0, counts[False]), (sum(counts.values()), 0)]
        updated = {}
        for previous, mistakes in costs.items():
            for referred, extra in choices:
                i = previous + referred
                updated[i] = min(updated.get(i, len(rows)), mistakes + extra)
        costs = updated
    return costs


class Model(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = ledger.extract()
        cls.cells, cls.pairs = ledger.partition(cls.rows)

    def test_optima_for_every_review_budget(self):
        for paragraph, bound in ((False, 37), (True, 31)):
            costs = optimal(self.rows, paragraph)
            for k in range(141):
                best = min(m for r, m in costs.items() if r <= k)
                self.assertEqual(best, max(0, bound - k // 2))

    def test_independent_xml_and_pairs(self):
        crosscheck.check(self.rows, self.pairs)
        self.assertEqual(Counter(p["act"] for p in self.pairs if p["same_paragraph"]),
                         {"asp/2025/15": 26, "ukpga/2025/22": 1, "ukpga/2025/26": 4})

    def test_universal_credit(self):
        a, b = (self.rows[c] for c in ("600eaff7", "329550f8"))
        self.assertEqual([a[k] for k in (*ledger.COLUMNS, "paragraph")],
                         [b[k] for k in (*ledger.COLUMNS, "paragraph")])
        self.assertEqual((a["source_block"], b["source_block"], a["target_block"]), (9, 18, 9))
        self.assertEqual((a["agreement"], b["agreement"]), (True, False))

    def test_four_adverse_crossings(self):
        outside = [r for r in self.rows.values() if r["reading"] == "outside"]
        self.assertEqual(len(outside), 4)
        for r in outside:
            self.assertNotEqual(r["source_block"], r["target_block"])
            self.assertTrue(r["agreement"])

    def test_local_redirection_keeps_the_wrong_path_for_five_readings(self):
        paths = Counter((tuple(n for _, n in r["target_path"]), tuple(n for _, n in r["read_path"]))
                        for r in self.rows.values() if "read_path" in r)
        self.assertEqual(paths, {(("4", "3"), ("6", "3")): 3, (("4", "2"), ("6", "2")): 1,
                                 (("3", "2"), ("4", "2")): 1})

    def test_permutation_keeps_the_lean_table(self):
        rows = dict(reversed(list(self.rows.items())))
        self.assertEqual(ledger.encode(rows, ledger.partition(rows)[0]), ledger.encode(self.rows, self.cells))

    def test_three_way_collision_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "opposing pair"):
            ledger.partition(dict(self.rows, ffffffff=self.rows["329550f8"]))

    def test_changed_feature_or_reversed_pair_fails(self):
        damaged = deepcopy(self.rows)
        damaged["329550f8"]["local_words"] += "!"
        reversed_pair = [dict(p, agree=p["disagree"], disagree=p["agree"]) for p in self.pairs]
        observed = {c: {k: v for k, v in r.items() if k != "read_path"} for c, r in self.rows.items()}
        with patch.object(crosscheck, "rebuild", return_value=observed):
            with self.assertRaisesRegex(ValueError, "local_words"):
                crosscheck.check(damaged, self.pairs)
            with self.assertRaisesRegex(ValueError, "identities"):
                crosscheck.check(self.rows, reversed_pair)

    def test_changed_table_fails(self):
        original, _ = ledger.encode(self.rows, self.cells)
        with self.assertRaisesRegex(ValueError, "Lean observations"):
            verify.claims(original.replace("0x329550f8", "0x329550f9"))


if __name__ == "__main__":
    main()
