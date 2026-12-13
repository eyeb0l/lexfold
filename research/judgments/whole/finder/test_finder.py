"""Controls for the page finder, with a separate brute-force reading of short lists."""
from collections import Counter
from copy import deepcopy
from itertools import combinations, product
import unittest

import verify


def brute(markers):
    """Inspect every subset, starting with longest. Preserve all valid solutions."""
    for n in range(len(markers), 0, -1):
        sequences = [seq for seq in combinations(markers, n)
                     if all(m[1] == i for i, m in enumerate(seq, 1))]
        if sequences:
            return [sorted(set(col)) for col in zip(*sequences)]
    return []


class Ordering(unittest.TestCase):
    def test_every_short_list(self):
        for size in range(8):
            for labels in product((1, 2, 3), repeat=size):
                stream = list(enumerate(labels, 1))
                self.assertEqual(list(verify.options(stream)), brute(stream), labels)

    def test_cannot_restart_inside_a_longer_sequence(self):
        stream = list(enumerate([1, 2, 3, 1, 2, 4], 1))
        self.assertEqual(list(verify.options(stream)), [[(1, 1)], [(2, 2)], [(3, 3)], [(6, 4)]])

    def test_same_page_tie_does_not_choose_a_word(self):
        self.assertEqual(verify.page_only([(6, 1), (6, 1)]), 6)
        for m in ([], [(3, 1), (6, 1)]):
            with self.assertRaisesRegex(ValueError, "competing"):
                verify.page_only(m)

    def test_malformed_candidates(self):
        base = [1, 624, 4000, 984, 4000, 400]
        for row in ([True, *base[1:]], [1, 1100, *base[2:]], [2, 622, 4100, 984, 4100, 400], base):
            with self.assertRaises(ValueError):
                verify.candidates([[[], [base, row]]])

    def test_printed_label_never_inferred(self):
        self.assertIsNone(verify.folio([]))
        bare = [3, 2880, 590, 0]
        self.assertEqual(verify.folio([bare]), 3)
        for bad in ([bare, bare], [[3, 624, 590, 0]], [[3, 2880, 1200, 1]], [[True, 2880, 590, 0]]):
            with self.assertRaises(ValueError):
                verify.folio(bad)


