"""Challenges to the model and source selection, including all 1,296 example states."""
from copy import deepcopy
from itertools import product
import unittest

if __package__:
    from .counts import assess, invitation, default_interval
    from . import law
else:
    from counts import assess, invitation, default_interval
    import law


class Counts(unittest.TestCase):
    def test_two_qualifying(self):
        for other in ([], [{}]):
            one = assess([{"A": True}, {"B": True, "C": False}] + other)
            self.assertEqual((one["premises"], one["people"], one["represented"], one["membership"]),
                             (True, 2, 1, False))
            both = assess([{"A": True}, {"B": True, "C": True}] + other)
            self.assertTrue(both["membership"])
            self.assertEqual((both["people"], both["represented"]), (3, 2))
        insufficient = assess([{"A": True}, {"A": True}, {}, {}])
        self.assertTrue(insufficient["membership"])
        self.assertFalse(insufficient["premises"])

    def test_legal_examples(self):
        cases = law.examples()
        for n, row in enumerate(cases["banff_completions"]):
            self.assertEqual((row["premises"], row["membership"], row["people"], row["repeats"]),
                             (n >= 2, True, 2, 2))
        rich = cases["upper_richmond_road"]
        self.assertEqual((rich["qualifying"], rich["represented"], rich["partial"], rich["people"]),
                         (14, 6, 4, 10))
        self.assertFalse(rich["membership"])

    def test_offsets(self):
        counts = assess([{"A": True}, {"A": True}, {"B": True, "C": False}])
        self.assertEqual(counts["repeats"], counts["partial"])
        self.assertEqual(counts["people"], counts["represented"])
        same = assess([{"A": True, "B": True}, {"A": True, "B": True}])
        self.assertEqual((same["people"], same["additional"], same["repeats"], same["represented"]),
                         (2, 2, 2, 2))
        one_complete = assess([{"A": True}, {"A": False, "B": True, "C": True}])
        self.assertEqual((one_complete["represented"], one_complete["additional"], one_complete["partial"]),
                         (1, 1, 1))
        self.assertFalse(one_complete["membership"])

    def test_unknown_facts_are_not_false(self):
        for invalid in ([], None, [None], [set()], [{"": True}], [{" A": True}], [{"A": 1}], [{"A": None}]):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                assess(invalid)
        with self.assertRaises(TypeError):
            invitation(member=None, agreed=False, days=16)

    def test_separate_clocks(self):
        for days in range(31):
            self.assertEqual(invitation(member=False, agreed=False, days=days),
                             "late" if days < 14 else "in time")
            self.assertEqual(default_interval(days), days >= 15)
        self.assertEqual(invitation(member=False, agreed=False, days=None), "omitted")
        for days in (-1, 0.5, "13", True):
            with self.assertRaises(ValueError):
                invitation(member=False, agreed=False, days=days)
            with self.assertRaises(ValueError):
                default_interval(days)

    def test_all_five_flat_choices(self):
        exercise = law.exercise()
        self.assertEqual(len(exercise["cases"]), 16)
        expected = [(True, True, None, "member"), (False, True, None, "agreed"),
                    (False, False, 14, "in time"), (False, False, 13, "late"),
                    (False, False, None, "omitted"), (None, True, None, "uncertain")]
        self.assertEqual([tuple(row[k] for k in ("member", "agreed", "days", "outcome"))
                          for row in exercise["options"]], expected)
        for choices in product(range(5), repeat=4):
            key = "".join("1" if c == 0 else "0" for c in choices)
            result = exercise["cases"][key]
            a, b, c, d = (i == 0 for i in choices)
            self.assertEqual(result["credit"], [a, a, b and c, d, False])
            self.assertEqual(result["people"], choices.count(0))
            self.assertEqual(result["represented"], 2 * a + (b and c) + d)
            self.assertEqual(result["membership"], a and (b and c or d))
            self.assertEqual(result["partial"], b != c)


    def test_missing_membership_is_not_a_refusal(self):
        states = law.exercise()["unresolved"]
        self.assertEqual(len(states), 3**4-2**4)
        self.assertEqual(states["?000"]["counts"], [0, 2])
        self.assertIs(states["?000"]["membership"], False)
        self.assertEqual(states["?111"]["counts"], [2, 4])
        self.assertEqual(states["?111"]["pass_if"], ["A"])
        self.assertEqual(states["11?0"]["pass_if"], ["C"])
        self.assertIs(states["11?1"]["membership"], True)
        self.assertEqual(states["????"]["pass_if"], ["AD", "ABC"])
        self.assertEqual(states["????"]["fail_if"], ["A", "BD", "CD"])

    def test_every_partial_completion_and_shortest_check(self):
        # Direct truth table, independent of the program's search for minimal sets.
        data = law.exercise()
        for choices in product(range(6), repeat=4):
            if 5 not in choices:
                continue
            key = "".join("?" if c == 5 else "1" if c == 0 else "0" for c in choices)
            result = data["unresolved"][key]
            answers = {}
            for facts in product(*[(True, False) if c == 5 else (c == 0,) for c in choices]):
                a, b, c, d = facts
                answers[facts] = [a, a, b and c, d, False]
            self.assertEqual(result["counts"], sorted(set(map(sum, answers.values()))))
            for i, credit in enumerate(result["credit"]):
                observed = {v[i] for v in answers.values()}
                self.assertEqual(observed, {True, False} if credit is None else {credit})
            for facts, credits in answers.items():
                enough = sum(credits) >= 3
                if result["membership"] is not None:
                    self.assertEqual(enough, result["membership"])
                    self.assertFalse(result["pass_if"] or result["fail_if"])
                    continue
                for side, required in (("pass_if", True), ("fail_if", False)):
                    matches = [g for g in result[side] if all(facts["ABCD".index(p)] == required for p in g)]
                    self.assertEqual(bool(matches), enough == required)
            for side, required in (("pass_if", True), ("fail_if", False)):
                for group in result[side]:
                    for leave in group:
                        others = ["ABCD".index(p) for p in group if p != leave]
                        self.assertTrue(any((sum(out) >= 3) != required for fs, out in answers.items()
                                            if all(fs[i] == required for i in others)))


