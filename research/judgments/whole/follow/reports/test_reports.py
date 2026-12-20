"""Counterexamples to matching a number without identifying its owner."""
from copy import deepcopy
import unittest

from project import HERE, extract_numbers, xhtml, check_pdf_identity, CDM, RDF, CELEX, SWISS
import verify as reports


class LanguageComparison(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = reports.read(HERE/"receipts.json")
        cls.facts = reports.read(HERE/"fields.json")
        cls.prior = reports.read(HERE.parent/"whose/results.json")["rows"]

    def test_complete_result(self):
        result = reports.analyse(self.manifest, self.facts, self.prior)
        self.assertEqual(result, reports.read(HERE/"results.json"))
        self.assertEqual(result["printed"], 299)
        self.assertEqual(result["linked"], 282)
        self.assertEqual(result["paragraph_pages"]["29"], {"7": 18, "8": 5})
        self.assertEqual(result["paragraph_pages"]["30"], {"7": 12, "8": 11})

    def test_no_language_vote_or_unlisted_edition(self):
        m = deepcopy(self.manifest)
        del m["reports"]["SWE"]
        with self.assertRaisesRegex(ValueError, "Language coverage"):
            reports.check_sources(m)

    def test_correct_number_wrong_work(self):
        row = deepcopy(self.facts["reports"]["ENG"])
        row["xhtml"]["29"]["links"][0][0] = "EU:C:2016:993"
        with self.assertRaisesRegex(ValueError, "Numbered links"):
            reports.compare_language("ENG", row)

    def test_right_judgment_wrong_paragraph_in_both_formats(self):
        row = deepcopy(self.facts["reports"]["SWE"])
        for medium in ("xhtml", "pdf"):
            row[medium]["30"]["pins"][0][0] = 25
        row["xhtml"]["30"]["links"][0][1] = 25
        with self.assertRaisesRegex(ValueError, "Printed authority"):
            reports.compare_language("SWE", row)

    def test_consensus_cannot_be_silently_repaired(self):
        row = deepcopy(self.facts["reports"]["FRA"])
        for medium in ("xhtml", "pdf"):
            row[medium]["29"]["first"] = 26
        with self.assertRaisesRegex(ValueError, "First figure"):
            reports.compare_language("FRA", row)

    def test_printed_value_must_not_come_from_the_link(self):
        row = deepcopy(self.facts["reports"]["HUN"])
        self.assertEqual(row["xhtml"]["29"]["pins"][0], [25, 27])
        self.assertEqual(len(row["xhtml"]["29"]["links"]), 2)
        row["xhtml"]["29"]["links"].insert(0, [reports.FAUST, 25])
        with self.assertRaisesRegex(ValueError, "Numbered links"):
            reports.compare_language("HUN", row)

    def test_mismatched_format(self):
        row = deepcopy(self.facts["reports"]["ENG"])
        row["pdf"]["26"]["cases"][1] = "EU:C:1982:368"
        with self.assertRaisesRegex(ValueError, "Parallel formats"):
            reports.compare_language("ENG", row)

    def test_both_25s_are_visible_even_without_links(self):
        sample = "25 above. 52/81 EU:C:1982:369, 25–27, EU:C:1998:94, 56, EU:C:1998:95, 76."
        result = extract_numbers(29, sample)
        self.assertEqual(result["first"], 25)
        self.assertEqual(result["pins"], [[25, 27], [56], [76]])
        with self.assertRaisesRegex(ValueError, "Short pinpoint"):
            extract_numbers(29, sample[:-4])

    def test_case_caption_and_number_can_disagree(self):
        with self.assertRaisesRegex(ValueError, "Printed marker"):
            xhtml(b'<html xmlns="http://www.w3.org/1999/xhtml"><head><title>62015CJ0272</title></head>'
                  b'<body><table><tr><td><p id="point25">26</p></td><td/></tr></table></body></html>')

    def test_wrong_language_metadata(self):
        document = (f'<rdf:RDF xmlns:rdf="{RDF[1:-1]}" xmlns:c="{CDM[1:-1]}">'
                    '<rdf:Description><c:manifestation_type>pdfa1a</c:manifestation_type>'
                    f'<c:manifestation_manifests_expression rdf:resource="{CELEX+SWISS}.ENG"/>'
                    '</rdf:Description></rdf:RDF>')
        with self.assertRaisesRegex(ValueError, "language"):
            check_pdf_identity(document.encode(), self.manifest["reports"]["SWE"])

    def test_identity_before_page_number(self):
        m = deepcopy(self.manifest)
        m["reports"]["SWE"]["xhtml"] = m["reports"]["ENG"]["xhtml"]
        with self.assertRaisesRegex(ValueError, "Different language"):
            reports.check_sources(m)

    def test_the_earlier_reading_stays_separate(self):
        earlier = deepcopy(self.prior)
        earlier["24.5.67.1"]["to"] = "[26]"
        with self.assertRaisesRegex(ValueError, "Earlier finding"):
            reports.reader_links(earlier, self.manifest, self.facts)


if __name__ == "__main__":
    unittest.main()