class Register(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.receipts = verify.frame()
        cls.geometry = verify.read(verify.HERE / "geometry.json.xz", verify.GEOMETRY)
        cls.rivals = verify.read(verify.HERE / "rivals.json", verify.RIVALS)
        cls.result = verify.study()
        cls.lookup = {r["citation"]: r["paragraphs"] for r in cls.result["records"]}

    def test_exact_replay(self):
        self.assertEqual(verify.pack(self.result), (verify.HERE / "results.json").read_bytes())
        self.assertEqual(self.result["counts"]["all"], {
            "judgments": 130, "pages": 5392, "folios": 5143, "paragraphs": 16672,
            "start_pages": 4914, "offset_0": 1676, "offset_1": 14294, "offset_2": 702,
            "markers": 17752, "aligned": 16989, "competing_numbers": 82,
            "competing_pages": 7, "same_page_rivals_after_layout": 14,
        })

    def test_offsets_are_counted_per_paragraph(self):
        counts = Counter(next(iter(answers.values()))["page"] - next(iter(answers.values()))["printed"]
                         for answers in self.lookup.values())
        self.assertEqual(counts, {0: 14, 1: 112, 2: 4})
        for year, frequencies in [(2024, [1173, 4294, 149]), (2025, [503, 5454, 166]),
                                  (2026, [0, 4546, 387])]:
            periods = self.result["counts"][str(year)]
            self.assertEqual([periods[f"offset_{n}"] for n in range(3)], frequencies)

    def test_printed_table(self):
        rows = [row.strip("|").split("|") for row in (verify.HERE / "README.md").read_text().splitlines()
                if row.startswith("| ")][2:]
        for row, year in zip(rows, ("2024", "2025", "2026", "all"), strict=True):
            totals = self.result["counts"][year]
            self.assertEqual(row[0].strip().split()[0].lower(), year)
            self.assertEqual([int(cell.replace(",", "")) for cell in row[1:]],
                             [totals[k] for k in ("paragraphs", "offset_0", "offset_1", "offset_2")])

    def test_rendered_review(self):
        self.assertEqual(Counter(t for notes in self.rivals.values() for _, _, _, t in notes), {
            "paragraph": 82, "heading": 73, "contents": 7, "repeated": 1,
            "split-reference": 1, "identifier": 1,
        })
        self.assertEqual(self.lookup["[2026] UKSC 15"]["190"], {"page": 62, "printed": 60})
        self.assertEqual(self.lookup["[2025] UKSC 37"]["55"], {"page": 20, "printed": 19})
        self.assertEqual(self.lookup["[2026] UKSC 3"]["19"], {"page": 8, "printed": 7})

    def test_only_the_contents_list_creates_different_possible_pages(self):
        pairs = {}
        for case in self.geometry["records"]:
            markers = verify.candidates(case["pages"])
            for n, possible in enumerate(verify.options(markers), 1):
                pages = sorted({m[0] for m in possible})
                if len(pages) > 1:
                    self.assertEqual(case["citation"], "[2025] UKSC 33")
                    pairs[n] = pages
        self.assertEqual(pairs, {1: [3, 6], 2: [3, 6], 3: [3, 6], 4: [3, 7],
                                 5: [4, 7], 6: [4, 8], 7: [5, 8]})
        self.assertEqual([self.lookup["[2025] UKSC 33"][str(n)]["page"] for n in pairs],
                         [6, 6, 6, 7, 7, 8, 8])

    def test_all_thresholds_between_13_point_1_and_18(self):
        # At the endpoints both sequences have full length and identical, unique pages.
        # Every intermediate sequence is a subset of the first and contains the second.
        for case in self.geometry["records"]:
            markers = verify.candidates(case["pages"])
            expected = [r["page"] for r in self.lookup[case["citation"]].values()]
            for threshold in (131, 180):
                stream = [m for m in markers if verify.layout(m, threshold)]
                self.assertEqual([verify.page_only(opts) for opts in verify.options(stream)], expected)

    def test_thresholds_on_either_side_break_the_rule(self):
        def pages(cite, threshold):
            case = next(r for r in self.geometry["records"] if r["citation"] == cite)
            stream = [m for m in verify.candidates(case["pages"]) if verify.layout(m, threshold)]
            return [{m[0] for m in group} for group in verify.options(stream)]

        hopcraft = pages("[2025] UKSC 33", 130)
        self.assertEqual(hopcraft[0], {3, 6})
        self.assertTrue(all(len(p) == 1 for p in hopcraft[1:]))
        self.assertEqual(len(pages("[2024] UKSC 4", 180)), 149)
        self.assertEqual(len(pages("[2024] UKSC 4", 181)), 8)
        self.assertEqual(self.lookup["[2024] UKSC 4"]["9"], {"page": 4, "printed": 2})

    def test_no_footer_fallback_or_heading_substitution(self):
        def changed():
            first = deepcopy(self.geometry["records"][0])
            return {"records": [first] + self.geometry["records"][1:]}

        data = changed()
        first = data["records"][0]
        first["pages"][2][0].clear()
        with self.assertRaisesRegex(ValueError, "No printed label"):
            verify.locate(data, self.receipts, self.rivals)
        wrong = deepcopy(self.rivals)
        wrong["24.1.1"][0][-1], wrong["24.1.1"][1][-1] = "paragraph", "heading"
        with self.assertRaisesRegex(ValueError, "Rendered selection"):
            verify.locate(self.geometry, self.receipts, wrong)

    def test_case_digest_and_order(self):
        records = self.geometry["records"]
        for bad in (records[1:], [dict(records[0], sha256="0" * 64)] + records[1:],
                    [records[1], records[0]] + records[2:]):
            with self.assertRaises(ValueError):
                verify.locate({"records": bad}, self.receipts, self.rivals)

    def test_same_totals_do_not_protect_individual_links(self):
        source = verify.read(verify.HERE.parent / "editions/observations.json.xz", verify.EDITIONS)
        selected = verify.read(verify.HERE.parent / "locations/results.json", verify.PINS)["records"]
        result = deepcopy(self.result)
        first = result["records"][0]["paragraphs"]
        first["1"], first["12"] = first["12"], first["1"]
        self.assertEqual(result["counts"], self.result["counts"])
        with self.assertRaisesRegex(ValueError, "Different edition start"):
            verify.compare(result, source, selected)
        selected[0]["pins"][0]["printed"] += 1
        with self.assertRaisesRegex(ValueError, "Different selected page"):
            verify.compare(self.result, source, selected)


class Attachments(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.output = verify.study(include_supplement=True)
        cls.extra = cls.output["sequences"]
        cls.divisions = verify.read(verify.HERE / "divisions.json", verify.secondary.DIVISIONS)
        cls.sources = verify.read(verify.HERE / "outside.json.xz", verify.secondary.OUTSIDE)
        cls.cases = {r["citation"]: r for r in verify.read(
            verify.HERE / "geometry.json.xz", verify.GEOMETRY)["records"]}

    def test_replay_detached_material(self):
        for name in ("appendix", "sequences"):
            self.assertEqual(verify.pack(self.output[name]), (verify.HERE / f"{name}.json").read_bytes())
        self.assertEqual(self.extra["counts"], dict(pdf_runs=6, aligned_runs=1, web_extras=1147,
                                                   web_runs=96, web_judgments=48, web_numbers=316,
                                                   attachments=14, pdf_heads=34, web_heads=17))
        self.assertEqual([len(g["entries"]) for g in self.extra["pdf"]], [33, 7, 6, 9, 3, 2])
        self.assertEqual([self.extra["pdf"][0]], self.extra["aligned"])

    def test_first_appendix_label_would_misroute_main_476(self):
        main = next(r for r in self.output["results"]["records"] if r["citation"] == verify.secondary.CASE)
        appendix = self.output["appendix"]["paragraphs"]
        self.assertEqual(appendix["1"], dict(page=124, printed=123, html_number=476, block=894))
        self.assertEqual(appendix["33"], dict(page=133, printed=132, html_number=33, block=966))
        self.assertEqual(len(appendix), 33)
        self.assertEqual(main["paragraphs"]["476"], dict(page=135, printed=134))

    def test_footers_on_annexes_and_map(self):
        missing = [r["citation"] for r in self.divisions if r["printed"] is None]
        self.assertEqual(missing, ["[2026] UKSC 38"])
        self.assertEqual(sum(r["citation"] == "[2026] UKSC 16" for r in self.divisions), 2)
        bad = deepcopy(self.divisions)
        bad[-1]["printed"] = bad[-1]["page"] - 1
        with self.assertRaisesRegex(ValueError, "division"):
            verify.secondary.validate_divisions(bad, self.sources, self.cases, verify.frame())

    def test_secondary_cannot_cross_a_main_label(self):
        data = [[10, 1], [12, 2], [15, 3], [17, 4], [20, 3]]
        runs = list(verify.secondary.html_runs(data, [2, 14, 19]))
        self.assertEqual(runs, [dict(after=1, entries=data[:2]), dict(after=2, entries=data[2:4])])
        with self.assertRaisesRegex(ValueError, "Main paragraph"):
            list(verify.secondary.html_runs(data, [2, 15, 19]))

    def test_secondary_alignment_requires_openings_on_the_same_page(self):
        alt = deepcopy(self.extra["aligned"][0]["entries"])
        alt[0][0] += 1
        cite = verify.secondary.CASE
        supplement = next(r for r in self.sources if r["citation"] == cite)
        with self.assertRaisesRegex(ValueError, "Appendix"):
            verify.secondary.case_appendix(alt, supplement, verify.frame()[cite], self.cases[cite])
