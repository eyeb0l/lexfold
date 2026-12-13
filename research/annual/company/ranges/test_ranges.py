"""Negative and boundary tests for the instruction study."""
from collections import Counter
from copy import deepcopy
import json
import unittest
from unittest.mock import patch

import controls
import crosscheck
from addressees import identify
from destinations import Edition, marked, matches_section
from encode import encode
from proof import inventory
from scan import DIRECTION, containment, scan, select
from sources import ET, LEG, OUT, SITE, documents, read, readings, single
import verify


class Boundaries(unittest.TestCase):
    def test_every_connector_on_small_lists(self):
        labels = [str(i) for i in range(1, 26)]
        for lo in range(2, 26):
            for hi in range(lo, 26):
                for join in (["one"] if lo == hi else ["and", "to"]):
                    kept = select(0, labels, join, lo, hi)
                    expected = [n - 1 for n in range(1, 26)
                                if (n in (lo, hi) or join == "to" and lo < n < hi)]
                    self.assertEqual(kept, expected)

    def test_changed_numbering_must_be_read_again(self):
        for values in ("1 2 4", "1 2 2 3 4", "1 2 3A 3 4", "1 2 4 3", "1 2 3 4 2", "1"):
            for connector in ("and", "to"):
                with self.subTest(labels=values, connector=connector), self.assertRaises(ValueError):
                    select(0, values.split(), connector, 2, 4)

    def test_non_later_or_ill_formed(self):
        for row in [(1, "to", 2, 4), (0, "one", 2, 4), (0, "and", 2, 2),
                    (0, "to", 3, 2), (0, "or", 2, 4), (0, "and", 0, 4)]:
            with self.subTest(row=row), self.assertRaises(ValueError):
                select(row[0], list("1234"), *row[1:])

    def test_competing_rules_even_with_containment(self):
        a = dict(host="x", edition="e", members=["x2", "x3", "x4"], source="x1", object="instrument")
        b = dict(host="x", edition="e", members=["x3", "x4"], source="x2", object="section")
        self.assertEqual(containment([a, b])[0]["count"], 2)
        for other in (dict(b, members=["x4", "x5"]), dict(b, source="x7"), dict(b, members=a["members"])):
            with self.assertRaises(ValueError):
                containment([a, other])
        with self.assertRaises(ValueError):
            containment([dict(a, object="section"), b])

    def test_alphanumeric_form_requires_review(self):
        self.assertIsNotNone(DIRECTION.fullmatch("Section 2 is amended by subsections (3A) to (7)."))
        xml = f'<Legislation xmlns="{LEG[1:-1]}"><Primary><P1 id="a"><P1para><P2 id="b"><Pnumber>1</Pnumber><P2para><Text>Section 2 is amended by subsections (3A) to (7).</Text></P2para></P2></P1para></P1></Primary></Legislation>'
        root = ET.fromstring(xml)
        with self.assertRaisesRegex(ValueError, "non-decimal"):
            scan("e", root, {c: p for p in root.iter() for c in p}, {}, Counter())

    def test_section_number_alone_is_insufficient(self):
        want = "ukpga/2004/34/section/212A"
        self.assertTrue(matches_section(SITE + want + "/5/b", want))
        for uri in [SITE + want + "B", SITE + want.replace("2004", "2005"), SITE + want.replace("/34/", "/33/"),
                    "https://example.org/" + want, SITE + "ukpga/2004/34/section/212"]:
            self.assertFalse(matches_section(uri, want))

    def test_partial_and_multiple_markers_are_rejected(self):
        for xml in ["(<InternalLink>3</InternalLink>)", "<InternalLink>(3</InternalLink><InternalLink>)</InternalLink>"]:
            node = ET.fromstring(f'<Text xmlns="{LEG[1:-1]}">{xml}</Text>')
            with self.assertRaises(ValueError):
                marked(node, 0, 3)

    def test_an_unlinked_endpoint_is_not_a_missing_sibling(self):
        node = ET.fromstring(f'<Text xmlns="{LEG[1:-1]}">(3) to <InternalLink>(6)</InternalLink></Text>')
        self.assertIsNone(marked(node, 0, 3))
        self.assertEqual(marked(node, 7, 10).tag, LEG + "InternalLink")


