"""Change one item in memory to test what the source checks distinguish."""
from copy import deepcopy
from unittest import TestCase, main

import verify


class Withdrawal(TestCase):
    def setUp(self):
        self.pins = verify.load_json(verify.HERE / "pins.json")
        self.act = verify.xml(verify.ANNUAL / "evidence", self.pins["enacted"])

    def test_same_words_in_a_different_section(self):
        first = verify.identified(self.act, "p10257")
        other = verify.identified(self.act, "p10708")
        self.assertEqual(verify.words(first), verify.words(other))
        mark = self.act.find('.//{*}InternalLink[@Ref="p10257"]')
        mark.set("Ref", "p10708")
        with self.assertRaisesRegex(ValueError, "Wrong reference in 16ZA"):
            verify.insertions(self.act, self.pins)

    def test_ambiguous_target(self):
        self.act.append(deepcopy(verify.identified(self.act, "p10257")))
        with self.assertRaisesRegex(ValueError, "Expected one element for p10257"):
            verify.insertions(self.act, self.pins)

    def test_different_actor_at_the_right_address(self):
        text = verify.identified(self.act, "p10708").find(".//{*}Text")
        text.text = text.text.replace("A supporter", "P")
        with self.assertRaisesRegex(ValueError, "17ZA"):
            verify.insertions(self.act, self.pins)

    def test_unlinked_words_are_separate(self):
        pin = self.pins["separate_question"]
        node = verify.identified(self.act, "schedule-3-paragraph-2-7-f")
        mark = node.find('.//{*}InternalLink[@Ref="p10712"]')
        mark.tail = mark.tail.replace("subsection (3) of that fact", "subsection (2) of that fact")
        blocks = verify.insertions(self.act, self.pins)
        base = verify.xml(verify.HERE / "evidence", "asp/2003/7/part/2/2026-12-01")
        with self.assertRaisesRegex(ValueError, "final unlinked reference"):
            verify.separate_question(self.act, blocks, base, pin)


if __name__ == "__main__":
    main()
