"""Focused regression tests. The exhaustive comparison lives in verify.py."""

import csv
import gzip
import re
import unittest
from hashlib import sha256

from case_sources import HERE, KEYS, extract, read, references, sources
from enumeration import (
    BLOCKS,
    compressed_families,
    evaluate,
    interactive,
    minimal_certificate,
    uncertain_ranges,
)
from mutants import witnesses


class RecordTests(unittest.TestCase):
    def test_every_lookup_key_has_at_least_one_result(self):
        lookup = interactive()
        self.assertEqual(len(lookup["rows"]), 27)
        self.assertTrue(all(lookup["rows"].values()))
        self.assertEqual(lookup, read(HERE / "interactive.json"))

    def test_table_matches_every_printed_example(self):
        article = (HERE / "essay.md").read_text()
        block = article.split("| First year | Middle nine | Final year |", 1)[1]
        rows = block.split("\n\n", 1)[0].splitlines()[2:]
        wording = {
            ("split",): "B only",
            ("split", "both"): "B only, or both",
            ("neither", "both"): "Neither, or both",
            ("both",): "Both",
            ("neither", "split", "both"): "All three answers",
        }
        lookup = interactive()["rows"]
        self.assertEqual(len(rows), 5)
        for line in rows:
            *facts, text = [part.strip() for part in line.strip("|").split("|")]
            key = "".join({"Yes": "Y", "No": "N", "Unknown": "?"}[x] for x in facts)
            self.assertEqual(text, wording[tuple(lookup[key])])

    def test_all_deletions_on_three_labels(self):
        counts = compressed_families()
        self.assertEqual(counts["catalogue_pairs"], 5103)
        self.assertEqual(counts["comparisons"], 137781)
        self.assertEqual(counts["safe"] + counts["unsafe"], counts["comparisons"])

    def test_shared_middle_is_one_fact(self):
        self.assertEqual(evaluate(*BLOCKS, "Y?Y"), 5)
        self.assertEqual(interactive()["rows"]["Y?Y"], ["neither", "both"])

    def test_endpoints_with_middle_known(self):
        self.assertEqual(evaluate(*BLOCKS, "YYN"), 2)
        self.assertEqual(evaluate(*BLOCKS, "NYY"), 4)
        self.assertEqual(evaluate(*BLOCKS, "?Y?"), 7)

    def test_exactly_one_span_excludes_disagreement(self):
        self.assertEqual(evaluate(tuple(range(10)), (), "?" * 10), 5)

    def test_truncating_possession_changes_the_question(self):
        self.assertEqual(evaluate(*BLOCKS, "YYN"), 2)
        self.assertEqual(evaluate(BLOCKS[0], (), "YYN"), 1)

    def test_disjoint_spells_do_not_create_a_complete_span(self):
        self.assertEqual(evaluate(tuple(range(1, 11)), [tuple(range(10))], "YYYYYYNYYYY"), 1)

    def test_repeated_label_not_independent(self):
        self.assertEqual(evaluate((1, 1), [(1,)], "N?"), 5)

    def test_irreducible_requires_no_smaller_eligible_span(self):
        last, earlier = (2,), ((0, 1), (1,))
        self.assertFalse(minimal_certificate(last, earlier, "YYN"))
        self.assertTrue(minimal_certificate(last, earlier, "?YN"))

    def test_redundant_final_failure(self):
        self.assertFalse(minimal_certificate((1, 2), ((0,),), "YNN"))
        self.assertTrue(minimal_certificate((1, 2), ((0,),), "Y?N"))

    def test_one_permanent_loss_cannot_be_filled_in_independently(self):
        counts = uncertain_ranges()
        self.assertEqual(counts, {"ranges": 3056, "possible": 2150, "certain": 680})

    def test_changed_mutation_site_is_detected(self):
        original = (HERE / "Boundary.lean").read_text()
        with self.assertRaisesRegex(ValueError, "Changed mutation site"):
            witnesses(original.replace("let allSpans := last :: others", "let allSpans := others"))


class SourceTests(unittest.TestCase):
    def setUp(self):
        self.key = KEYS[0]
        file = HERE / "evidence" / (self.key.replace("/", "-") + ".xml.gz")
        self.raw = gzip.decompress(file.read_bytes())

    def test_wrong_digest(self):
        with self.assertRaisesRegex(ValueError, "Changed receipt"):
            extract(self.raw, self.key, "0" * 64)

    def test_wrong_date_with_valid_file_digest(self):
        with self.assertRaisesRegex(ValueError, "Wrong XML"):
            extract(self.raw, KEYS[1], sha256(self.raw).hexdigest())

    def test_ambiguous_anchor(self):
        raw = self.raw.replace(
            b'id="schedule-6-paragraph-5-4-d"', b'id="schedule-6-paragraph-5-4-c"'
        )
        with self.assertRaisesRegex(ValueError, "Missing or duplicate"):
            extract(raw, self.key, sha256(raw).hexdigest())

    def test_bad_eviction_summary(self):
        raw = self.raw.replace(b"on the day before his eviction", b"on the day of his eviction")
        with self.assertRaisesRegex(ValueError, "Recheck"):
            extract(raw, self.key, sha256(raw).hexdigest())

    def test_follow_up_keeps_the_earlier_ruling_open(self):
        with (HERE.parent / "judgments/absence/review.tsv").open(newline="") as fp:
            readings = [
                row
                for row in csv.DictReader(fp, delimiter="\t")
                if row["citation"] == "[2025] UKSC 7"
            ]
        self.assertEqual([r["reading"] for r in readings], ["uncertain"])
        self.assertIn("**uncertain**", (HERE / "essay.md").read_text())

    def test_source_coverage_and_article_pinpoints(self):
        receipts = sources()
        article = (HERE / "essay.md").read_text()
        self.assertEqual(len(re.findall("^# ", article, re.MULTILINE)), 1)
        for key in KEYS:
            self.assertIn("https://www.legislation.gov.uk/" + key, article)
        judgment = receipts["judgment"]
        for edition in ("html", "pdf"):
            self.assertIn(judgment[edition]["url"], article)
        self.assertEqual(
            judgment["statutory_quotation_sha256"], receipts["legislation"]["clause_sha256"]
        )
        for ref in references().values():
            self.assertIn(ref["url"], article)
        for link in (
            "judgments.html",
            "decisions.html#uksc-2025-7",
            "downloads/Boundary.lean",
            "downloads/boundary.json",
        ):
            self.assertIn(f"]({link})", article)


if __name__ == "__main__":
    unittest.main()
