"""Test the comparisons separately from the capture digests."""
from copy import deepcopy
import json
import unittest
from unittest.mock import patch

import delivery as d


class Changes(unittest.TestCase):
    def setUp(self):
        self.items = d.inputs()

    def edit(self, name, label, before, after):
        root = deepcopy(self.items[name])
        clause = d.unique(root, label)
        targets = [e for e in clause.iter() if e.text and before in e.text]
        self.assertEqual(len(targets), 1, before)
        elem, = targets
        elem.text = elem.text.replace(before, after)
        self.items[name] = root

    def test_saved_document(self):
        self.assertEqual(d.serial(d.verify()), d.OUT.read_bytes())
        saved = json.loads(d.OUT.read_bytes())
        self.assertEqual(len(saved["catalogue"]), 56)
        self.assertEqual(len(set(row["source"] for row in saved["catalogue"])), 16)

    def test_missing_effect(self):
        tree = deepcopy(d.act(d.AREA, "changes.html"))
        table = tree.find(".//{*}tbody")
        table.remove(table[29])
        with patch.object(d, "act", return_value=tree), self.assertRaises(ValueError):
            d.change_table(self.items)

    def test_do_not_hide_a_change_in_status(self):
        tree = deepcopy(d.act(d.AREA, "changes.html"))
        cell = tree.find(".//{*}tbody")[0][7]
        cell.clear()
        cell.text = "Yes"
        with patch.object(d, "act", return_value=tree), self.assertRaises(ValueError):
            d.change_table(self.items)

    def test_separate_power_from_invalidity(self):
        ref = d.act(d.DELIVERY, "7.xml")
        r = d.unique(ref, "schedule-18-paragraph-83WA")
        numbered = deepcopy(r)
        new = deepcopy(numbered.find("{*}Pnumber"))
        new.clear()
        new.text = "1"
        numbered.insert(1, new)
        with self.assertRaises(ValueError):
            d.divisions(numbered)
        self.assertIn("invalidity", d.divisions(r)[-1])

    def test_parallel_numbering(self):
        self.edit("2023-813", "regulation-4-2-c", "83EA(1)", "83EA")
        with self.assertRaises(ValueError):
            d.trace_scope(self.items)

    def test_no_tacit_correction(self):
        self.edit("2024-320", "regulation-3-2-c", "83WA(1)", "83WA")
        with self.assertRaises(ValueError):
            d.trace_scope(self.items)

    def test_no_tacit_reversal(self):
        root = deepcopy(self.items["2024-320"])
        mark, = d.reg(root, "3-2-b").findall(".//{*}InlineAmendment")
        self.assertEqual((mark.text, mark.tail), ("“and”", " for “or;” and"))
        mark.text, mark.tail = "“or;”", " for “and” and"
        self.items["2024-320"] = root
        with self.assertRaises(ValueError):
            d.trace_scope(self.items)

    def test_identical_words_with_reversed_markup(self):
        root = deepcopy(self.items["2024-320"])
        clause, = d.reg(root, "3-2-b").findall(".//{*}Text")
        mark, = clause.findall("{*}InlineAmendment")
        original = d.text(clause)
        clause.text += "“and” for "
        mark.text, mark.tail = "“or;”", " and"
        self.assertEqual(d.text(clause), original)
        self.items["2024-320"] = root
        with self.assertRaises(ValueError):
            d.trace_scope(self.items)

    def test_later_direction_also_matters(self):
        self.edit("2024-950", "regulation-4-2-a", "omit “or”", "omit “and”")
        with self.assertRaises(ValueError):
            d.trace_scope(self.items)

    def test_lost_broad_coverage(self):
        self.edit("2003-282", "regulation-2-1-a-iv", "Schedule 18", "Schedule 19")
        with self.assertRaises(ValueError):
            d.trace_scope(self.items)

    def test_unmentioned_amending_instrument(self):
        compiled = d.previous_instruments(self.items)
        self.assertNotIn("813", compiled["2024-320"])
        self.edit("2024-320", "f00006", "2023/221", "2023/221 and 2023/813")
        with self.assertRaises(ValueError):
            d.previous_instruments(self.items)

    def test_creative_claim_added_before_final_exclusion(self):
        value = d.mandatory(self.items)
        self.assertEqual(len(value["following"]), 4)
        self.assertIn("1 April 2024", value["following"][2])
        self.assertIn("any other amendment", value["following"][3])
        self.assertIn(d.WA, value["items"][2])
        self.assertNotIn("83WA(1)", value["items"][2])
        self.assertIn("second to fourth", value["ending"])

    def test_wrong_sentence(self):
        self.edit("2024-320", "regulation-3-3-b", "third sentence", "fourth sentence")
        with self.assertRaises(ValueError):
            d.mandatory(self.items)

    def test_undue_extension_of_amendments(self):
        self.edit("2023-813", "regulation-4-3-d", "any other amendment", "any amendment")
        with self.assertRaises(ValueError):
            d.mandatory(self.items)

    def test_renumbered_item(self):
        self.edit("2024-950", "regulation-4-3-a", "83WA", "83WA(1)")
        with self.assertRaises(ValueError):
            d.mandatory(self.items)

    def test_changes_to_timing(self):
        self.edit("2025-172", "regulation-1", "11th March 2025", "21st March 2025")
        with self.assertRaises(ValueError):
            d.conditions(self.items)

    def test_cannot_apply_an_omitted_rule(self):
        self.edit("2025-172", "regulation-5-b", "(8) and (9)", "(9) and (10)")
        with self.assertRaises(ValueError):
            d.conditions(self.items)

    def test_no_automatic_compliance(self):
        self.edit("2025-172", "regulation-5-a", "reasonable attempt", "attempt")
        with self.assertRaises(ValueError):
            d.conditions(self.items)

    def test_latest_guidance_cannot_erase_earlier_condition(self):
        guidance = d.load()
        guidance["direct24"] = guidance["direct24"].replace(", and in accordance with the guidance for,", "")
        with self.assertRaises(ValueError):
            d.directions(guidance)

    def test_new_direction_still_mentions_2010(self):
        guidance = d.load()
        guidance["direct25"] = guidance["direct25"].replace("8 December 2010", "31 July 2025")
        with self.assertRaises(ValueError):
            d.directions(guidance)

    def test_page_quotation_count_and_punctuation(self):
        check = d.check_pages("mock", {2: ["83WA(1)"]})
        self.assertEqual(check("paragraph 83 W A (1)"), [2])
        for damaged in ["83WA", "83WA(1) 83WA(1)", "83WA(l)", "(1) 83WA"]:
            with self.subTest(damaged=damaged), self.assertRaises(ValueError):
                check(damaged)


if __name__ == "__main__":
    unittest.main()
