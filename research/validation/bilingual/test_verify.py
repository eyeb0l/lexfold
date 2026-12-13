"""Boundary tests plus the complete comparison against the published definition ledger."""
import unittest
from collections import Counter
from xml.etree import ElementTree as ET

if __package__:
    from . import scan, verify
else:
    import scan
    import verify


def unit(text, number=1, address="https://example.org/section/1"):
    return scan.Unit("example", number, address, "", text)


class Grammar(unittest.TestCase):
    def test_preserve_formula_and_operator(self):
        a = scan.introduction(unit('“Road” means District 2; and'))
        b = scan.introduction(unit('“road” (“ffordd”) means District 2.'))
        self.assertEqual(a.formula, b.formula)
        self.assertEqual(b.second, "ffordd")
        self.assertEqual(scan.measure([a, b])[0]["distinctTerms"], 1)
        self.assertFalse(scan.measure([a, b])[2])  # Same source twice.
        self.assertNotEqual(a.formula, scan.introduction(unit('“road” includes district 2.')).formula)

    def test_qualified_and_irregular(self):
        for text in ('“X” (“Y”), in relation to a dwelling, means a part.',
                     '“X” (“Y“) means a part.', '“X” (except in section 1) means a part.',
                     '“X” (“Y”) (“Z”) means a part.', '“X”means a part.'):
            with self.subTest(text=text):
                self.assertIsNone(scan.introduction(unit(text)))
        for tail in ("means—", "means a . . . b", "includes a list:", "means…"):
            self.assertTrue(scan.introduction(unit('“X” (“Y”) ' + tail)).incomplete)

    def test_reversed_labels_keep_scope_and_multiplicity(self):
        row = scan.introduction(unit('“X” (“Y”) means a person.'))
        exact = unit('ystyr “Y” (“X”) yw', address=row.unit.address + "/welsh")
        other = unit('mae i “Y” yr ystyr sydd i “X”', 2, row.unit.address + "/welsh")
        wrong_address = unit(exact.text, 3, "https://example.org/section/2/welsh")
        self.assertEqual([m["kind"] for m in scan.reverse(row, [exact, other, wrong_address])],
                         ["parentheses", "separated"])
        with self.assertRaises(ValueError):
            verify.pairings([row], {row.unit.address: [exact, other]})
        with self.assertRaises(ValueError):
            verify.pairings([row, row], {row.unit.address: [exact]})

    def test_ancestor_exclusions_and_status(self):
        xml = f'''<Legislation xmlns="{scan.LEG[1:-1]}">
          <P1 DocumentURI="http://example.org/section/1" Status="Prospective">
            <P2 DocumentURI="http://example.org/section/1/2">
              <Text>“<Term>A</Term>” (“B”) means C</Text>
              <Text>“X” means <InlineAmendment>Y</InlineAmendment></Text>
              <BlockAmendment><Text>“Q” means R</Text></BlockAmendment>
              <Text xmlns="http://www.w3.org/1999/xhtml">“M” means N</Text>
            </P2>
          </P1>
          <Versions><P1 DocumentURI="http://example.org/section/1"><Text>X</Text></P1></Versions>
          <P1><Text>“Q” means R</Text></P1>
        </Legislation>'''
        counts = Counter()
        only, = scan.units(ET.fromstring(xml), "example", counts)
        self.assertEqual((only.address, only.status, only.text),
                         ("https://example.org/section/1/2", "Prospective", '“A” (“B”) means C'))
        self.assertEqual(counts, {"textUnits": 2, "unitsWithQuotedBlocksExcluded": 1})


class Release(unittest.TestCase):
    def test_ledger_and_denominators(self):
        report = verify.check()
        en = report["instruments"]
        self.assertEqual(sum(r["quote_leading"] for r in en.values()), 158)
        for row in en.values():
            self.assertEqual(row["quote_leading"],
                             row["introductions"] + row["added_open"] + row["added_retained"]
                             + row["unrecognised"])
        self.assertEqual(len(report["added"]), 78)
        self.assertEqual(len(report["residual"]), 40)
        self.assertEqual(sum(report["welsh_checks"].values()), 69)
        self.assertEqual(report["all_statuses"]["after"]["retained"], 6155)
        for group in ("all_statuses", "without_prospective"):
            self.assertEqual([r["label"] for r in report[group]["new_repeated"]],
                             ["convention rights", "minister of the crown"])


if __name__ == "__main__":
    unittest.main()
