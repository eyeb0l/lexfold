"""Synthetic text cases and damage tests on the sealed, text-free observations."""
from __future__ import annotations

from copy import deepcopy
import csv
from io import StringIO
import re
import unittest

from phrases import comparison, forward, movement, read, scan
import verify as study


def matches(text):
    return scan([(1, text)])[0]


class DirectionGrammar(unittest.TestCase):
    def test_lists_keep_printed_numbers_only_and_mask_subitems(self):
        result = matches("PARAS. [5](2)(iii), 6, and 9–12 above")
        code = result[0][0][3]
        self.assertEqual(code, "P. [5](x)(x), 6, + 9–12 <")
        self.assertEqual(read(code), ("paras", [5, 6, 9, 12], "above"))
        code = matches("paragraphs 1-3, 3 & 7 or [8] to 12 below")[0][0][3]
        self.assertEqual(read(code), ("paragraphs", [1, 3, 3, 7, 8, 12], "below"))

    def test_incomplete_numbers_and_unrelated_words_fail(self):
        examples = [
            "paragraph 7.2 above", "para 12345 above", "para 12a below",
            "paras 7, 10(i)–(iii) above", "paragraph 4 of this report above",
            "para [7 above", "para 8] below", "paras 4 and below",
            "paragraph 4 aboveboard", "subparagraph 4 above", "para 4 BElow9",
            "section 8 below", "[para] 5 below", "§ 9 above", "para 9 1 above",
        ]
        for example in examples:
            with self.subTest(example):
                self.assertEqual([], matches(example)[0])

    def test_tail_is_a_separate_control(self):
        hits, tails, count, other = matches("above, section 16 above, para [8] above, 4 below.")
        self.assertEqual((1, 2, 4, 0), (len(hits), len(tails), count, len(other)))

    def test_nfkc_page_turn_and_span_boundary(self):
        chunks = [(5, "Note para\u00adgraphs ［２］–"), (6, ""), (7, "[4],\nbelow")]
        data, _ = scan(chunks)
        self.assertEqual(data[0][0][1:4], [5, 7, "G [2]– [4], >"])
        self.assertFalse(matches(chunks[0][1])[0])
        self.assertFalse(matches(chunks[-1][1])[0])

    def test_reverse_can_share_a_direction(self):
        hits, tails, total, reverse = matches("para 13 above (para 27)")
        self.assertEqual((1, [], 1, 1), (len(hits), tails, total, len(reverse)))
        self.assertEqual(read(reverse[0][3], True), ("para", [27], "above"))
        for text in ("above para 5", "below (7)", "below (paragraph 7 and discussion)"):
            self.assertFalse(matches(text)[3])

    def test_quotation_does_not_erase_a_hit(self):
        sample = "“First para 1 above [see para 6 below].” Then para 3 below and “more”."
        self.assertEqual([True, True, False], [m[4] for m in matches(sample)[0]])
        self.assertFalse(matches("“para 2 below")[0][0][4])

    def test_follow_up_keeps_later_ordinal(self):
        sample = "Set out in para 1 above. Now set out, at para 7 below and set out in full in para 9 below."
        self.assertEqual(forward(sample), [2, 3])

    def test_movement_tests_only_main_numbers(self):
        self.assertEqual(["absent", "as_stated", "same", "opposite", "absent"],
                         [movement(3, t, 4, "above") for t in [0, 1, 3, 4, 5]])
        self.assertEqual(["opposite", "same", "as_stated"],
                         [movement(3, t, 4, "below") for t in [1, 3, 4]])

    def test_only_actual_space_splits_are_accepted(self):
        first = "The para 32 above and para 32 above."
        self.assertEqual(comparison(first, "The para 3 2 above and para 32 above."), [[1, ["digits"]]])
        self.assertEqual(comparison(first, "The para 32 above and pa ra 32 above."), [[2, ["label"]]])
        self.assertEqual(comparison(first, "The para 32 ab ove and para 32 above."), [[1, ["direction"]]])
        for second in ("The para 31 above and para 32 above.", "The para 32 above.",
                       first + " para 5 below", "The para 3/2 above and para 32 above."):
            with self.subTest(second), self.assertRaises(ValueError):
                comparison(first, second)

    def test_malformed_structural_code_is_not_printed(self):
        for code in ("p. [2] above", "P (3) <", "P 2 + 3 ><", "p 12345 <", "p 2(iii) >"):
            with self.subTest(code), self.assertRaises(ValueError):
                read(code)


