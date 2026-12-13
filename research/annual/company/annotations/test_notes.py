"""Adversarial checks alter in-memory documents after the capture checks have passed."""
from copy import deepcopy
from fractions import Fraction
from unittest import TestCase
from unittest.mock import patch

import cap
import display
import documents
from documents import CTA, DAY, FA, ID, NEW, node
from trace_notes import (PG, affected_side, c_routes, compare_transitions, inventory, labelled,
                         notes, provisions)


class AnnotationTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = documents.documents()
        cls.ledger, _ = inventory(cls.original)

    def edit(self, key):
        return {**self.original, key: deepcopy(self.original[key])}

    def test_bad_digest(self):
        entry = documents.manifest_record("index/comment/3.xml", NEW + "/section/32/enacted/data.xml")
        entry["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "Changed response"):
            documents.body("index/comment/3.xml", entry)

    def test_bad_locator_even_with_valid_body(self):
        with self.assertRaisesRegex(ValueError, "Wrong request"):
            documents.xml("index/comment/5", FA + "/schedule/2/" + DAY)

    def test_duplicate_ids(self):
        d = self.edit("later")
        node(d["later"], "section-1179DJ-3-b").set("IdURI", ID + CTA + "/section/1179DJ/3/a")
        with self.assertRaisesRegex(ValueError, "Duplicate provision"):
            provisions(d["later"])

    def test_detached_marker(self):
        d = self.edit("later")
        marker = node(d["later"], "section-1179CA-1").find("./Pnumber/CommentaryRef")
        marker.set("Ref", "lost")
        with self.assertRaisesRegex(ValueError, "unanchored"):
            notes(d["later"])

    def test_move_marker_without_altering_count(self):
        d = self.edit("later")
        a = node(d["later"], "section-1179CA-1").find("Pnumber")
        b = node(d["later"], "section-1179CA-2").find("Pnumber")
        marker = a.find("CommentaryRef")
        a.remove(marker)
        b.append(marker)
        with self.assertRaisesRegex(ValueError, "Markers differ"):
            inventory(d)

    def test_two_operative_references(self):
        d = self.edit("later")
        note = labelled(d, self.ledger, NEW + "/section/32/2", "C")
        list(note.iter("CitationSubRef"))[-1].set("Operative", "true")
        with self.assertRaisesRegex(ValueError, "Operative reference"):
            notes(d["later"])

    def test_effect_date_is_not_instruction(self):
        d = self.edit("later")
        note = labelled(d, self.ledger, NEW + "/section/32/2", "C")
        _, instruction, effect = note.iter("CitationSubRef")
        del instruction.attrib["Operative"]
        effect.set("Operative", "true")
        with self.assertRaisesRegex(ValueError, "Source mismatch"):
            inventory(d)

    def test_source_from_wrong_act(self):
        d = self.edit("later")
        note = labelled(d, self.ledger, NEW + "/section/32/2", "C")
        next(note.iter("Citation")).set("URI", ID + CTA)
        with self.assertRaisesRegex(ValueError, "another instrument"):
            notes(d["later"])

    def test_fix_in_note_must_change_observation(self):
        d = self.edit("later")
        note = labelled(d, self.ledger, NEW + "/section/32/2", "C")
        target = next(note.iter("CitationSubRef"))
        target.tail = target.tail.replace("2009 c. 4", "2024 c. 3")
        with self.assertRaisesRegex(ValueError, "Unlinked parent"):
            c_routes(d, self.ledger)

    def test_wrong_schedule_in_governing_words(self):
        d = self.edit("s32")
        next(node(d["s32"], "section-32-1").iter("Citation")).text = "Schedule 1"
        with self.assertRaisesRegex(ValueError, "Act amended"):
            c_routes(d, self.ledger)

    def test_false_negative_in_competing_schedule(self):
        d = self.edit("other")
        node(d["other"], PG + "25").find("Pnumber").text = "24A"
        with self.assertRaisesRegex(ValueError, "Competing Schedule"):
            c_routes(d, self.ledger)

    def test_changed_nested_substitution(self):
        d = self.edit("s32")
        last = list(node(d["s32"], "section-32-2").iter("Text"))[-1]
        last.text = last.text.replace("not UK expenditure", "UK expenditure")
        with self.assertRaisesRegex(ValueError, "Paragraph or heading differs"):
            c_routes(d, self.ledger)

    def test_payment_date_is_not_opt_in_date(self):
        d = self.edit("s32")
        trigger = node(d["s32"], "section-32-4").find("P2para/Text")
        trigger.text = "Payments made on or after 26 November 2025."
        with self.assertRaisesRegex(ValueError, "Wrong period"):
            c_routes(d, self.ledger)

    def test_tied_leads(self):
        d = self.edit("lowfilm")
        role = node(d["lowfilm"], "regulation-3-3-b").find("P3para/Text")
        role.text = role.text.replace(" or equal to", "")
        with self.assertRaisesRegex(ValueError, "Lead role"):
            c_routes(d, self.ledger)

    def test_misdirected_scope(self):
        d = self.edit("act")
        heading = node(d["act"], "section-27-2")
        for bit in heading.iter():
            if bit.text:
                bit.text = bit.text.replace("1179DJ", "1179FC")
        with self.assertRaisesRegex(ValueError, "Amendment scope"):
            affected_side(d, self.ledger)

    def test_other_receiving_paragraph(self):
        d = self.edit("assent")
        item = next(node(d["assent"], "section-1179DJ-3-b").iter("Substitution"))
        item.text = "wrong"
        with self.assertRaisesRegex(ValueError, "Replacement words"):
            affected_side(d, self.ledger)

    def test_legislative_conflict_is_not_editorial_only(self):
        d = self.edit("current")
        item = node(d["current"], PG + "21-1-b-iii").find("P4para/Text")
        item.text = item.text.replace("Part 15", "Part 15B")
        with self.assertRaisesRegex(ValueError, "outside the insertion"):
            compare_transitions(d)

    def test_changed_table_cell(self):
        d = self.edit("current")
        next(node(d["current"], PG + "22").iter("{http://www.w3.org/1999/xhtml}td")).text = "changed"
        with self.assertRaisesRegex(ValueError, "outside the insertion"):
            compare_transitions(d)

    def test_404_record_is_not_a_redirect_to_success(self):
        start = "id/" + CTA + "/section/1179DJ/3/a/b"
        record = documents.manifest_record("index/clause/1.html", start)
        record["chain"][-1]["http"] = 200
        with patch.object(documents, "manifest_record", return_value=record):
            with self.assertRaisesRegex(ValueError, "Unexpected route"):
                documents.delivery("index/clause/1.html", start, start[3:], None, missing=True)

    def test_200_does_not_guarantee_fragment(self):
        note = labelled(self.original, self.ledger, "ukpga/2025/8/section/27/4")
        section = CTA + "/section/1179DJ"
        name, start = "index/clause/2.html", "id/" + section + "/3/a"
        html = documents.body(name, documents.manifest_record(name, start))
        html = html.replace(b'id="section-1179DJ-3-a"', b'id="not-the-target"')
        with patch.object(documents, "body", return_value=html):
            with self.assertRaisesRegex(ValueError, "fragment missing"):
                documents.delivery(name, start, section + "#section-1179DJ-3-a", note)

    def test_empty_address_and_no_anchor_differ(self):
        rows = display.original_links(self.original["tabled"])
        page = display.page(1, display.PART + "2025-03-20")
        page.links.pop(0)
        with self.assertRaisesRegex(ValueError, "Earlier links"):
            display.check_page(page, self.original["applicable"], rows, "2025-03-20")

    def test_wrong_address_with_same_label(self):
        rows = display.original_links(self.original["tabled"])
        page = display.page(8, display.SCHEDULE + "2025-03-20")
        page.links[0] = (page.links[0][0], page.links[1][1])
        with self.assertRaisesRegex(ValueError, "Link or order"):
            display.check_page(page, self.original["applicable"], rows, "2025-03-20", whole=True)

    def test_same_count_different_target(self):
        d = self.edit("applicable")
        n = next(node(d["applicable"], PG + "21-3").iter("InternalLink"))
        n.set("Ref", "p06842")
        with self.assertRaisesRegex(ValueError, "Part link sequence"):
            display.compare(d)


class ArithmeticTests(TestCase):
    def test_clipping(self):
        self.assertEqual(cap.compare(100, 100, 90, 75, 80), ((155, 170), (155, 160)))
        self.assertEqual(cap.compare(100, 100, 90, 80, 90), ((170, 180), (160, 160)))
        self.assertEqual(cap.compare(1, 0, 1, 0, 0), ((0, 1), (0, Fraction(4, 5))))

    def test_tests_are_distinct(self):
        self.assertEqual(cap.compare(100, 100, 60, 90, 60), ((150, 120), (150, 120)))

    def test_invalid_amounts(self):
        for args in ((0, 0, 1, 0, 0), (1, 1, 1, 2, 1), (1, 1, 1, 1, 2),
                     (1, 1, 1, -1, 1), (1, 1, True, 0, 0), (0, 1, 0, 0, 0.5)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                cap.compare(*args)
