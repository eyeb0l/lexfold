"""Controls for small joins that materially affect the interpretation."""
from copy import deepcopy
from pathlib import Path
from urllib.parse import urldefrag
import gzip
import re
import unittest

import extract
import statutes
import verify_context as audit

HERE = Path(__file__).resolve().parent


class Extraction(unittest.TestCase):
    def test_numbers_pairs_ranges_breaks_and_unclassified_mentions(self):
        found, other = extract.references([
            (17, [(2, "See above (para 4) and paras 8–10 above. See also below"),
                  (3, "at paragraphs 21 and 24. The proceedings below."),
                  (4, "The section 4 above. The judges met belowdecks.")])])
        self.assertEqual(found, [
            dict(origin=17, word="above", targets=[4], location=2),
            dict(origin=17, word="above", targets=[8, 9, 10], location=2),
            dict(origin=17, word="below", targets=[21, 24], location=3)])
        self.assertEqual({17: 2}, other)

    def test_two_readers_and_both_directions_required(self):
        h = extract.references([(4, [(18, "Para 8 below.")])])
        p = extract.references([(4, [(6, "Para 9 below.")])])
        other = extract.references([(4, [(6, "Para 9 above.")])])
        self.assertEqual([9], extract.join_targets(h, [p, p])["instructions"][0]["pdf"])
        with self.assertRaises(ValueError):
            extract.join_targets(h, [p, other])
        with self.assertRaises(ValueError):
            extract.join_targets(h, [other, other])

    def test_condition_comes_from_dated_statute(self):
        text = gzip.decompress((HERE / "statutes/1.html.gz").read_bytes()).decode()
        self.assertEqual(len(statutes.condition(text)), 175)
        with self.assertRaises(ValueError):
            statutes.condition(text.replace("06/03/2025", "05/03/2025"))
        with self.assertRaises(ValueError):
            statutes.condition(text.replace("(3)\u00a0Subject", "(3)\u00a0If asked, subject"))

    def test_which_of_two_occurrences_is_extra(self):
        def paragraph(*rows):
            return [None] * 22 + [(23, list(enumerate(rows, 1)))]
        h = paragraph("23. (2) a condition", "the answer", "(3) a condition", "a duty")
        p = paragraph("23. (2) a condition the answer", "(3) a duty")
        dropped_first = paragraph("23. (2) the answer", "(3) a condition a duty")
        self.assertEqual([1, 3], extract.quotation(h, [p, p], "acondition")["blocks"])
        for editions in ([dropped_first, dropped_first], [p, dropped_first]):
            with self.assertRaises(ValueError):
                extract.quotation(h, editions, "acondition")


class Register(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases, cls.spans, cls.changes, cls.readings = audit.inputs()
        cls.obs = audit.prior.load(HERE / "observations.json", audit.SEAL)
        cls.topics = audit.prior.load(HERE / "targets.json")
        cls.sources = audit.prior.load(HERE / "sources.json")
        cls.claims = audit.prior.load(HERE / "claims.json")

    def test_source_notes_link_only_to_known_captures_or_named_readings(self):
        external = {row["url"] for row in self.sources.values()}
        known = {r["receipt"]["url"] for r in self.readings}
        docs = audit.prior.load(audit.prior.STUDY / "papers.json")["documents"]
        for cite in self.spans:
            known.update(docs[cite][kind]["url"] for kind in ("case", "document"))
        used = set()
        for note in HERE.glob("*.md"):
            for link in re.findall(r"\]\(([^)]+)\)", note.read_text(encoding="utf-8")):
                path, _ = urldefrag(link)
                if path.startswith("https://"):
                    used.add(path)
                else:
                    self.assertTrue((HERE / path).is_file(), link)
        self.assertTrue(external <= used <= known | external)

    def test_date_table_against_original_receipts_and_file_metadata(self):
        text = (HERE / "versions.md").read_text(encoding="utf-8")
        for case in self.cases:
            cite = case["article"]["citation"]
            if cite not in self.obs["dates"]:
                continue
            line, = [s for s in text.splitlines() if s.startswith(f"| [{cite}](")]
            row = self.obs["dates"][cite]
            d, m, y = row["case_page_label"].split()
            label = f"{y}-{audit.MONTHS.index(m)+1:02d}-{int(d):02d}"
            stamps = [row[k][2:10] for k in ("created", "modified")]
            self.assertEqual(re.findall(r"\d{4}-\d{2}-\d{2}", line),
                             [case["article"]["handed"], label,
                              *(f"{s[:4]}-{s[4:6]}-{s[6:]}" for s in stamps)])
            self.assertIn(case["pdf"]["url"], line)

    def test_decisions_require_coverage_and_evidence(self):
        self.assertEqual(audit.decisions(self.claims, self.changes, self.sources),
                         dict(match=11, context=9, unresolved=3))
        repeated = self.claims[:-1] + self.claims[:1]
        missing = deepcopy(self.claims)
        next(i for i in missing if i["status"] == "match")["evidence"] = []
        for claims in (repeated, missing):
            with self.assertRaises(ValueError):
                audit.decisions(claims, self.changes, self.sources)

    def test_unresolved_reading_cannot_acquire_a_preference(self):
        claims = deepcopy(self.claims)
        next(i for i in claims if i["status"] == "unresolved")["reading"] = "pdf"
        with self.assertRaises(ValueError):
            audit.decisions(claims, self.changes, self.sources)

    def test_quotation_must_match_complete_span(self):
        condition = statutes.archive(self.sources)
        obs = self.obs["quotation"]
        row = self.spans[extract.JR]
        audit.quotation(row, obs, condition)
        with self.assertRaises(ValueError):
            audit.quotation(row, {**obs, "removing_second": obs["removing_first"]}, condition)

    def test_do_not_silently_repair_agreed_targets(self):
        def assess(observed):
            return audit.directions(self.spans[extract.ADOPTION], observed,
                                    self.topics, self.changes)
        observed = deepcopy(self.obs["adoption"])
        report = assess(observed)
        self.assertEqual([25, 90, 108, 120], report["differing_origins"])
        self.assertEqual(report["pdf"]["includes_self"], 1)
        next(r for r in observed["instructions"] if r["origin"] == 111)["pdf"] = [117]
        with self.assertRaises(ValueError):
            assess(observed)

    def test_other_dockets_must_match_receipts_and_selected_span(self):
        variants = deepcopy(self.obs["variants"])
        for broken in (variants[:-1], variants):
            if broken is variants:
                broken[-1]["changes"][-1]["selected"] = "1" * 64
            with self.assertRaises(ValueError):
                audit.alternate_pages(self.cases, self.readings, self.spans, broken)


if __name__ == "__main__":
    unittest.main()