class SealedStudy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases, cls.records = study.frame()
        cls.data = study.editions.unpack((study.HERE / "phrases.json.xz").read_bytes())
        cls.report, cls.entries = study.verify(cls.cases, cls.records, cls.data)
        cls.notes = study.editions.prior.load(study.HERE / "readings.json")
        cls.review = study.editions.prior.load(study.HERE / "review.json")

    def test_rebuild_published_counts(self):
        self.assertEqual(study.render(self.report), (study.HERE / "results.json").read_bytes())
        for name, expected in {"all": (130, 116, 1364, 1766, 1740, 1757, 8),
                               "2024": (43, 36, 455, 562, 555, 560, 2),
                               "2025": (49, 45, 493, 651, 640, 649, 2),
                               "2026": (38, 35, 416, 553, 545, 548, 4),
                               "without_known": (129, 115, 1351, 1750, 1724, 1742, 7)}.items():
            group = self.report["groups"][name]
            web = group["primary"]["html"]
            self.assertEqual(web, group["primary"]["pdfium"])
            self.assertEqual(expected, (group["judgments"], web["judgments"], web["phrases"],
                                        web["numbers"], web["pairs"], web["as_stated"], web["flagged"]))

    def test_first_phrases_and_supplement(self):
        group = self.report["groups"]["all"]
        self.assertEqual(group["first"], {"phrases": 116, "numbers": 141,
                                         "outcomes": {"supported": 108, "external": 7, "wrong": 1}})
        self.assertEqual(group["quotation"], {"phrases": 28, "external": 24, "insertion": 4})
        self.assertEqual(group["forward"], 13)
        self.assertEqual(group["reverse"]["html"]["numbers"], 22)
        self.assertEqual(group["primary"]["reader_breaks"], {"digits": 18, "label": 7, "direction": 1})
        self.assertEqual(group["unmatched_tails"], {"html": 65, "pdfium": 65, "pypdf": 90})
        self.assertEqual(self.notes["24.24.18.1"]["result"], "wrong")
        headings = self.report["cases"][23]["headings"]
        self.assertEqual([(r[0], r[1], r[4]) for r in headings[:3]], [(2, 52, 17), (3, 52, 17), (4, 52, 19)])

    def test_export_preserves_sequences_and_both_editions(self):
        output = StringIO()
        study.inventory(self.entries, output)
        rows = list(csv.DictReader(StringIO(output.getvalue())))
        self.assertEqual(len(rows), 1378)
        self.assertEqual(len(set((r["grammar"], r["id"]) for r in rows)), len(rows))
        changed = [r for r in rows if r["html"] != r["pdfium"]]
        self.assertEqual({int(r["source"]) for r in changed}, {25, 90, 108, 120})
        self.assertTrue(all(r["citation"] == study.KNOWN and r["html"] == "116"
                            and r["pdfium"] == r["pypdf"] == "117" for r in changed))
        self.assertEqual(sum(not r["pypdf"] for r in rows), 26)
        self.assertEqual([r["id"] for r in rows if r["pages"] == "52 53"], ["24.22.135.1"])

    def test_flags_distinguish_other_texts_and_a_subitem(self):
        rows = [r for c in self.entries for r in c["primary"]]
        flagged = {r["id"]: study.outcomes(r, "html") for r in rows
                   if set(study.outcomes(r, "html")) != {"as_stated"}}
        external = {k: values for k, values in flagged.items() if k in self.review["external"]}
        self.assertEqual((6, 7), (len(external), sum(map(len, external.values()))))
        self.assertEqual(external["26.27.192.2"], ["opposite", "opposite"])
        self.assertEqual(set(flagged) - set(external), {"24.22.50.1", "26.13.79.1"})
        self.assertEqual(flagged["26.13.79.1"], ["same", "as_stated"])
        self.assertNotIn("24.24.18.1", flagged)

    def test_repeated_directions_do_not_create_unique_pairs(self):
        first = dict(citation="[2000] CASE 1", source=7, direction="above", html=[2, 2, 4], last=20)
        repeated = dict(first, html=[4])
        other = dict(first, citation="[2000] CASE 2", html=[4])
        counts = study.numbers([first, repeated, other], "html")
        self.assertEqual((3, 5, 3), (counts["phrases"], counts["numbers"], counts["pairs"]))

    def test_reading_note_links_match_receipts(self):
        court = {case["html"]["url"]: None for case in self.cases}
        court.update({case["pdf"]["url"]: case["pages"] for case in self.cases})
        other = study.check_copies(self.cases, self.records, self.data)
        court.update({case["other"]: None for case in other["copies"]})
        for path in study.HERE.glob("*.md"):
            for link in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf-8")):
                with self.subTest(file=path.name, link=link):
                    if not link.startswith("https://"):
                        self.assertTrue((path.parent / link).is_file())
                        continue
                    url, _, fragment = link.partition("#")
                    self.assertIn(url, court)
                    if fragment:
                        self.assertRegex(fragment, r"^page=[1-9][0-9]*$")
                        self.assertLessEqual(int(fragment[5:]), court[url])

    def test_spurious_or_lost_heading(self):
        altered = deepcopy(self.data[23])
        altered["headings"][0][1] += 1
        with self.assertRaisesRegex(ValueError, "heading control"):
            study.study_case(self.cases[23], self.records[23], altered)

    def test_digest_catches_undetectable_offset_change(self):
        altered = deepcopy(self.data)
        altered[0]["spans"][0][1][0][0][0] += 1
        with self.assertRaisesRegex(ValueError, "evidence changed"):
            study.verify(self.cases, self.records, altered)

    def test_lost_edition_or_wrong_page(self):
        for field in (1, 2, 3):
            altered = deepcopy(self.data[0])
            altered["spans"][0][field][0][0][1] = 0
            with self.subTest(field), self.assertRaisesRegex(ValueError, "coordinate"):
                study.study_case(self.cases[0], self.records[0], altered)
        with self.assertRaisesRegex(ValueError, "Missing case"):
            study.verify(self.cases, self.records, self.data[:-1])

    def test_lost_review(self):
        with self.assertRaisesRegex(ValueError, "First-phrase"):
            study.audit(self.entries, dict(list(self.notes.items())[1:]), self.review)
        with self.assertRaisesRegex(ValueError, "quotation review"):
            study.audit(self.entries, self.notes, dict(self.review, insertion={}))

    def test_other_case_pages_remain_separate(self):
        extra = study.check_copies(self.cases, self.records, self.data)
        self.assertEqual(study.render(extra), (study.HERE / "copies.json").read_bytes())
        self.assertEqual((23, 31, 3, 480, 2), tuple(extra[k] for k in
                         ("judgments", "pages", "different_articles", "primary", "reverse")))
        moves = [r for r in extra["copies"] if r["blocks"]]
        self.assertEqual([r["citation"] for r in moves], ["[2025] UKSC 29"])
        self.assertEqual(len(moves[0]["blocks"]), 8)
        self.assertEqual(moves[0]["blocks"][0], [212, 389, 388])
        self.assertEqual(self.report["groups"]["all"]["primary"]["html"]["phrases"], 1364)

    def test_copy_digest_covers_positions(self):
        altered = deepcopy(self.data)
        item = next(r for r in altered if r["citation"] == "[2025] UKSC 29")
        entry = next(s for s in item["spans"] if s[0] == 212)
        entry[1][0][0][0] += 1
        with self.assertRaisesRegex(ValueError, "Alternate directions"):
            study.check_copies(self.cases, self.records, altered)

    def test_truncated_or_concatenated_projection(self):
        raw = (study.HERE / "phrases.json.xz").read_bytes()
        for damaged in (raw[:-1], raw + raw):
            with self.assertRaisesRegex(ValueError, "Damaged"):
                study.editions.unpack(damaged)


if __name__ == "__main__":
    unittest.main()
