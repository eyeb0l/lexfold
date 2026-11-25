"""Finite conformance checks for DR-CON-01 and DR-INF-01. Standard library only.

Calendar days are integers. In the EIR model a day input counts working days
elapsed after the relevant event under the applicable calendar. An observer
supplies disputed facts, promptness and the substantive decision.
"""
from dataclasses import dataclass
from itertools import product
import unittest


def source_rejection_limit(original_limit, request, receipt):
    """Original s 22(6)-(8). Enumerate each calendar day that does not run."""
    if receipt is None:
        return None  # No event to end the waiting period.
    waiting_days = list(range(request, receipt + 1))
    clock_candidate = original_limit
    for _day in waiting_days:
        clock_candidate += 1
    return max(receipt + 7, clock_candidate)


def draft_rejection_limit(original_limit, request, receipt):
    """Draft. Compute the two ends using the inclusive interval length."""
    if receipt is None and 1 <= request <= original_limit:
        return None
    if not 1 <= request <= original_limit or receipt is None or receipt < request:
        raise ValueError("Model requires one completed episode starting within a running period.")
    extended = original_limit + (receipt - request + 1)
    minimum = receipt + 7
    return extended if extended > minimum else minimum


@dataclass(frozen=True)
class Review:
    written: bool
    application_day: int
    notification_day: int
    possible_sooner: bool
    evidence_considered: bool
    charged: bool
    failure_found: bool
    # In the order finding, corrective action, corrective period.
    notice_contents: tuple


def source_review(case):
    """Requirements of old regulation 11, returning failed requirements."""
    if not case.written or case.application_day > 40:
        return {'representations outside prescribed form or deadline'}
    errors = set()
    if case.charged or not case.evidence_considered:
        errors.add('reconsideration')
    if case.notification_day > 40 or case.possible_sooner:
        errors.add('time to notify')
    if case.failure_found and not all(case.notice_contents):
        errors.add('remedial notice')
    return errors


def draft_review(case):
    """Apply the two rows of new (2), then review and notice obligations."""
    if not (case.written and case.application_day <= 40):
        return {'representations outside prescribed form or deadline'}
    rules = [
        ('time to notify', case.notification_day <= 40 and not case.possible_sooner),
        ('reconsideration', case.evidence_considered and not case.charged),
        ('remedial notice', not case.failure_found or all(case.notice_contents)),
    ]
    return {label for label, satisfied in rules if not satisfied}


def money_cases():
    for original in range(1, 31):
        for request in range(1, original + 1):
            for elapsed in range(61):
                yield original, request, request + elapsed


def review_cases():
    flags = (False, True)
    for inputs in product(flags, (0, 39, 40, 41), (0, 19, 20, 39, 40, 41), flags,
                          flags, flags, flags, tuple(product(flags, repeat=3))):
        yield Review(*inputs)


class RefactorChecks(unittest.TestCase):
    def test_complete_repair_examples(self):
        # Day 1 is 1 March and day 32 is 1 April.
        for args, expected in [((31, 4, 6), 34), ((31, 30, 33), 40),
                               ((31, 25, 25), 32), ((6, 5, 6), 13)]:
            self.assertEqual(source_rejection_limit(*args), expected)
            self.assertEqual(draft_rejection_limit(*args), expected)

    def test_repair_grid(self):
        for args in money_cases():
            self.assertEqual(source_rejection_limit(*args), draft_rejection_limit(*args), args)

    def test_repair_alternatives_are_detectable(self):
        expected = draft_rejection_limit(31, 4, 6)
        self.assertNotEqual(expected, 6 + 7)  # give only the minimum
        self.assertNotEqual(expected, max(6 + 7, 31 + (6 - 4)))  # omit one endpoint

    def test_open_wait_has_no_receipt_based_deadline(self):
        self.assertIsNone(source_rejection_limit(30, 5, None))
        self.assertIsNone(draft_rejection_limit(30, 5, None))

    def test_excluded_repair_histories(self):
        for args in [(30, 31, 35), (30, 10, 9), (30, 0, 12)]:
            with self.assertRaises(ValueError):
                draft_rejection_limit(*args)

    def test_review_grid(self):
        for case in review_cases():
            self.assertEqual(source_review(case), draft_review(case), case)

    def test_corrective_period_and_promptness(self):
        c = Review(True, 40, 40, True, True, False, True, (True, True, False))
        self.assertEqual(draft_review(c), {'remedial notice', 'time to notify'})

    def test_original_decision_merits_do_not_cure_lateness(self):
        c = Review(True, 5, 41, False, True, False, False, (False, False, False))
        self.assertEqual(draft_review(c), {'time to notify'})


if __name__ == '__main__':
    print(f'{sum(1 for _ in money_cases()):,} completed repair timelines')
    print(f'{sum(1 for _ in review_cases()):,} EIR review combinations')
    unittest.main()
