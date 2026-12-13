"""Regression tests for the frozen source and inference checks. No network or Lean needed."""

from copy import deepcopy
import re
import unittest

from documents import DOCUMENTS, EVIDENCE, HERE, OBSERVATIONS, read, validate_receipts
from readings import FULL, analyse, marks, possibilities, subsets, supported, window
from source_audit import documents, evidence, load_xml, provision, statutory_claims
from verify import results, statements


class AuthorityTests(unittest.TestCase):
    def setUp(self):
        self.manifest = read(EVIDENCE / "manifest.json")
        self.sources = read(DOCUMENTS)
        self.obs = read(OBSERVATIONS)

    def test_missing_earlier_version(self):
        del self.manifest["nia/2016/18/section/306/enacted"]
        with self.assertRaisesRegex(ValueError, "missing provision"):
            load_xml(self.manifest)

    def test_wrong_locator(self):
        key = "nia/2016/18/section/289/2026-12-01"
        self.manifest[key]["url"] = self.manifest[key]["url"].replace("/289/", "/288/")
        with self.assertRaisesRegex(ValueError, "Locator mismatch"):
            load_xml(self.manifest)

    def test_changed_receipt(self):
        self.manifest["nisr/2019/190/made"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "Digest mismatch"):
            load_xml(self.manifest)

    def test_reworded_definition(self):
        roots = load_xml(self.manifest)
        p = provision(roots["nia/2016/18/section/306"], "section-306-1")
        node = next(x for x in p.iter() if "Article 5(1)" in (x.tail or x.text or ""))
        if "Article 5(1)" in (node.tail or ""):
            node.tail = node.tail.replace("Article 5(1)", "Article 5(4)")
        else:
            node.text = node.text.replace("Article 5(1)", "Article 5(4)")
        with self.assertRaisesRegex(ValueError, "Convention definition"):
            statutory_claims(roots)

    def test_duplicate_reference(self):
        roots = load_xml(self.manifest)
        parent = roots["ukpga/2005/4/section/41"]
        parent.append(deepcopy(provision(parent, "section-41-3")))
        with self.assertRaisesRegex(ValueError, "found 2"):
            statutory_claims(roots)

    def test_omitted_commencement_qualification(self):
        roots = load_xml(self.manifest)
        provision(roots["nisr/2019/163"], "article-3").clear()
        with self.assertRaisesRegex(ValueError, "Expected one article-3"):
            statutory_claims(roots)

    def test_swapped_source_host(self):
        self.sources["reference"]["url"] = (
            "https://supremecourt.uk.example.org/judgment"
        )
        with self.assertRaisesRegex(ValueError, "Invalid receipt"):
            validate_receipts(self.sources)

    def test_incomplete_screen(self):
        self.obs["matches"].pop(1)
        with self.assertRaisesRegex(ValueError, "both cross-court screens"):
            documents(self.sources, self.obs)

    def test_wrong_pdf_page(self):
        self.obs["matches"][-1]["page"] = 70
        with self.assertRaisesRegex(ValueError, "both cross-court screens"):
            documents(self.sources, self.obs)

    def test_changed_consent_question(self):
        self.obs["codes"][1]["questions_at_2_6"] = 2
        with self.assertRaisesRegex(ValueError, "questions changed"):
            documents(self.sources, self.obs)

    def test_list_order_is_part_of_the_claim(self):
        self.obs["codes"][1]["items_casefolded_sha256"].reverse()
        with self.assertRaisesRegex(ValueError, "questions changed"):
            documents(self.sources, self.obs)

    def test_unexpected_pdf_receipt(self):
        self.sources["reference"]["sha256"] = "a" * 64
        with self.assertRaisesRegex(ValueError, "same edition"):
            documents(self.sources, self.obs)


class ReadingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.answers = possibilities()
        cls.record, cls.lines = analyse(evidence())

    def test_preserved_and_reserved_are_different(self):
        short = FULL - {"reserved"}
        self.assertEqual(supported(short, self.answers), supported(FULL, self.answers))
        self.assertNotEqual(marks(short), marks(FULL))

    def test_p_is_always_free(self):
        for s in subsets(FULL):
            ids = supported(s, self.answers)
            self.assertTrue(ids)
            self.assertEqual({i ^ 8 for i in ids}, set(ids))

    def test_only_one_way(self):
        question = {"bridge", "overrule"}
        rows = [self.answers[i] for i in supported(question, self.answers)]
        self.assertFalse(any(a["unchanged"] for a in rows))
        self.assertEqual({a["competent"] for a in rows}, {True, False})

    def test_indirect_change(self):
        s = {"bridge", "minister"}
        self.assertFalse(marks(s)["express_overruling"])
        self.assertFalse(
            any(self.answers[i]["unchanged"] for i in supported(s, self.answers))
        )

    def test_identical_coverage_needs_a_second_mark(self):
        retained = [
            s
            for s in subsets(FULL)
            if supported(s, self.answers) == supported(FULL, self.answers)
        ]
        self.assertEqual(len(retained), 22)
        self.assertEqual(sum(marks(s) == marks(FULL) for s in retained), 10)
        # Eleven of the 22 selections preserve the reservation alone.
        self.assertEqual(sum(marks(s)["express_reservation"] for s in retained), 11)

    def test_equal_counts_hide_different_omissions(self):
        pages = self.record["sensitivity"]["matching_pdf_pages"]
        nearby = self.record["windows"][1]
        self.assertEqual(pages["pages"], [21, 27, 65, 71])
        self.assertEqual(pages["completions"], nearby["completions"])
        self.assertEqual(
            (pages["answers"]["meg"], nearby["answers"]["meg"]), (None, False)
        )
        self.assertEqual(
            (pages["answers"]["ready"], nearby["answers"]["ready"]), (False, None)
        )

    def test_split_summary(self):
        result = self.record["sensitivity"]["split_summary"]
        self.assertEqual(
            (
                result["selections"],
                result["same_answers"],
                result["same_answers_and_marks"],
            ),
            (512, 42, 18),
        )

    def test_minimal_sets(self):
        for key, match_marks in (
            ("minimal_for_answers", False),
            ("minimal_for_answers_and_marks", True),
        ):
            for selection in self.record[key]:
                target = supported(FULL, self.answers)
                self.assertEqual(supported(selection, self.answers), target)
                for smaller in subsets(selection):
                    if len(smaller) < len(selection):
                        self.assertTrue(
                            supported(smaller, self.answers) != target
                            or (match_marks and marks(smaller) != marks(FULL))
                        )

    def test_query_radius(self):
        matches = [53, 74, 187, 205, 207]
        expected = {"summary", "overrule", "reserved"}
        self.assertEqual(window(matches, 0), expected)
        self.assertEqual(window(matches, 1), expected | {"second", "minister"})
        self.assertEqual(window(matches, 2), FULL - {"bridge"})
        for value in (-1, True, 0.5):
            with self.assertRaisesRegex(ValueError, "radius"):
                window(matches, value)

    def test_multi_paragraph_record_needed_whole(self):
        self.assertNotIn("bridge", window([41], 0))
        self.assertIn("bridge", window([41], 1))

    def test_no_implied_passage(self):
        with self.assertRaisesRegex(ValueError, "Unknown passage"):
            supported({"invalid"}, self.answers)

    def test_missing_lock(self):
        locks = (HERE / "Locks.lean").read_text()
        with self.assertRaisesRegex(ValueError, "statement lock"):
            statements(
                (HERE / "Liberty.lean").read_text(),
                locks.replace("splitSummary", "other"),
            )

    def test_offline_record(self):
        data = results()
        self.assertEqual(data, read(HERE / "results.json"))
        essay = (HERE / "essay.md").read_text(encoding="utf-8")
        pages = read(OBSERVATIONS)["pdf_pages_sha256"]
        for key, receipt in data["sources"]["documents"].items():
            self.assertIn(receipt["url"], essay)
            if key in pages:
                starts = re.findall(re.escape(receipt["url"]) + r"#page=(\d+)", essay)
                self.assertTrue(starts)
                self.assertLessEqual(set(starts), pages[key].keys())


if __name__ == "__main__":
    unittest.main()