class Sources(unittest.TestCase):
    def setUp(self):
        self.directory = law.HERE / "evidence"
        self.manifest = law.load(self.directory / "manifest.json")

    def test_duplicate_subsection(self):
        key = law.COMPANY + "112/" + law.CLAIM
        root = law.read_law(self.directory, key, self.manifest[key])
        with self.assertRaisesRegex(ValueError, "repeated identifier"):
            law.element(root, "section-112-1")
        rows = law.membership(root)
        self.assertIn("subscribers", rows["1"])
        self.assertIn("register of members", rows["2"])
        self.assertIn("election", rows["3"])
        second = root.findall('.//*[@id="section-112-1"]')[1]
        second.find(law.NS + "Pnumber").text = "1"
        with self.assertRaisesRegex(ValueError, "numbering"):
            law.membership(root)

    def test_wrong_version(self):
        key = law.CHAPTER + law.CLAIM
        row = self.manifest[key]
        later = law.CHAPTER + "2023-08-01"
        with self.assertRaisesRegex(ValueError, "Wrong resource"):
            law.read_law(self.directory, later, dict(row, url=self.manifest[later]["url"]))
        with self.assertRaisesRegex(ValueError, "receipt"):
            law.read_law(self.directory, key, dict(row, sha256="0" * 64))

    def test_transfer_date(self):
        record = law.legislation()
        self.assertEqual(record["change"]["day"], "2025-03-03")
        self.assertIn("county court", record["change"]["before"])
        self.assertIn("appropriate tribunal", record["change"]["after"])
        self.assertIn("more than 14 days", record["sections"]["107-2"])
        self.assertIn("at least 14 days", record["sections"]["79-2"])

    def test_document_locations(self):
        docs = law.load(law.HERE / "documents.json")
        wrong = deepcopy(docs)
        wrong["banff"]["starts"]["12"] = wrong["banff"]["pages"] + 1
        with self.assertRaisesRegex(ValueError, "Record"):
            law.check_documents(wrong)
        docs["avon"]["starts"]["9"] += 1
        with self.assertRaisesRegex(ValueError, "Edition"):
            law.check_documents(docs)


if __name__ == "__main__":
    unittest.main()
