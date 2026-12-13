"""Offline mutation tests, operating on parsed material after archive integrity checks."""
from copy import deepcopy
import unittest

from printed import check_page, READINGS
import verify as v


class TableTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.archive, _ = v.load()

    def setUp(self):
        self.roots = deepcopy(self.archive)

    def alter(self, name, old, new):
        matches = [(el, part) for el in self.roots[name].iter() for part in ("text", "tail")
                   if old in (getattr(el, part) or "")]
        self.assertEqual(len(matches), 1, old)
        el, part = matches[0]
        setattr(el, part, getattr(el, part).replace(old, new))

    def rejected(self, message):
        with self.assertRaisesRegex(ValueError, message):
            v.analyse(self.roots)

    def test_table_inventory_and_certificate_fields(self):
        results = v.analyse(self.roots)
        for name, topics, labels in (("before", 7, 60), ("amended", 6, 73), ("december", 5, 71)):
            snapshot = results["snapshots"][name]
            self.assertEqual(len(snapshot["topic_sizes"]), topics)
            self.assertEqual(sum(snapshot["topic_sizes"].values()), labels)
            fields = snapshot["production_h"]
            self.assertEqual(fields["h.i"], "British Film Institute certificate reference number,")
            self.assertEqual(fields["h.ii"].removesuffix(" and"), "British Film Institute certificate(s),")
            self.assertEqual("h.iii" in fields, name == "before")

    def test_first_claim_boundaries(self):
        dates = v.chronology(self.roots)
        for day, form in (("2025-03-20", "before"), ("2025-04-14", "before"), ("2025-04-15", "amended"),
                          ("2026-04-06", "december")):
            self.assertEqual(v.first_claim_form(day, dates), form)
        for day in range(1, 6):
            self.assertEqual(v.first_claim_form(f"2026-04-{day:02}", dates), "amended")
        with self.assertRaisesRegex(ValueError, "Outside comparison"):
            v.first_claim_form("2027-04-06", dates)

    def test_effect_cannot_be_replaced_by_commencement(self):
        self.alter("second", "on or after 6th April 2026", "on or after 1st April 2026")
        self.rejected("instruction at 1-2")

    def test_wrong_revision_interval(self):
        self.roots["before"].set("RestrictEndDate", "2025-03-20")
        self.rejected("Revision limits")

    def test_unmatched_words_and_punctuation(self):
        issues = v.analyse(self.roots)["non_literal_alignments_in_2025"]
        self.assertEqual([i["provision"] for i in issues if i.get("literal_matches") == 0],
                         ["6(3)(f)(i)", "6(5)(a)", "6(5)(b)"])
        self.assertIn("Children’s Television Tax Relief", issues[2]["original"])
        self.assertIn("Children’s Television Relief", issues[2]["quoted"])
        self.assertTrue(issues[0]["both_instructions"].endswith("; and; and"))
        self.assertTrue(issues[1]["literal_append"].endswith("., and"))

    def test_silent_repair_of_the_quotation_fails(self):
        self.alter("first", "Children’s Television Relief", "Children’s Television Tax Relief")
        self.rejected("unmatched Tax")

    def test_wrong_amendment_target_fails(self):
        self.alter("second", "in paragraph (j),", "in paragraph (h),")
        self.rejected("instruction at 4-3-b")

    def test_reference_cannot_be_made_optional(self):
        self.alter("before", "certificate reference number,", "certificate reference number if available,")
        self.rejected("March 2025 Table 1")

    def test_certificate_cannot_be_qualified_on_filing(self):
        self.alter("amended", "British Film Institute certificate(s),", "British Film Institute certificate(s) valid at filing,")
        self.rejected("2025/383 Table 1")

    def test_even_a_consistent_change_in_all_versions_fails(self):
        for name in ("made", *v.VERSIONS):
            self.alter(name, "British Film Institute certificate(s),", "British Film Institute certificate date,")
        self.rejected("Certificate heading, placement or wording")

    def test_reversed_subparagraphs(self):
        row = v.table_rows(self.roots["december"].find(".//Tabular"))[3]
        ordered = v.one(row, ".//ListItem[@NumberOverride='h']/Para/OrderedList")
        ordered[0], ordered[1] = ordered[1], ordered[0]
        self.rejected("2026/249 Table 1")

    def test_revived_mismatch_reason(self):
        item = v.one(self.roots["amended"], ".//ListItem[@NumberOverride='h']/Para/OrderedList/ListItem[3]/Para/Text")
        item.clear()
        item.text = v.REASON
        self.rejected("2025/383 Table 1")

    def test_original_117ca_cannot_be_silently_corrected(self):
        self.alter("made", "section 117CA", "section 1179CA")
        self.rejected("March 2025 regulations")

    def test_unrelated_financial_field_caught(self):
        self.alter("first", "the amount of surrenderable loss", "the total of surrenderable loss")
        self.rejected("2025/383 Table 1")

    def test_headings_do_not_override_wording(self):
        self.alter("amended", "type or types of relief claimed, and", "type or types of relief claimed.")
        self.rejected("2025/383 Table 1")

    def test_highest_value_rule_cannot_spread_to_games(self):
        self.alter("second", "in paragraphs (e), (f), and (g)", "in paragraphs (e), (f), (g) and (h)")
        self.rejected("instruction at 4-3-a")

    def test_schedule_definition_threshold(self):
        self.alter("december", "where a claim relates to 11 or more", "where a claim relates to 12 or more")
        self.rejected("2026/249 Schedule paragraphs")

    def test_print_match_keeps_words_and_dashes(self):
        sample = " ".join(READINGS["made"][4])
        check_page("fixture", "made", 4, sample.replace(" ", "\n"))
        for wrong in (sample.replace("Television Tax Relief and Video", "Television Relief and Video"),
                      sample.replace(" – ", " - "), sample * 2):
            with self.assertRaisesRegex(ValueError, "expected one occurrence"):
                check_page("fixture", "made", 4, wrong)


if __name__ == "__main__":
    unittest.main()