class RecordedExamples(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data, cls.summary, cls.controls, cls.roots = verify.collect()

    def test_all_unlinked_reanalysis(self):
        # Delete address, title and target information in memory. The allocation
        # must still recover every act and section, even for the eight differences.
        unlinked = []
        table = readings()
        for page, root in documents():
            for n in root.iter():
                if n.tag in OUT | {LEG + "InternalLink"}:
                    n.attrib.clear()
            selected, *_ = scan(page["key"], root, {c: n for n in root.iter() for c in n}, table, Counter())
            for row, *_ in selected:
                identify(root, row)
                unlinked.append(row)
        expected = [{k: v for k, v in row.items() if k not in {"endpoints", "endpoint_result", "outward"}}
                    for row in self.data["directions"]]
        self.assertEqual(unlinked, expected)

    def test_strip_all_127_instructions(self):
        # Leave the openings and numbering in place but remove the words being
        # changed, supplied or cited. None should decide who owns the change.
        table = readings()
        empty, replacements = [], 0
        for page, root in documents():
            members = {m["address"] for s in self.data["sections"] if s["edition"] == page["key"]
                       for m in s["members"]}
            for unit in root.iter(LEG + "P2"):
                if unit.get("id") in members:
                    replacements += 1
                    for text in unit.iter(LEG + "Text"):
                        text.clear()
            selected, *_ = scan(page["key"], root, {c: n for n in root.iter() for c in n}, table, Counter())
            for row, *_ in selected:
                if row["object"] == "section":
                    identify(root, row)
                    empty.append((row["edition"], row["source"], row["act"], row["section"], row["members"]))
        self.assertEqual(replacements, 127)
        self.assertEqual(empty, [(r["edition"], r["source"], r["act"], r["section"], r["members"])
                                 for r in self.data["directions"] if r["object"] == "section"])

    def test_every_opening_and_member_has_a_landmark(self):
        self.assertEqual(self.summary["landmarks"], {"once": 759, "nested_twice": 13})

    def test_confusion_counts(self):
        earlier = self.summary["earlier"]
        self.assertEqual(earlier["same_host"], dict(accepted=85, extra=47, missed=12, rejected=37))
        self.assertEqual(earlier["later"]["extra"], 28)
        self.assertEqual(len(self.data["overlaps"]), 4)
        self.assertEqual(sum(x["count"] for x in self.data["overlaps"]), 18)

    def test_renters_rights_counterexample(self):
        rows = {r["source"]: r for r in self.data["directions"] if r["edition"] == controls.RENT}
        pair, span = rows["section-62-1"], rows["section-105-1"]
        features = ("position", "first", "last", "endpoint_result")
        self.assertEqual([pair[k] for k in features], [span[k] for k in features])
        self.assertNotIn("section-62-3", pair["members"])
        self.assertIn("section-105-3", span["members"])

    def test_against_mechanical_target_repair(self):
        names = self.summary["sections"]
        self.assertEqual(names["first"], {"outward": 53, "heading": 6, "plain": 67, "local": 1})
        self.assertEqual((names["agree"], names["short_unquoted"], names["short_quoted"]), (79, 87, 4))
        self.assertEqual(names["other_than_finance_27"], 71)
        self.assertEqual(self.controls["finance"]["outside_range"]["index"], 72)

    def test_address_probe_requires_the_boundaries(self):
        directions = deepcopy(self.data["directions"])
        next(d for d in directions if d["edition"] == controls.FINANCE and d["source"] == "section-27-2")["last"] = 7
        table, *_ = encode(directions, self.data["sections"])
        with self.assertRaisesRegex(ValueError, "Observations changed"):
            inventory(table)

    def test_same_number_different_law(self):
        example = next(r for r in self.data["directions"] if r.get("section") == "212A")
        with self.assertRaises((KeyError, ValueError)):
            identify(self.roots[controls.RENT], dict(example, act="ukpga/1988/50"))

    def test_quoted_address_reversal(self):
        links = [r for r in self.data["inline"] if r["edition"] == controls.DATA and 1108 <= r["index"] <= 1110]
        self.assertEqual([r["target"]["node"] for r in links], ["p14691"] * 3)
        self.assertEqual([r["finding"] for r in links], ["alternative", "match", "alternative"])

    def test_alternatives_are_not_automatic_warnings(self):
        result = self.summary["inline"]
        self.assertEqual(result["findings"], {"match": 69, "alternative": 7})
        earlier, = [r for r in self.data["inline"] if r.get("alternatives") and r["earlier"]]
        self.assertEqual((earlier["edition"], earlier["index"]), (controls.LAND, 338))
        self.assertEqual(len(self.summary["warnings"]), 9)

    def test_change_one_of_the_indistinguishable_old_passages(self):
        root = deepcopy(self.roots[controls.RENT])
        single(root, "section-134-3").find(".//" + LEG + "InternalLink").text = "subsection (1)"
        with self.assertRaisesRegex(ValueError, "Subsection of recipient"):
            controls.housing(root)

    def test_printing_control_is_literal(self):
        root = deepcopy(self.roots[controls.RENT])
        text = single(root, "section-134-6").find(".//" + LEG + "Text")
        last = list(text)[-1]
        last.tail = last.tail.replace("may be).", "may be)”.")
        with self.assertRaisesRegex(ValueError, "quotation boundary"):
            controls.housing(root)

    def test_quote_does_not_supply_its_own_siblings(self):
        quote, = self.data["quoted"]
        self.assertEqual(quote["host"], "schedule-2-paragraph-58-a")
        self.assertEqual(self.controls["homeless"]["siblings"], ["section-7-3", "section-7-4", "section-7-5"])
        with self.assertRaisesRegex(ValueError, "Different versions"):
            controls.homelessness(self.roots[controls.RENT], [dict(quote, text=quote["text"].replace("(5)", "(6)"))])

    def test_event_parser_rejects_lost_members_and_links(self):
        page, _, body = next(x for x in documents(raw=True) if x[0]["key"] == controls.RENT)
        rows = [r for r in self.data["directions"] if r["edition"] == page["key"]]
        sections = [s for s in self.data["sections"] if s["edition"] == page["key"]]
        changed = deepcopy(rows)
        next(r for r in changed if r["source"] == "section-62-1")["members"].insert(1, "section-62-3")
        with self.assertRaisesRegex(ValueError, "connector"):
            crosscheck.compare(body, changed, sections)
        altered = deepcopy(sections)
        next(m for s in altered for m in s["members"] if m["address"] == "section-134-3")["local"].pop()
        with self.assertRaisesRegex(ValueError, "links"):
            crosscheck.compare(body, rows, altered)

    def test_moved_outward_link_breaks_alignment(self):
        page = next(p for p, _ in documents() if p["key"] == controls.FINANCE)
        page["rows"][52]["href"] = page["rows"][52]["href"].replace("1179FC", "1179DJ")
        root = self.roots[controls.FINANCE]
        with self.assertRaisesRegex(ValueError, "Unmatched outward"):
            Edition(page, root, {child: parent for parent in root.iter() for child in parent})

    def test_wrong_receiving_date_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Receipt"):
            controls.edition("inforce", "212A", "ukpga/2004/34", "212A", "2025-12-26")

    def test_bill_extract_cannot_be_silently_replaced(self):
        original = json.loads(read("bills/manifest.json"))
        original["5901060.xml"]["extract"]["sha256"] = "0" * 64
        with patch.object(controls, "read", side_effect=lambda name: json.dumps(original).encode()
                          if name == "bills/manifest.json" else read(name)):
            with self.assertRaisesRegex(ValueError, "Bill extract"):
                controls.bills(self.roots)


if __name__ == "__main__":
    unittest.main()
