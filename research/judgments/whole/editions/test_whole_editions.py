"""Synthetic page and text controls, then damage tests on the reduced evidence."""
from __future__ import annotations

from copy import deepcopy
import lzma
from pathlib import Path
import re
from types import SimpleNamespace
import unittest

import source
import verify_editions as audit

HERE = Path(__file__).resolve().parent


def fixture(html, pdf, other=None, kinds=None):
    """Only text after the opening heading belongs to the comparison."""
    article = SimpleNamespace(lines=["LORD EXAMPLE", *html], kinds=["h3", *(kinds or ["p"] * len(html))])
    case = {"html": {"citation": "[2024] UKSC 1", "sha256": "0" * 64}, "pdf": {"sha256": "1" * 64}}

    def pages(values):
        return ["COVER", "PARTIES", "Page 2\nLORD EXAMPLE\n" + values[0],
                *(f"Page {i}\n{value}" for i, value in enumerate(values[1:], 3))]

    return source.compare(article, [pages(pdf), pages(pdf if other is None else other)], case)


class SourceControls(unittest.TestCase):
    def test_continuation_after_matching_opening_and_page_break(self):
        intro = "1. " + "A sufficient reason. " * 35
        h = [intro, "The exception remains.", "2. The rest is unchanged."]
        p = [intro, "The exception ends.\n2. The rest is unchanged."]
        obs = fixture(h, p)
        self.assertEqual([2, 3, 4], obs["passages"][0][:3])
        self.assertEqual([4, 4], obs["differences"][0]["pages"])
        self.assertEqual([3, 3], obs["differences"][0]["blocks"])
        self.assertGreater(obs["differences"][0]["edges"][0], 256)
        self.assertEqual(5, len(obs["passages"][1]))

    def test_equal_length_changed_year_keeps_distinct_hashes(self):
        suffix = " on an application made under the same section."
        obs = fixture(["1. Act 1984" + suffix], ["1. Act 1994" + suffix])
        self.assertEqual([1], obs["openings"])
        span = obs["passages"][0]
        self.assertEqual(span[3], span[5])
        self.assertNotEqual(span[4], span[6])

    def test_ambiguous_numerals_and_tight_starts(self):
        lines = ["1. Introduction", "1. First", "2. Second", "3. Quoted",
                 "4. Quoted", "3.Tight", "4. Main", "5. Later", "100. Appendix"]
        chosen, ties = source.sequence(lines, ["p"] * len(lines))
        self.assertEqual([2, 3, 6, 7, 8, 10], chosen)
        self.assertEqual([[1, 1, 2], [3, 4, 6], [4, 5, 7]], ties)

    def test_ambiguous_pdf_and_weak_fallback_stop(self):
        with self.assertRaisesRegex(ValueError, "Tied PDF"):
            fixture(["1. Same."], ["1. Same.\n1. Same."])
        with self.assertRaisesRegex(ValueError, "Inadequate"):
            fixture(["1. Short."], ["1. Different."])
        with self.assertRaisesRegex(ValueError, "Review PDF"):
            fixture(["1. First.", "2. Second."], ["1. First."])

    def test_two_extractors_must_agree_on_text_and_pages(self):
        with self.assertRaisesRegex(ValueError, "Different PDF"):
            fixture(["1. First."], ["1. First."], ["1. First. Added text."])
        with self.assertRaisesRegex(ValueError, "Different PDF"):
            fixture(["1. First.", "A continuation."],
                    ["1. First. A continuation."], ["1. First.", "A continuation."])

    def test_folios_are_separate_from_numbers_in_the_body(self):
        rows = source.pdf_lines(["Cover", "Names", "2\n7. Text\n8. More"], "[2024] UKSC 26")
        self.assertEqual([(3, "7. Text"), (3, "8. More")], rows[-2:])
        with self.assertRaisesRegex(ValueError, "Repeated folio"):
            source.pdf_lines(["Page 1\n1. Text\nPage 2"], "[2024] UKSC 1")

    def test_list_restoration_and_embedded_number_change(self):
        h = ["1. The directions were", "Rule 2", "Rule 3"]
        kinds = ["p", "li", "li"]
        p = ["1. The directions were\n(1) Rule 2\n(2) Rule 3"]
        diff = fixture(h, p, kinds=kinds)["differences"][0]
        self.assertEqual([[3, 3, "1"], [4, 3, "2"]], diff["labels"])
        for candidate, tags in (([p[0].replace("Rule 3", "Rule 4")], kinds), (p, ["p"] * 3)):
            other = fixture(h, candidate, kinds=tags)
            self.assertNotIn("labels", other["differences"][0])

    def test_following_heading_remains_visible(self):
        h = ["1. Conclusion.", "Order for costs", "2. Costs follow."]
        p = ["1. Conclusion.\nOrder as to costs\n2. Costs follow."]
        obs = fixture(h, p, kinds=["p", "h3", "p"])
        self.assertEqual([3, 3], obs["differences"][0]["blocks"])
        self.assertEqual(1, obs["differences"][0]["n"])

    def test_nfkc_keeps_case_and_boundary_check_catches_joins(self):
        self.assertEqual(source.letters("diﬀerent"), "different")
        self.assertNotEqual(source.letters("A"), source.letters("a"))
        obs = fixture(["1. theAct."], ["1. the Act."])
        self.assertEqual([], obs["differences"])
        self.assertEqual([[1, 2, 3, 4, "pdf"]], obs["boundaries"])
        obs = fixture(["1. theAct."], ["1. theAct."], ["1. the Act."])
        self.assertEqual([], obs["boundaries"])
        self.assertEqual([[1, 2, 3, 4, "pypdf", "break"]], obs["engine_splits"])

    def test_punctuation_between_digits_and_limit_outside_them(self):
        obs = fixture(["1. An amount of 4.25."], ["1. An amount of 4,25."])
        self.assertEqual([], obs["differences"])
        self.assertEqual(1, len(obs["digit_changes"]))
        obs = fixture(["1. A conclusion?"], ["1. A conclusion."])
        self.assertFalse(obs["differences"] or obs["boundaries"] or obs["digit_changes"])

    def test_four_digit_runs_are_ordered_bounded_and_independent_of_normalised_letters(self):
        text = ["999 1000 2012 2099 2100 12000 1110"]
        self.assertEqual([1, 4], source.figures(1, text, text, text))
        self.assertEqual([2, 2, 2, 2, "html"],
                         source.figures(2, ["2010 1984"], ["1984 2010"], ["1984 2010"]))
        self.assertEqual([3, 1, 1, 0, "pypdf"], source.figures(3, ["2026"], ["2026"], ["20 26"]))
        with self.assertRaisesRegex(ValueError, "section 13 year"):
            source.examples("[2024] UKSC 3", 110, [], "1984Act", "1994Actwithmore")

    def test_unexpected_further_pdf_number_stops_replay(self):
        with self.assertRaisesRegex(ValueError, "Review PDF sequence"):
            fixture(["1. Only."], ["1. Only.\n2. New."])

    def test_reordered_table_retains_characters(self):
        obs = fixture(["1. Table.", "North", "South"], ["1. Table.\nSouth\nNorth"])
        self.assertTrue(obs["differences"][0]["same_inventory"])


class EvidenceControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases, cls.locations = audit.frame()
        cls.compressed = (HERE / "observations.json.xz").read_bytes()
        cls.rows = audit.unpack(cls.compressed)
        cls.report = audit.verify(cls.cases, cls.locations, cls.rows)

    def test_all_main_and_selected_spans(self):
        self.assertEqual(audit.render(self.report), (HERE / "results.json").read_bytes())
        groups = self.report["groups"]
        self.assertEqual((130, 5392), (len(self.rows), self.report["pages"]))
        for group, expected in {"all": (16672, 16548, 87, 37, 23),
                                "selected": (1085, 1075, 6, 4, 1),
                                "outside": (15587, 15473, 81, 33, 22),
                                "focus": (170, 170, 0, 0, 0)}.items():
            self.assertEqual(expected, tuple(groups[group][k] for k in
                             ("spans", "exact", "list_labels", "other", "body")))
        self.assertEqual(385, self.report["labels"])
        self.assertEqual(508, groups["both"]["spans"])
        self.assertEqual(0, groups["both"]["body"])
        self.assertEqual(1, groups["web"]["body"])
        self.assertEqual(0, groups["paper"]["body"])

    def test_strict_word_sequence_sensitivity(self):
        groups = self.report["groups"]
        for key, counts in {"all": (16548, 16421, 14735), "selected": (1075, 1065, 953),
                            "focus": (170, 169, 152)}.items():
            self.assertEqual(counts, tuple(groups[key][v] for v in
                                           ("exact", "agreed_breaks", "same_tokens")))

    def test_public_search_join(self):
        selected = self.report["groups"]["selected"]
        search = self.report["groups"]["search"]
        self.assertEqual((320, 271, 270, 0), tuple(search[k] for k in
                         ("search_starts", "spans", "exact", "body")))
        self.assertEqual((58, 49), (selected["search_starts"], selected["search_spans"]))
        self.assertEqual([("[2025] UKSC 32", 49, "list")],
                         [(d["citation"], d["n"], d["kind"])
                          for d in self.report["differences"] if d["search_starts"]])
        case = deepcopy(self.cases[0])
        case["paper_hits"][0]["page"] = 1
        with self.assertRaisesRegex(ValueError, "Search order or page"):
            audit.search_starts(case, self.rows[0]["passages"])

    def test_error_lead_and_unselected_repeat(self):
        matching = [v for v in self.report["differences"]
                    if v["citation"] == "[2024] UKSC 3" and v["n"] in (110, 120)]
        self.assertEqual([(110, "web", [35, 35]), (120, None, [39, 39])],
                         [(d["n"], d["by"], d["pages"]) for d in matching])
        original = next(pin for pin in self.locations[2]["pins"] if pin["number"] == 110)
        lead = next(d for d in self.rows[2]["differences"] if d["n"] == 110)
        self.assertGreater(lead["edges"][0], original["opening"] + len("110"))
        self.assertEqual([305, 59], lead["edges"])

    def test_separation_of_readers_and_digit_controls(self):
        g = self.report["groups"]
        self.assertEqual({"pdfium_join": 1, "pypdf_break": 166}, g["selected"]["engine_actions"])
        self.assertEqual((173, 133), (g["all"]["boundary_positions"], g["all"]["boundary_spans"]))
        self.assertEqual((16, 12), (g["selected"]["boundary_positions"], g["selected"]["boundary_spans"]))
        self.assertEqual([("[2024] UKSC 3", 101), ("[2026] UKSC 16", 209)],
                         [(v[0], v[1]) for v in self.report["digit_changes"]])

    def test_four_digit_totals_and_edition_locations(self):
        figures = self.report["four_digit_runs"]
        self.assertEqual({"html": 18900, "pdfium": 18900, "pypdf": 18889}, figures["totals"])
        self.assertEqual(7424, figures["spans"])
        self.assertEqual(13, len(figures["disagreements"]))
        self.assertEqual([["[2024] UKSC 3", 110], ["[2024] UKSC 3", 120]],
                         [e[:2] for e in figures["disagreements"] if e[-1] == "html"])
        clone = deepcopy(self.rows[2])
        clone["figures"].append(clone["figures"][-1])
        with self.assertRaisesRegex(ValueError, "numeric position"):
            audit.numeric([clone])

    def test_notes_link_all_reviewed_and_selected_differences(self):
        expected = {(v["citation"], v["n"]): v["pages"] for v in self.report["differences"]
                    if v["kind"] != "list" or v["by"]}
        links = {row["citation"]: row for row in self.locations}
        observed = set()
        for line in (HERE / "differences.md").read_text().splitlines():
            if not line.startswith("| ["):
                continue
            _, cell, paras, pages, *_ = line.split("|")
            cite = cell.strip().split(" [HTML]")[0]
            row = links[cite]
            target = row["html"] + row["pins"][0]["fragment"]
            self.assertIn(f"[HTML]({target})", cell)
            for n in map(int, paras.split(",")):
                key = cite, n
                self.assertNotIn(key, observed)
                observed.add(key)
                for number in expected[key]:
                    self.assertIn(f"({row['pdf']}#page={number})", pages)
        self.assertEqual(set(expected), observed)
        for name in ("README.md", "differences.md"):
            for path in re.findall(r"\]\(([^)]+)\)", (HERE / name).read_text()):
                if not path.startswith("https://"):
                    self.assertTrue((HERE / path).is_file(), path)

    def test_damaged_compression_and_ambiguous_json(self):
        for payload in (self.compressed[:-1], self.compressed + b"extra",
                        lzma.compress(b'[{"n":1,"n":1}]')):
            with self.assertRaises((ValueError, lzma.LZMAError)):
                audit.unpack(payload)

    def case_failure(self, i, edit, pattern):
        clone = deepcopy(self.rows[i])
        edit(clone)
        with self.assertRaisesRegex(ValueError, pattern):
            audit.verify_case(self.cases[i], self.locations[i], clone)

    def test_docket_page_and_type_damage(self):
        self.case_failure(0, lambda row: row.update(pdf=self.rows[1]["pdf"]), "Wrong docket")
        self.case_failure(2, lambda row: row["differences"][0].update(pages=[1, 2]), "outside")
        self.case_failure(0, lambda row: row["passages"][1].__setitem__(0, True), "Non-integer")
        self.case_failure(2, lambda row: row["differences"].pop(), "Missing or duplicate")

    def test_same_length_hash_swap_passes_shape_but_fails_seal(self):
        records = self.rows.copy()
        records[2] = deepcopy(self.rows[2])
        s = records[2]["passages"][109]
        s[4], s[6] = s[6], s[4]
        audit.verify_case(self.cases[2], self.locations[2], records[2])
        with self.assertRaisesRegex(ValueError, "Source observations changed"):
            audit.verify(self.cases, self.locations, records)

    def test_label_damage_and_disguised_word_change(self):
        def edit(row):
            next(v for v in row["differences"] if "labels" in v)["labels"][1][2] = "iii"
        self.case_failure(2, edit, "Unexplained edit")
        self.case_failure(2, lambda row: row["passages"][110].__setitem__(5, 2593),
                          "Unexplained edit")

    def test_pins_and_shared_locations_cannot_drift(self):
        location = deepcopy(self.locations[2])
        next(v for v in location["pins"] if v["number"] == 110)["block"] += 1
        with self.assertRaisesRegex(ValueError, "Pin moved"):
            audit.verify_case(self.cases[2], location, self.rows[2])

    def test_overlapping_extraction_and_boundary_records_rejected(self):
        i = next(i for i, r in enumerate(self.rows) if r["boundaries"])

        def edit(row):
            row["engine_splits"].insert(0, [*row["boundaries"][0][:4], "pdfium", "join"])
        self.case_failure(i, edit, "Repeated boundary")


if __name__ == "__main__":
    unittest.main()
