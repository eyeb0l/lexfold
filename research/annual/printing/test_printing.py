"""Offline failure controls. All mutations happen in memory."""
from copy import deepcopy
import gzip
from unittest import TestCase
from unittest.mock import patch

import catalogue
import paper
import readings as r
import verify as v


class PrintingTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = v.read(catalogue.ARCHIVE)
        cls.rows, cls.acts = v.survey()
        _, cls.xml, _ = v.inventory(cls.rows)

    def test_replay(self):
        result = v.assemble()
        v.compare(result)
        self.assertEqual(result["coverage"]["no_notice_link"], [1, 7, 15])
        self.assertEqual(result["selected_number_checks"], {"agrees": 5, "differs": 2, "unlinked": 2})

    def test_truncated_pages(self):
        with patch.object(v, "read", return_value=self.pages[:-1]):
            with self.assertRaisesRegex(ValueError, "Incomplete page"):
                v.survey()

    def test_scrambled_bill_pages(self):
        with self.assertRaisesRegex(ValueError, "Bad page"):
            catalogue.parse(3, self.pages[1])

    def test_unlinked_notice_does_not_count_as_no_notice(self):
        row = self.pages[1].copy()
        row["final_stage"] = row["final_stage"].replace("class=\"link-icon--pdf\"", "", 1)
        row["final_stage"] = row["final_stage"].replace("<a ", "<span ").replace("</a>", "</span>")
        with self.assertRaisesRegex(ValueError, "publication list"):
            catalogue.parse(2, row)

    def test_act_identity(self):
        row = self.pages[1].copy()
        row["act"] = row["act"].replace("asp/2025/2/", "asp/2025/3/")
        with self.assertRaisesRegex(ValueError, "another Act"):
            catalogue.parse(2, row)

    def test_wrong_publication_date(self):
        row = self.pages[1].copy()
        row["final_stage"] = row["final_stage"].replace("17 July 2025", "17 July 2024")
        with patch.object(v, "read", side_effect=[[*self.pages[:1], row, *self.pages[2:]],
                                                 v.read(v.ANNUAL / "evidence/manifest.json")]):
            with self.assertRaisesRegex(ValueError, "posting date"):
                v.survey()

    def test_missing_pdf(self):
        ledger = v.read(v.LOCAL / "manifest.json")
        ledger.pop("02-passed.pdf")
        with patch.object(v, "read", side_effect=[ledger, {}, {}]):
            with self.assertRaisesRegex(ValueError, "missing parliamentary"):
                v.inventory(self.rows)

    def test_wrong_digest(self):
        name = "02-notice.pdf"
        receipt = v.read(v.LOCAL / "manifest.json")[name]
        receipt["sha256"] = "f" * 64
        with self.assertRaisesRegex(ValueError, "Digest mismatch"):
            v.capture(v.LOCAL, receipt, name, receipt["url"])

    def test_pdf_wrong_number_at_correct_location(self):
        with self.assertRaisesRegex(ValueError, "4\\(2\\)"):
            paper.check_markers("asp2.pdf", 15, "8 New determination of entitlement during appeal " +
                                paper.BRACKET.replace("section 4", "section 5"))

    def test_disagreement_with_act_does_not_count_as_another_edition(self):
        wrong = deepcopy(self.xml["asp2-8.xml"])
        r.by_id(wrong, "section-8-3-b").find(".//{*}Text").text = "different"
        with self.assertRaisesRegex(ValueError, "Inconsistent section"):
            r.parallel(self.xml["asp2-text.xml"], wrong, 8)

    def test_valid_destination_even_if_an_editor_would_prefer_it(self):
        root = deepcopy(self.acts[2])
        first = r.by_id(root, "section-8-3-b").find(".//{*}InternalLink")
        first.set("Ref", "section-5")
        for attr in ("DocumentURI", "IdURI"):
            first.set(attr, r.by_id(root, "section-5").get(attr))
        with self.assertRaisesRegex(ValueError, "Link sequence"):
            r.social(root, "enacted")

    def test_duplicate_destination(self):
        root = deepcopy(self.acts[2])
        root.append(deepcopy(r.by_id(root, "section-4-2")))
        with self.assertRaisesRegex(ValueError, "found 2"):
            r.social(root, "enacted")

    def test_silent_change_to_number(self):
        root = deepcopy(self.acts[2])
        r.by_id(root, "section-5-2-b").find("./{*}Pnumber").text = "c"
        with self.assertRaisesRegex(ValueError, "Wrong number"):
            r.social(root, "enacted")

    def test_branch_moved_with_its_id_intact(self):
        root = deepcopy(self.acts[2])
        el = r.by_id(root, "section-5-2-b")
        parent = r.one((n for n in root.iter() if el in n), "parent")
        parent.remove(el)
        root.append(el)
        with self.assertRaisesRegex(ValueError, "section-5-2-b"):
            r.social(root, "enacted")

    def test_html_diverges_from_xml(self):
        raw = gzip.decompress((v.ANNUAL / "rendered/asp-2025-2-section-8-enacted.html.gz").read_bytes())
        raw = raw.replace(b"/section/5/2/b/i/", b"/section/4/2/b/i/")
        with self.assertRaisesRegex(ValueError, "HTML and XML"):
            r.website(raw, r.social(self.acts[2], "enacted"))

    def test_missing_second_insertion(self):
        doc = deepcopy(self.xml["main41.xml"])
        row = r.one(doc.findall('.//{*}UnappliedEffect[@Row="56"]'), "effect 56")
        row.set("AffectedProvisions", "s. 41(4)(b)(ii)")
        with self.assertRaisesRegex(ValueError, "both insertions"):
            r.effects(doc)

    def test_wrong_parent_act(self):
        doc = deepcopy(self.xml["main41.xml"])
        r.one(doc.findall('.//{*}UnappliedEffect[@Row="20"]'), "effect 20").set(
            "AffectingURI", "http://www.legislation.gov.uk/id/asp/2025/3")
        with self.assertRaisesRegex(ValueError, "Different instrument"):
            r.effects(doc)

    def test_unlinked_reference_is_a_specific_observation(self):
        changed = deepcopy(self.acts[12])
        r.by_id(changed, "section-96-9").append(deepcopy(
            r.by_id(changed, "section-95-1").find(".//{*}InternalLink")))
        with self.assertRaisesRegex(ValueError, "Link sequence"):
            r.corrections({**self.acts, 12: changed})

    def test_neighbouring_number(self):
        root = deepcopy(self.acts[12])
        r.by_id(root, "p04729").find("./{*}Pnumber").text = "6"
        with self.assertRaisesRegex(ValueError, "neighbouring destination"):
            r.neighbours(root)

    def test_results_missing_example(self):
        amended = v.read(v.RESULTS)
        amended["selected_changes"].pop()
        with self.assertRaisesRegex(ValueError, "Published comparison"):
            v.compare(amended)
