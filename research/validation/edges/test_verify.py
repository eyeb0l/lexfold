"""URL and text boundaries followed by a full offline comparison."""
import unittest
from collections import Counter
from xml.etree import ElementTree as ET

if __package__:
    from . import verify
else:
    import verify


class Destinations(unittest.TestCase):
    def test_literal_and_numeric_are_separate(self):
        self.assertEqual(verify.destination("p00095"), ("bare", None, None))
        self.assertEqual(verify.destination(verify.SITE + "id/ukpga/2025/03/section/5"),
                         ("numbered", "ukpga/2025/03", "ukpga/2025/03"))
        for kind, code in (("directive", "eudr"), ("decision", "eudn"), ("regulation", "eur")):
            with self.subTest(kind=kind):
                self.assertEqual(verify.destination(verify.SITE + f"european/{kind}/2008/0593"),
                                 (kind, None, f"{code}/2008/593"))
                self.assertEqual(verify.destination(verify.SITE + f"id/{code}/2008/0593"),
                                 ("numbered", f"{code}/2008/0593", f"{code}/2008/593"))

    def test_unrecognised_urls(self):
        self.assertEqual(verify.destination(verify.SITE + "id/eur/19361/2003"),
                         ("irregular", None, None))
        for url in ("https://example.org/id/eur/2008/593", "p123x",
                    verify.SITE + "european/opinion/2008/593", verify.SITE + "id/eur/2008/593?x=5",
                    verify.SITE + "id/eur/2008/593#p1"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                verify.destination(url)

    def test_prose_after_inline_quotes_survives(self):
        node = ET.fromstring(f'<Text xmlns="{verify.L[1:-1]}">For <InlineAmendment>“Act”'
                             '</InlineAmendment> in the <Emphasis>Housing</Emphasis> Act 1985'
                             '<BlockExtract>other words</BlockExtract>.</Text>')
        self.assertEqual(verify.plain(node, verify.SKIP), 'For “Act” in the Housing Act 1985.')
        self.assertEqual(verify.plain(node, verify.SKIP | verify.INLINE), 'For  in the Housing Act 1985.')


class FrozenEdition(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = verify.check()

    def test_occurrences_and_closed_comparison(self):
        r = self.report
        self.assertEqual((r["instruments"], r["tags"]), (61, 6023))
        self.assertEqual(r["channels"], {"InternalLink": 5335, "Citation": 688})
        self.assertEqual(r["internal"]["bare"]["id_matches"], {"0": 1463, "1": 493})
        self.assertEqual(r["internal"]["numbered"]["id_matches"], {"0": 35, "1": 3344})
        address, = [row for row in r["addressed_without_id"] if "proposed_local_id" in row]
        self.assertEqual((address["ref"], address["proposed_local_id"]), ("section-332-7", "section-126-7"))
        c, t = r["citations"], r["titles"]
        self.assertEqual((c["urls"], c["numbered_targets"], c["numbered_pairs"]), (372, 291, 364))
        index = r["citation_url_pins"]
        self.assertEqual((len(index), sum(sum(pins.values()) for pins in index.values())), (372, 688))
        self.assertEqual((c["in_sample_occurrences"], c["in_sample_pairs"], c["only_tagged"]), (31, 17, []))
        self.assertEqual((t["occurrences"], t["pairs"], t["only_named"]), (1853, 358, 341))
        self.assertEqual((t["trimmed_occurrences"], t["lost_by_trimming"], len(t["lost_by_dropping"])),
                         (1843, [], 9))

    def test_european_forms_and_suggested_reading(self):
        r = self.report
        c = r["citations"]
        self.assertEqual((c["numeric_targets"], len(c["common_targets"])), (278, 25))
        self.assertEqual((c["european_pairs"], len(c["overlaps"]), len(c["new_european"])), (91, 8, 83))
        self.assertEqual(Counter(p["reason"] for p in r["combined_paths"]), {"padding": 7, "two_families": 8})
        self.assertEqual(len(c["numbered_unlabelled_pairs"]), 13)
        self.assertEqual(r["reading"]["proposed"], "CELEX:32003H0361")
        self.assertEqual(r["reading"]["observed"]["metadata"]["Year"], "19361")
        self.assertEqual(r["pair_totals"], dict(original=705, numeric=698, expanded=781,
                                               with_proposed_reading=782,
                                               original_with_cells=718, proposed_with_cells=795))

    def test_separate_table_perimeter(self):
        cells = self.report["tables"]
        self.assertEqual((cells["occurrences"], cells["within_p1"], cells["pairs"]), (106, 24, 81))
        self.assertEqual((len(cells["new_within_p1"]), len(cells["new"])), (1, 13))


if __name__ == "__main__":
    unittest.main()
