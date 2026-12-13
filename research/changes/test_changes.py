"""Offline regression tests for the paired sample and close readings."""

import copy
import gzip
import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET

import audit
from collect import CONTROLS, DATES, FIELDS, HERE, HOST, LEG, sample
from compare import (
    DC, DCT, EVIDENCE, UKM, XHTML, Block, Incomparable, analyse, blocks, compare,
    differences, inspect, read_evidence, targets, words,
)


class Publication(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.release = analyse(EVIDENCE)
        cls.rows = {row["id"]: row for row in cls.release["rows"]}
        cls.audit = audit.audit()

    def test_complete_dated_urls(self):
        # Independent traversal, without using the collector's sample() function.
        references = []
        for field in FIELDS:
            data = json.loads((HERE.parent / field / "data.json").read_text(encoding="utf-8"))
            for name in ("drafts", "dossiers", "areas"):
                for item in data[name]:
                    references.extend(u for u in item["sources"]
                                      if u.startswith(HOST) and u.endswith("/2025-01-01"))
        self.assertEqual(len(references), 262)
        self.assertEqual(len(self.rows), 125)
        self.assertEqual(set(references), {row["before_url"] for row in self.rows.values()})
        for row in self.rows.values():
            self.assertEqual(row["after_url"], row["before_url"][:-10] + DATES[1])
        self.assertEqual(self.audit["measurement"]["instruments"], 51)
        self.assertEqual(self.audit["measurement"]["unique_owners"],
                         {"areas": 19, "dossiers": 35, "drafts": 7})

    def test_publication_replays(self):
        for name, obj in (("results", self.release), ("audit", self.audit)):
            with self.subTest(name=name):
                expected = (HERE / (name + ".json")).read_bytes()
                fresh = (json.dumps(obj, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
                self.assertEqual(expected, fresh)
        self.assertEqual(self.audit["sample_responses"], 250)
        self.assertEqual(self.audit["additional_responses"], len(CONTROLS))

    def test_denominators(self):
        self.assertEqual(self.release["summary"], {"total": 125, "changed": 24, "same": 97, "unresolved": 4})
        self.assertEqual(self.release["draft_summary"],
                         {"total": 51, "changed": 11, "same": 40, "unresolved": 0})
        sites = [row for row in self.rows.values() if row["amendment_site"]]
        self.assertEqual(len(sites), 7)
        self.assertEqual(len({row["draft"] for row in sites}), 6)
        self.assertEqual([row["id"] for row in sites if row["status"] == "changed"],
                         ["ukpga-2004-34-section-213"])
        self.assertFalse(any(row["draft"] == "TX-D1" for row in sites))
        self.assertEqual(Counter(row["draft"] for row in self.rows.values()
                                 if row["draft"] and row["status"] == "changed"),
                         {"HOU-D1": 8, "DR-INF-01": 2, "PLN-D1": 1})

    def test_each_change_has_inspectable_passages(self):
        for row in self.rows.values():
            self.assertEqual(row["status"] == "changed", bool(row["segments"]), row["id"])
            for s in row["segments"]:
                self.assertNotEqual(s["before"], s["after"])
                for side in ("before", "after"):
                    self.assertEqual(bool(s[side]), bool(s[side + "_ids"]))
                    if s[side] is None:
                        self.assertIsNone(s[side + "_blocks"])
                    else:
                        start, stop = s[side + "_blocks"]
                        self.assertEqual(stop - start + 1, len(s[side].splitlines()))

    def test_invalid_versions_remain_in_the_denominator(self):
        expected = {"ukpga-2023-54-section-2", "ukpga-2024-10-section-93",
                    "uksi-2015-102-regulation-1", "uksi-2015-102-regulation-84"}
        actual = {r["id"] for r in self.rows.values() if r["status"] == "unresolved"}
        self.assertEqual(expected, actual)
        cases = self.audit["measurement"]["unresolved"]
        self.assertEqual(Counter(row["unguarded"] for row in cases.values()), {"same": 1, "changed": 3})
        self.assertTrue(all(row["flags"] for row in cases.values()))

    def test_an_unscoped_repeal_masks_the_english_change(self):
        order = self.rows["uksi-2007-797-article-2"]
        self.assertEqual(order["variants"], ["E", "W"])
        self.assertEqual(len(order["segments"]), 1)
        s = order["segments"][0]
        self.assertEqual(s["label"], "Article 2(1)(c) · E")
        self.assertEqual(s["before"].replace("shorthold", "assured"), s["after"])
        self.assertFalse(order["sensitivity"]["ignore_extent"])
        omitted = self.rows["ukpga-2004-34-section-215A"]
        self.assertTrue(all(s["after"] is None for s in omitted["segments"]))
        self.assertFalse(omitted["sensitivity"]["all_text"])

    def test_sensitivity_and_operative_links(self):
        signals = self.audit["measurement"]["annotation_check"]
        self.assertEqual((signals["both"], signals["neither"]), (24, 97))
        self.assertFalse(signals["text_only"] or signals["links_only"])
        modes = self.audit["measurement"]["modes"]
        self.assertEqual({name: record["changed"] for name, record in modes.items()},
                         {"main": 24, "all_text": 23, "without_cells": 22, "ignore_extent": 23})
        self.assertEqual(modes["without_cells"]["missed"],
                         ["ukpga-2006-46-section-382", "ukpga-2006-46-section-383"])
        self.assertEqual(self.audit["measurement"]["valid_predates_request"], 224)

    def test_prior_observation_holds_legal_date_fixed(self):
        prior = self.audit["earlier_capture"]
        self.assertEqual((prior["total"], prior["bytes_match"], prior["bytes_differ"]), (50, 22, 28))
        self.assertEqual(prior["body"], {"same": 49, "unresolved": 1})
        self.assertTrue(all(x["locator"].endswith("/2025-01-01") for x in prior["pairs"]))

    def test_one_amendment_eight_destinations(self):
        case = self.audit["masked"]
        self.assertEqual((case["commencement"], case["control_commencement"]),
                         ("2025-09-05", "2026-02-05"))
        self.assertEqual(case["instructions"]["section-88-11"],
                         [("subsection (4) of that section", "section 45(4) or 78A of that Act")])
        expected = {
            "ukpga/2000/36/section/40": ["section-40-4A-b", "section-40-5B-d"],
            "asp/2002/13/section/38": ["section-38-3A-b"],
            "uksi/2004/3391/regulation/13": ["regulation-13-3A-b", "regulation-13-5B-d"],
            "ssi/2004/520/regulation/11": ["regulation-11-4A-b"],
            "uksi/2005/2042/regulation/45": ["regulation-45-1C-b"],
            "ssi/2005/494/regulation/39": ["regulation-39-1C-b"],
        }
        rows = case["destinations"]
        self.assertEqual({r["locator"]: [x["anchor"] for x in r["section_88"]] for r in rows},
                         expected)
        self.assertEqual([r["limb"] for r in rows], list("abcdef"))
        self.assertEqual(case["outside_control"],
                         ["ssi/2009/440/regulation/10", "uksi/2009/3157/regulation/9"])
        effect_ids = set()
        for row in rows:
            self.assertTrue(row["whole_text_changed"])
            self.assertEqual(row["section_70"], "substituted")
            self.assertNotIn(row["section_70_anchor"], expected[row["locator"]])
            for target in row["section_88"]:
                if "/section/" in row["locator"]:
                    self.assertEqual(target["text"], "substituted")
                    self.assertIsNone(target["notice"])
                else:
                    self.assertEqual(target["text"], "original")
                    self.assertTrue(target["same_notice_both_dates"])
                    self.assertEqual(target["notice"]["applied"], "false")
                    self.assertEqual(target["notice"]["prospective"], "true")
                    effect_ids.add(target["notice"]["id"])
        self.assertEqual(len(effect_ids), 5)

    def test_partial_or_ambiguous_directions_are_never_scored_as_revised(self):
        def paragraph(text):
            p = ET.Element(LEG + "P3", {"id": "regulation-13-3A-b"})
            ET.SubElement(p, LEG + "Text").text = text
            return p

        commands = [("alpha", "beta"), ("gamma", "delta")]
        first = paragraph("alpha gamma")
        for words, status in [("alpha gamma", "original"), ("beta delta", "substituted"),
                              ("beta gamma", "other"), ("beta delta.", "other")]:
            self.assertEqual(audit.direction_result([first, paragraph(words)], first.get("id"), commands),
                             status)
        with self.assertRaisesRegex(ValueError, "original wording"):
            audit.direction_result([paragraph("alpha alpha gamma"), first], first.get("id"), commands)

    def test_pending_changes_require_a_commencement_check(self):
        notices = self.audit["target_notices"]
        self.assertEqual(len(notices), 23)
        self.assertEqual(len({n["id"] for n in notices}), 23)
        status = {n["locator"]: n["comparison"] for n in notices}
        self.assertEqual(Counter(status.values()), {"same": 7, "changed": 3, "unresolved": 1})
        later = self.audit["procurement"]["postponement"]
        self.assertEqual(later["changed_on"], "2026-07-01")
        self.assertIn("1st October 2026", later["before"])
        self.assertIn("1st May 2027", later["after"])
        self.assertEqual(later["pending_dates"], ["2027-05-01"] * 3)
        # A range is represented by two nested endpoints. Count it once.
        self.assertEqual(sum(n["target"] == "reg. 5(4)(ba)-(bc)" for n in notices), 1)
        self.assertEqual(sum(n["target"] == "s. 2(6)-(8)" for n in notices), 1)

    def test_unapplied_section_20_is_not_a_notice_on_section_2(self):
        root = ET.Element(LEG + "Legislation")
        effect = ET.SubElement(root, UKM + "UnappliedEffect", EffectId="one")
        affected = ET.SubElement(effect, UKM + "AffectedProvisions")
        part = ET.SubElement(affected, UKM + "Section", URI=HOST + "id/ukpga/2018/12/section/20")
        key = "ukpga/2018/12/section/2/" + DATES[1]
        rows = [{"after_url": HOST + key, "status": "same"}]
        self.assertEqual(audit.target_notices({key: root}, rows), [])
        part.set("URI", HOST + "id/ukpga/2018/12/section/2/1")
        self.assertEqual(len(audit.target_notices({key: root}, rows)), 1)

    def test_two_appeals_and_matching_neighbours(self):
        case = self.audit["appeals"]
        self.assertEqual(case["enacted"], "2026-07-08")
        self.assertEqual(case["insertion"], "section 33D or")
        self.assertEqual(len(case["destinations"]), 5)
        self.assertEqual([r["anchor"] for r in case["destinations"]
                          if not r["mentions_appeal_against_conviction"]], ["section-33D-1"])
        changes = self.rows["ukpga-1988-33-section-133"]["segments"]
        self.assertEqual({c["anchor"] for c in changes}, {"section-133-h", "section-133-5-h"})
        self.assertEqual({c["label"] for c in changes},
                         {"Section 133(5)(h) · E+W+N.I.", "Section 133(5)(h) · S"})
        for row in case["replayed"]:
            actual = next(s for s in changes if s["anchor"] == row["id"])
            self.assertEqual(actual["before"], row["before"])
            self.assertEqual(actual["after"], row["after"])

    def test_bilingual_control_looks_inside_the_insertion(self):
        cases = self.audit["consents"]
        self.assertEqual(len(cases), 6)
        self.assertTrue(all(x["whole_instruction_contains_destination_term"] for x in cases))
        conflicts = [x for x in cases if not x["terms_match"]]
        self.assertEqual(len(conflicts), 1)
        self.assertEqual((conflicts[0]["language"], conflicts[0]["inserted"]), ("cy", "section-88-4"))
        self.assertEqual([x["inserted"] for x in cases if not x["insertion_equals_revision"]],
                         ["section-161-6"])
        self.assertFalse(any(x["correction_slips"] for x in self.audit["notices"].values()))

    def test_statutory_examples(self):
        work = self.audit["worked_examples"]
        self.assertEqual([r["limbs_met"] for r in work["company"]["observations"]], [0, 2])
        self.assertEqual(work["access"]["enacted"], "2025-06-19")
        self.assertEqual(work["access"]["deemed"], "2024-01-01")
        self.assertEqual(work["replayed_substitutions"]["ukpga/2004/34/section/213"],
                         ["section-213-1", "section-213-2", "section-213-3", "section-213-7"])
        procurement = self.audit["procurement"]
        self.assertEqual(procurement["entry_into_force"], "2026-07-15")
        self.assertTrue(procurement["request_15_july_is_on_or_after"])
        self.assertTrue(procurement["framework_contact_14_july_is_before"])
        self.assertEqual(procurement["lists"]["regulation-5-4-d"]["first_additions"], 2)
        self.assertEqual(procurement["lists"]["regulation-5-4-e"]["first_additions"], 1)


class AdversarialInputs(unittest.TestCase):
    key = "asc/2023/3/section/88"
    date = DATES[0]

    @classmethod
    def setUpClass(cls):
        cls.manifest = json.loads((EVIDENCE / "manifest.json").read_text(encoding="utf-8"))

    def document(self, key=None):
        name = (key or self.key) + "/" + self.date
        return read_evidence(EVIDENCE, name, self.manifest[name])

    def test_unavailable_is_distinct_from_broken_archive(self):
        locator = self.key + "/" + self.date
        receipt = self.manifest[locator]
        fail = {k: receipt[k] for k in ("url", "observed")}
        fail.update(http=502, failure="HTTP 502")
        row = compare(EVIDENCE, {**self.manifest, locator: fail}, self.key, sample()[self.key])
        self.assertEqual(row["status"], "unresolved")
        self.assertIn("502", row["reason"])
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            (path / receipt["file"]).write_bytes(gzip.compress(b"<Legislation/>"))
            with self.assertRaisesRegex(ValueError, "Digest mismatch"):
                read_evidence(path, locator, receipt)
        with self.assertRaisesRegex(ValueError, "URL mismatch"):
            read_evidence(EVIDENCE, locator, {**receipt, "url": HOST + "other"})

    def test_wrong_identity_and_bad_dates_are_not_comparable(self):
        for attr, value in (("IdURI", HOST + "id/wrong"), ("DocumentURI", HOST + "today")):
            root = self.document()
            root.set(attr, value)
            with self.assertRaises(Incomparable):
                inspect(root, self.key, self.date)
        for tag, value in ((DC + "identifier", "wrong"), (DC + "language", "cy"),
                           (DCT + "valid", "2030-01-01"), (DCT + "valid", "bad-date")):
            root = self.document()
            root.find(UKM + "Metadata").find(tag).text = value
            with self.assertRaises(Incomparable):
                inspect(root, self.key, self.date)

    def test_missing_duplicate_and_unpaired_targets(self):
        root = self.document()
        item = next(root.iter(LEG + "P1"))
        item.set("IdURI", HOST + "id/other")
        with self.assertRaises(Incomparable):
            targets(root, self.key, self.date)
        root = self.document()
        root.append(copy.deepcopy(next(root.iter(LEG + "P1"))))
        with self.assertRaises(Incomparable):
            targets(root, self.key, self.date)
        key = "ukpga/1988/33/section/133"
        for mutation in ("Description", "id"):
            root = self.document(key)
            next(root.iter(LEG + "Version")).set(mutation, "bogus")
            with self.assertRaises(Incomparable):
                targets(root, key, self.date)

    def test_status_and_non_textual_content_are_not_silently_skipped(self):
        for attr, value in (("Match", "false"), ("Status", "Prospective"),
                            ("RestrictEndDate", "2023-01-01"), ("RestrictStartDate", "2027-01-01")):
            root = self.document()
            next(root.iter(LEG + "P1group")).set(attr, value)
            with self.assertRaises(Incomparable):
                inspect(root, self.key, self.date)
        root = self.document()
        ET.SubElement(next(root.iter(LEG + "P1")), LEG + "Image")
        with self.assertRaises(Incomparable):
            inspect(root, self.key, self.date)

    def test_inline_tails_and_nested_territorial_repeal(self):
        n = ET.fromstring(f'<Text xmlns="{LEG[1:-1]}">the '
                          '<Repeal Extent="W" RetainText="true">'
                          '<Repeal RetainText="true">old </Repeal>'
                          '<Addition>new</Addition></Repeal> words</Text>')
        self.assertEqual(words(n, True, "E"), "the new words")
        self.assertEqual(words(n, True, "W"), "the  words")
        self.assertEqual(words(n, False), "the old new words")

    def test_text_inside_a_cell_is_counted_once(self):
        n = ET.fromstring(f'<P1 xmlns="{LEG[1:-1]}" xmlns:t="{XHTML[1:-1]}" id="x">'
                          '<Title>heading</Title><t:table><t:tr><t:td><Text>ten</Text>'
                          '</t:td><t:td>20</t:td></t:tr></t:table></P1>')
        actual = blocks(n, "Section 1", "")
        self.assertEqual([(b.text, b.cell) for b in actual],
                         [("ten", "row 1, cell 1"), ("20", "row 1, cell 2")])

    def test_run_alignment_keeps_both_ids_and_excludes_neighbours(self):
        old = [Block("", "old", "s 1", "", t) for t in ("first", "second", "last")]
        new = [Block("", "replacement", "s 1", "", t) for t in ("first", "changed", "last")]
        change, = differences(old, new)
        self.assertEqual(change["before_ids"], ["old"])
        self.assertEqual(change["after_ids"], ["replacement"])
        self.assertEqual(change["before_blocks"], [2, 2])
        self.assertEqual((change["before"], change["after"]), ("second", "changed"))


if __name__ == "__main__":
    unittest.main()
