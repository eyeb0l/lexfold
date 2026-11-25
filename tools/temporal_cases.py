"""Test two paragraph-scoped historic selectors. Outputs never determine entitlement or sentence."""

from datetime import date, timedelta
from itertools import product
import unittest

APRIL = date(2024, 4, 4)
CODE = date(2020, 12, 1)


def select_hc590(
    block, application, certificate=None, linked_qualifying_application=False
):
    """The certificate, if present, was used in this qualifying main application.
    The linked flag is stipulated after fact-finding about the partner/dependent child.
    """
    if block == "application-date block":
        return application < APRIL
    if block == "certificate block":
        return (
            certificate is not None and certificate < APRIL
        ) or linked_qualifying_application
    raise ValueError("Unmodelled HC 590 implementation block")


def original_corresponding_law(conviction, later_dealing, deemed_just_convicted):
    """Section 2(2) continues corresponding law at later dealings for old convictions.
    Section 2(3) prevents treating a later deeming requirement as a switch.
    """
    if later_dealing < CODE:
        raise ValueError("Model covers only dealings on or after commencement")
    old = conviction < CODE
    if old and deemed_just_convicted:
        return True
    return old


def redraft_corresponding_law(conviction, later_dealing):
    if later_dealing < CODE:
        raise ValueError("Model covers only dealings on or after commencement")
    return conviction < CODE


class BoundaryTests(unittest.TestCase):
    def test_two_implementation_blocks(self):
        late = date(2024, 4, 5)
        cases = [
            ("certificate block", late, date(2024, 4, 3), False, True),
            ("certificate block", late, APRIL, False, False),
            ("certificate block", late, None, True, True),
            ("certificate block", late, None, False, False),
            ("application-date block", late, date(2024, 4, 3), False, False),
            ("application-date block", date(2024, 4, 3), None, False, True),
            ("application-date block", APRIL, None, False, False),
        ]
        for block, application, certificate, linked, expected in cases:
            self.assertEqual(
                select_hc590(block, application, certificate, linked), expected
            )

    def test_conviction_boundary_and_later_hearing(self):
        hearing = CODE + timedelta(days=4)
        for conviction, fiction in product(
            [CODE - timedelta(days=1), CODE, CODE + timedelta(days=1)], [True, False]
        ):
            original = original_corresponding_law(conviction, hearing, fiction)
            self.assertEqual(original, redraft_corresponding_law(conviction, hearing))
        self.assertTrue(original_corresponding_law(date(2020, 11, 30), hearing, True))
        self.assertFalse(redraft_corresponding_law(date(2020, 12, 1), hearing))
        with self.assertRaises(ValueError):
            redraft_corresponding_law(date(2020, 11, 29), date(2020, 11, 30))


if __name__ == "__main__":
    unittest.main()
