"""Exercise the date comparison and its controls without invoking Lean."""
from hashlib import sha256
from itertools import permutations
import json
import unittest

from dates import Dates, EXAMPLES, check_boundaries, evaluate, example, reference, row
from verify import CONTROLS, HERE, alternatives, change, claims, distinct, statements


class Readings(unittest.TestCase):
    def test_named_cases_by_hand(self):
        expected = {
            "offer-only": (None, None, None, None),
            "agreement-only": (3, 3, None, 3),
            "admitted": (3, 3, 7, 3),
            "reserved": (None, 3, 7, 3),
            "same-day": (None, 3, 3, 3),
            "payment-only": (None, None, 3, 3),
            "payment-delayed": (None, None, 7, 7),
            "payment-first": (7, 7, 3, 3),
            "later-note": (None, 3, 7, 3),
            "repeated-records": (None, 3, 7, 3),
        }
        self.assertEqual([entry[0] for entry in EXAMPLES], list(expected))
        for key, label, admission, events in EXAMPLES:
            with self.subTest(case=key):
                record = example(key, label, admission, events)
                self.assertEqual(tuple(record[k] for k in Dates._fields), expected[key])
                _, agreement, payment, judicial = expected[key]
                self.assertIs(record["agreement_shortcut"], agreement == judicial)
                self.assertIs(record["payment_shortcut"], payment == judicial)

    def test_admission_changes_only_one_row(self):
        for events in ([], [("payment", 2)], [("agreement", 1)], [("agreement", 3), ("payment", 2)]):
            yes = evaluate(True, events)
            no = evaluate(False, events)
            self.assertEqual(yes[1:], no[1:])
            self.assertIsNone(no.earlier)
            self.assertEqual(yes.earlier, yes.later)
            self.assertEqual(yes != no, any(k == "agreement" for k, _ in events))

    def test_no_agreement_and_no_admission(self):
        for p in (0, 10**40):
            self.assertEqual(evaluate(False, [("payment", p)]), (None, None, p, p))
        empty = evaluate(True, [])
        self.assertEqual(empty, (None,) * 4)
        self.assertEqual(check_boundaries(True, [], empty), (True, True))

    def test_the_note_is_not_the_agreement(self):
        note = [("payment", 7), ("note", 9)]
        self.assertEqual(evaluate(False, note), (None, None, 7, 7))
        self.assertEqual(evaluate(False, note + [("agreement", 3)]), (None, 3, 7, 3))

    def test_first_day_even_if_listed_last(self):
        events = [("payment", 4), ("agreement", 5), ("agreement", 0), ("payment", 4), ("offer", 0)]
        for sequence in permutations(events):
            self.assertEqual(evaluate(True, sequence), (0, 0, 4, 0))
        long_history = [("note", 1)] * 1000 + [("agreement", 2), ("payment", 2)] * 500
        self.assertEqual(evaluate(False, long_history), (None, 2, 2, 2))

    def test_malformed_input_and_conflicting_payment_days(self):
        for events in ([("payment", 2), ("payment", 3)], [("offer", -1)], [("note", "1")],
                       [("agreement", False)], [("payment", 1.0)], [("proposal", 1)]):
            with self.subTest(events=events), self.assertRaises(ValueError):
                evaluate(True, events)
        for value in (0, 1, None, "false"):
            with self.subTest(admission=value), self.assertRaises(ValueError):
                evaluate(value, [])

    def test_a_false_day_can_preserve_the_shortcuts(self):
        events = [("payment", 3), ("agreement", 7), ("agreement", 9)]
        for wrong in (8, 9, None):
            with self.subTest(day=wrong), self.assertRaisesRegex(ValueError, "witness"):
                check_boundaries(True, events, Dates(wrong, wrong, 3, 3))

    def test_swapped_days_preserve_only_the_judicial_date(self):
        before = [("agreement", 3), ("payment", 7)]
        after = [("agreement", 7), ("payment", 3)]
        a, b = (evaluate(True, events) for events in (before, after))
        self.assertEqual(a.judicial, b.judicial)
        self.assertTrue(all(x != y for x, y in zip(a[:3], b[:3], strict=True)))
        self.assertEqual(row("admitted", True, before, a), "admitted|true|a3,p7|3|3|7|3")
        self.assertEqual(row("admitted", True, after, b), "admitted|true|a7,p3|7|7|3|3")


class Record(unittest.TestCase):
    def test_bounded_trace_count_and_unique_inputs(self):
        examples, grid, trace = reference()
        # Three possible payment days plus the same nine non-payment symbols.
        # Histories with no payment appear in all three sets.
        expected = 2 * sum(3 * 10**n - 2 * 9**n for n in range(5))
        self.assertEqual(expected, 37142)
        self.assertEqual(grid["comparisons"], expected)
        self.assertEqual(grid["cases"], dict(agreement_alone=11652, agreement_first=5760,
                                             neither_event=3110, payment_alone=7476, payment_first=4176,
                                             same_first_day=4968))
        inputs = [s.split("|", 3)[:3] for s in trace.splitlines()[len(examples):]]
        self.assertEqual(len(inputs), expected)
        self.assertEqual(len({tuple(x) for x in inputs}), expected)
        record = json.loads((HERE / "results.json").read_text(encoding="utf-8"))
        self.assertEqual(record["examples"], examples)
        self.assertEqual(record["grid"], grid)
        self.assertEqual(record["proof"]["trace_sha256"], sha256(trace.encode()).hexdigest())

    def test_proof_inventory_and_controls(self):
        names = [c["name"].split(".")[-1] for c in claims()]
        self.assertEqual(len(names), 17)
        self.assertEqual(names, list(statements()))
        self.assertEqual(set(CONTROLS), {"premise", "swapped", "payment", "tie"})
        restricted, swapped, witnesses = alternatives()
        self.assertIn("(_accepted : admission = true)", restricted)
        self.assertIn('("admitted", true, [.agreement 7, .payment 3])', swapped)
        self.assertIn("byAgreement [.payment 3] = none", witnesses)
        self.assertIn("a < p", witnesses)
        self.assertEqual(witnesses.count("example : ¬"), 2)

    def test_refuse_ambiguous_or_inert_controls(self):
        for text, old, new in (("x", "y", "z"), ("xx", "x", "y"), ("x", "x", "x")):
            with self.subTest(text=text), self.assertRaises(ValueError):
                change(text, old, new)
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            distinct([("name", 1), ("name", 2)])


if __name__ == "__main__":
    unittest.main()
