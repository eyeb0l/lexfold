"""Offline controls, including synthetic article and physical-page text."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import locate
import verify


class Published(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = verify.cohort()
        cls.register = verify.load(verify.HERE / "results.json")

    def test_replay(self):
        data = verify.check(self.cases, self.register)
        summary = data["summary"]
        self.assertEqual([summary[k] for k in ("judgments", "readings", "occurrences", "distinct",
                                              "shared", "paper_focus_verified", "web_focus_anchors",
                                              "repeated_numbers")], [130, 260, 1593, 1085, 508, 130, 0, 25])
        self.assertEqual(summary["physical_minus_printed"]["all"], {"0": 113, "1": 940, "2": 32})
        self.assertEqual(data["errors"], [])

    def test_missing_duplicate_or_substituted_judgment(self):
        for kind in ("missing", "duplicate", "transposed"):
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                data = deepcopy(self.register)
                rows = data["records"]
                if kind == "missing":
                    rows.pop()
                elif kind == "duplicate":
                    rows[1] = rows[0]
                else:
                    rows.reverse()
                verify.check(self.cases, data)

    def test_reduced_stream_or_display_tamper(self):
        for key, value in (("number", 63), ("page", 21), ("printed", 18), ("opening", 150),
                           ("by", "both"), ("block", 94), ("witness", "b" * 64),
                           ("fragment", "#judgment-details"), ("other_pages", [3])):
            with self.subTest(field=key), self.assertRaises(ValueError):
                data = deepcopy(self.register)
                data["records"][0]["pins"][0][key] = value
                verify.check(self.cases, data)

    def test_wrong_summary_focus_or_links(self):
        for key, value in (("paper_focus", 120), ("web_focus", 123), ("reported_page", 36),
                           ("pdf", "https://wrong.invalid"), ("paragraph_anchors", 1),
                           ("details_ids", True)):
            with self.subTest(field=key), self.assertRaises(ValueError):
                data = deepcopy(self.register)
                data["records"][0][key] = value
                verify.check(self.cases, data)
        data = deepcopy(self.register)
        data["summary"]["occurrences"] -= 1
        with self.assertRaises(ValueError):
            verify.check(self.cases, data)

    def test_recorded_page_disagreement_is_visible(self):
        case = deepcopy(self.cases[0])
        case["paper"]["page"] -= 1
        row = verify.serialise(case, verify.reduced(self.register["records"][0]))
        result = verify.project([row])
        self.assertEqual(row["reported_page"], 36)
        self.assertEqual(result["errors"], [dict(citation="[2024] UKSC 1", number=121,
                                                 reported_page=36, observed_page=37)])
        self.assertEqual(result["summary"]["paper_focus_verified"], 0)

    def test_recomputed_proofs_cannot_replace_observations(self):
        data = deepcopy(self.register)
        row = data["records"][0]
        row["pins"][0]["block"] -= 1
        data["records"][0] = verify.serialise(self.cases[0], verify.reduced(row))
        with self.assertRaisesRegex(ValueError, "Changed source observations"):
            verify.check(self.cases, data)

    def test_mismatch_between_pdf_readers(self):
        observation = list(verify.reduced(self.register["records"][0]))
        observation[-1] = deepcopy(observation[-1])
        observation[-1][0][1] += 1
        with self.assertRaisesRegex(ValueError, "PDF readers disagree"):
            verify.serialise(self.cases[0], observation)

    def test_wrong_receipt_and_other_docket(self):
        c = self.cases[0]
        pdf = verify.load(verify.STUDY / "papers.json")["documents"][c["pdf"]["citation"]]
        for key, value in (("case", "UKSC/2099/9999"), ("receipt", self.cases[1]["article"]["receipt"])):
            with self.subTest(key=key), self.assertRaises(ValueError):
                verify.receipts(c["html"], c["pdf"], {**c["article"], key: value}, pdf)

    def test_competing_locations(self):
        def pinpoint(citation, number):
            row = next(r for r in self.register["records"] if r["citation"] == citation)
            return next(p for p in row["pins"] if p["number"] == number)
        concurrence = pinpoint("[2024] UKSC 36", 476)
        self.assertEqual([concurrence[k] for k in ("block", "page", "printed", "other_blocks")],
                         [994, 135, 134, [894]])
        quoted = pinpoint("[2025] UKSC 41", 77)
        self.assertEqual((quoted["page"], quoted["other_pages"]), (29, [12]))
        triple = pinpoint("[2026] UKSC 30", 4)
        self.assertEqual((triple["block"], triple["other_blocks"]), (8, [21, 69]))


class SourceControls(unittest.TestCase):
    def test_wrong_original_and_duplicate_key(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "example"
            path.write_bytes(b'{"page":2,"page":3}')
            with self.assertRaisesRegex(ValueError, "Repeated JSON field"):
                verify.load(path)
            with self.assertRaisesRegex(ValueError, "Changed file"):
                verify.load(path, "0" * 64)
            with self.assertRaisesRegex(ValueError, "Wrong bytes"):
                locate.original(path.parent, {"file": path.name, "sha256": sha256(b"other").hexdigest()})

    def test_heading_quotation_and_ambiguous_runs(self):
        self.assertEqual(locate.choose(["1. Title", "1. Body", "1. Quotation"],
                                       ["bold", "p", "br"], [1]), {1: 2})
        self.assertEqual(locate.choose(["3. List", "9. Body", "3. Text", "4. Next"],
                                       ["p"] * 4, [3]), {3: 3})
        with self.assertRaisesRegex(ValueError, "competing"):
            locate.choose(["3. List", "4. More", "3. Text", "4. Next"], ["p"] * 4, [3])

    def test_duplicate_section_and_unexpected_paragraph_anchor(self):
        def fragment(para, heading=""):
            doc = locate.Article()
            doc.feed('<article><h2 id="judgment-details">Details</h2>'
                     '<p id="neutral-citation-number">Example</p>'
                     '<h3 id="judgment-details">Details</h3>' + heading + para + '</article>')
            doc.close()
            return doc.fragment(3)
        self.assertEqual(fragment("<p>1. Text</p>"), "#neutral-citation-number")
        self.assertEqual(fragment("<p>1. Text</p>", '<h2 id="hilary-term">Term</h2>'), "#hilary-term")
        with self.assertRaisesRegex(ValueError, "anchors"):
            fragment('<p id="p1">1. Text</p>')
        with self.assertRaisesRegex(ValueError, "anchor"):
            fragment('<div id="p1"><p>1. Text</p></div>')
        with self.assertRaisesRegex(ValueError, "anchors"):
            fragment('<p><a name="p1"></a>1. Text</p>')
        with self.assertRaisesRegex(ValueError, "repeated"):
            fragment('<p>1. Text</p>', '<h2 id="neutral-citation-number">Repeated</h2>')

    def test_page_replay_rejects_wrong_number_context_opening_and_cover(self):
        case = {"pdf": {"citation": "[2025] UKSC 9"}, "pages": 4}
        context = "abcde" * 50
        opening = "payload" * 4
        pages = ["[2025] UKSC 9", "Cover details", "Page 2\n" + context + "\n7. " + opening,
                 "Page 3\nOther text"]
        target = locate.witness(context + "7" + opening, len(context), 7, len(opening))
        html = [[7, 9, len(opening), target, []]]
        self.assertEqual(locate.pdf_stream(pages, case, html)[0][:3], [7, 3, 2])
        for old, new in (("7.", "8."), ("abcde", "abcdf"), ("payload", "changed"),
                         ("UKSC 9", "UKSC 8"), ("Page 2", ""), ("Page 2", "Page 2\nPage 4")):
            with self.subTest(change=(old, new)), self.assertRaises(ValueError):
                locate.pdf_stream([p.replace(old, new) for p in pages], case, html)
        pages[-1] = pages[2].replace("Page 2", "Page 3")
        with self.assertRaisesRegex(ValueError, "candidates"):
            locate.pdf_stream(pages, case, html)


if __name__ == "__main__":
    unittest.main()
