"""Offline regression checks for source-based matching and the limited print review."""

from __future__ import annotations

import gzip
import json
import unittest
from collections import Counter
from xml.etree import ElementTree as ET

import check
import readings


def quotation(inside):
    return check.Addresses(
        ET.fromstring(f"""
      <Legislation xmlns="{check.LEG[1:-1]}"><Primary><Body>
        <P1 id="section-6"><Pnumber>6</Pnumber><P1para>
          <BlockAmendment>{inside}</BlockAmendment>
          <BlockAmendment><P1><Pnumber>4</Pnumber>
            <P2 id="other"><Pnumber>3</Pnumber></P2>
          </P1></BlockAmendment>
        </P1para></P1>
      </Body></Primary></Legislation>""")
    )


LINK = '<Text>See <Emphasis>subsection</Emphasis> <InternalLink Ref="other">(3)</InternalLink>.</Text>'
THREE = "<P2><Pnumber>3</Pnumber></P2>"


class WordingTests(unittest.TestCase):
    def test_word_inside_or_outside_the_mark(self):
        for left, token in [
            ("under subsection ", "(3)"),
            ("see ", "subsection (3)"),
            ("IS-ADRANNAU ", "(3)"),
            ("o dan is-adran ", "(3)"),
        ]:
            self.assertEqual(check.read_cue(left, token, " of section 5"), ("named", "subsection", "3"))
        for left in ["sub-paragraph ", "subparagraphs ", "is-baragraff ", "sub‑paragraph "]:
            self.assertEqual(check.read_cue(left, "(3)", ""), ("named", "sub-paragraph", "3"))
        self.assertEqual(check.read_cue("yn y paragraff ", "(a)", ""), ("paragraph", "paragraph", "a"))

    def test_only_a_first_component_or_an_express_self_reference(self):
        self.assertIsNone(check.read_cue("In subsections (2) and ", "(3)", ""))
        self.assertIsNone(check.read_cue("in section 4", "(3)", ""))
        self.assertIsNone(check.read_cue("subsection (3)", "(a)", ""))
        self.assertEqual(check.read_cue("in ", "(3)", " of this paragraph")[0], "present")
        self.assertEqual(check.read_cue("under ", "this section", "."), ("self", "section", None))

    def test_parent_comes_from_the_quotation_even_without_an_identifier(self):
        tree = quotation(f"<P1><Pnumber>6</Pnumber>{LINK}{THREE}</P1><P1><Pnumber>7</Pnumber>{THREE}</P1>")
        mark = tree.marks[0]
        cue = check.read_cue(*tree.text(mark))
        method, options = tree.resolve(mark, cue)
        self.assertEqual(method, "P1")
        self.assertEqual([tree.describe(n)["path"] for n in options], [["6", "3"]])
        self.assertIsNone(options[0].get("id"))
        mark.set("Ref", "nothing")
        self.assertEqual(tree.resolve(mark, cue)[1], options)

    def test_nested_quotation_does_not_supply_local_numbers(self):
        tree = quotation(f"<P1><Pnumber>6</Pnumber>{LINK}<BlockAmendment>{THREE}</BlockAmendment></P1>")
        mark = tree.marks[0]
        self.assertEqual(tree.resolve(mark, check.read_cue(*tree.text(mark))), ("P1", []))

    def test_fragment_keeps_duplicate_numbers_ambiguous(self):
        tree = quotation(LINK + THREE + THREE)
        mark = tree.marks[0]
        method, options = tree.resolve(mark, check.read_cue(*tree.text(mark)))
        self.assertEqual((method, len(options)), ("fragment", 2))

    def test_altered_per_link_record_stops_the_scan(self):
        tree = quotation(LINK + THREE)
        with self.assertRaisesRegex(ValueError, "Source order"):
            check.scan(
                next(n for n in tree.parents.values() if n.tag == check.LEG + "Legislation"),
                {"crossing": [], "controls": []},
                [{"index": 1, "label": "(3)", "ref": "changed"}],
            )


class EvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(gzip.decompress((check.HERE / "results.json.gz").read_bytes()))
        cls.records = check.audit.load_json(check.HERE / "comparisons.json")["rows"]
        cls.selected = readings.selection(cls.data)

    def test_perimeter_and_local_membership(self):
        self.assertEqual((self.data["fresh"], self.data["earlier"]), (2061, 63))
        self.assertEqual(self.data["counts"], {"between": 2124, "within": 6103, "leaves": 433})
        self.assertEqual(
            self.data["tables"]["fresh"]["cues"]["named"]["results"], {"elsewhere": 11, "missing": 107}
        )
        self.assertEqual(
            Counter(self.selected.values()), {"primary": 11, "wider": 13, "ordinary": 25, "context": 20}
        )
        self.assertEqual(len(readings.decisions(self.selected)), 69)
        self.assertEqual(len({(r["act"], r["line"]) for r in self.records}), 54)
        self.assertEqual(len({(r["act"], page) for r in self.records for page in r["pages"]}), 40)

    def test_qualifications_and_further_disagreements_are_not_pooled(self):
        found = {
            (r["act"], r["index"])
            for r in self.records
            if r["group"] == "primary" and r["reading"] == "local"
        }
        self.assertEqual(
            found,
            {("asp/2025/13", 461), ("ukpga/2025/8", 666), ("ukpga/2025/18", 1031), ("ukpga/2025/33", 215)},
        )
        self.assertEqual(self.selected["ukpga/2025/8", 667], "context")
        self.assertEqual(self.selected["ukpga/2025/26", 610], "context")
        self.assertEqual(sum(r["reading"] == "other" for r in self.records if r["group"] == "wider"), 2)
        self.assertEqual({r["group"] for r in self.data["annual_overlap"]}, {"within"})

    def test_unavailable_identifiers_and_repeated_words_do_not_erase_readings(self):
        primary = [
            r["read_address"] for r in self.records if r["group"] == "primary" and r["reading"] == "local"
        ]
        self.assertEqual([a["id"] for a in primary if a["id"]], ["p05090"])
        self.assertFalse(any(a["equal_words"] for a in primary))
        repeated = [
            r["read_address"]
            for r in self.records
            if r["act"] == "ukpga/2025/34" and 1060 <= r["index"] <= 1064
        ]
        self.assertEqual(len(repeated), 5)
        self.assertTrue(all(r["equal_words"] and r["id"] is None for r in repeated))
        grounds = [r["read_address"]["path"] for r in self.records if r["reading"] == "other"]
        self.assertEqual(grounds, [["30B", "3", x] for x in ["a", "b", "a", "c"]])

    def test_a_changed_href_is_not_reclassified_as_plain(self):
        html = b'<link rel="alternate" type="application/xml" href="/example/enacted/data.xml"><div id="viewLegContents"><span id="section-1">See <a href="#wrong">(1)</a> here.</span><span id="wrong"></span></div>'
        page = readings.PrintedLinks(html, "https://www.legislation.gov.uk/example/enacted")
        row = {"index": 1, "left": "See ", "label": "(1)", "right": " here.", "ref": "right"}
        with self.assertRaisesRegex(ValueError, "different fragment"):
            readings.view(page, row, "section-1", "enacted")

    def test_plain_text_is_distinct_from_a_link_in_a_different_edition(self):
        rows = {r["index"]: r for r in self.records if r["act"] == "ukpga/2025/26"}
        for index, fragment in [(539, "#section-46-1"), (547, "#p07843")]:
            links = rows[index]["links"]
            self.assertEqual(links["enacted"]["href"], fragment)
            self.assertEqual(links["2026-12-01"]["status"], "plain")
        self.assertEqual(sum(r["links"]["enacted"]["status"] == "same" for r in self.records), 69)
        self.assertEqual(sum(r["links"]["2026-12-01"]["status"] == "same" for r in self.records), 57)


if __name__ == "__main__":
    unittest.main()
