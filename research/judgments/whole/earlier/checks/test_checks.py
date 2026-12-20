import unittest
from xml.etree import ElementTree as ET

import collate
import vat
import verify
import witnesses


class ReadingTests(unittest.TestCase):
    def setUp(self):
        self.searches, self.decision, self.sources, self.comparisons = verify.inputs()

    def run_check(self):
        return verify.build(self.searches, self.decision, self.sources, self.comparisons)

    def test_different_answers_and_exposure_survive(self):
        out = self.run_check()
        self.assertEqual([(r["id"], r["first"], r["follow_up"], r["fresh"]["finding"],
                           r["fresh"]["exposure"], r["later_account"]) for r in out["reader"]["readings"]],
                         [("oak-4", "applied", "aside", "applied", "prior", "aside"),
                          ("ash-12", "unseen", "applied", "applied", "none known", "aside")])
        self.assertEqual(sum(r["earlier_finding"] == "unseen" for r in out["checks"]), 7)
        self.assertEqual(out["summary"]["previously_recovered"], 9)

    def test_hidden_prior_knowledge(self):
        self.decision["readings"]["oak-4"]["fresh"]["exposure"] = "none known"
        with self.assertRaisesRegex(ValueError, "exposure"):
            self.run_check()

    def test_quotations_cannot_close_a_gap(self):
        out = self.run_check()
        entries = {r["id"]: r for r in out["checks"]}
        self.assertEqual(out["summary"]["additional_complete_reasons"], 0)
        self.assertEqual(out["summary"]["later_passages"], 15)
        self.assertEqual({r["question"] for r in out["comparisons"]["later_passages"]},
                         {"ash-4", "elm-16", "oak-14"})
        self.assertTrue(all(entries[k]["earlier_finding"] == "unseen"
                            for k in ("ash-4", "elm-16", "oak-14")))
        self.searches["oak-14"]["status"] = "collated"
        with self.assertRaisesRegex(ValueError, "evidence class"):
            self.run_check()

    def test_later_quotes_cannot_be_swapped(self):
        self.comparisons["later_passages"][0]["right"]["paragraph"] = 203
        with self.assertRaisesRegex(ValueError, "Different later passage"):
            self.run_check()

    def test_preserve_different_verbs_in_the_payment_example(self):
        row = next(r for r in self.comparisons["later_passages"] if r["left"]["source"] == "burnden")
        self.assertIn(["replace", 13, 14, 12, 19], row["changes"])
        row["changes"] = []
        with self.assertRaisesRegex(ValueError, "Changed quotation"):
            self.run_check()

    def test_date_in_identifier_is_not_enough(self):
        key = "ukpga/1986/45/section/239/2000-05-23"
        root = ET.fromstring(f'<item RestrictStartDate="2000-04-14" RestrictEndDate="2000-05-23">'
                             f'<identifier xmlns="http://purl.org/dc/elements/1.1/">'
                             f'http://www.legislation.gov.uk/{key}</identifier></item>')
        with self.assertRaisesRegex(ValueError, "Wrong dated edition"):
            verify.check_edition(root, key)
        root.set("RestrictEndDate", "2000-07-28")
        verify.check_edition(root, key)

    def test_return_changed(self):
        self.decision["return_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "receipt"):
            self.run_check()

    def test_provisional_or_order_only_cannot_be_upgraded(self):
        for key in ("ash-1", "oak-8", "ash-4"):
            with self.subTest(key=key):
                old = self.searches[key]["status"]
                self.searches[key]["status"] = "collated"
                with self.assertRaisesRegex(ValueError, key):
                    self.run_check()
                self.searches[key]["status"] = old

    def test_cannot_drop_a_contrary_passage(self):
        del self.comparisons["passages"]["elm-4"]["29"]
        with self.assertRaisesRegex(ValueError, "witnesses"):
            self.run_check()

    def test_missing_quote_tail(self):
        self.comparisons["quotations"][0]["changes"][0][2] -= 1
        with self.assertRaisesRegex(ValueError, "tail"):
            self.run_check()

    def test_distinct_versions_remain_visible(self):
        table = self.comparisons["passages"]["ash-1"]
        self.assertEqual([n for n, (a, b) in table.items() if a != b], ["4", "9", "10"])
        table["4"][0] = table["4"][1]
        with self.assertRaisesRegex(ValueError, "gaps"):
            self.run_check()

    def test_failed_retrieval_is_not_a_direct_transcript(self):
        self.sources["index-batch"]["http"] = 200
        with self.assertRaisesRegex(ValueError, "indexed only"):
            self.run_check()

    def test_different_pdf(self):
        self.sources["2025-34"]["sha256"] = "b" * 64
        with self.assertRaisesRegex(ValueError, "edition"):
            self.run_check()

    def test_heading_or_clause_instead_of_judgment_paragraph(self):
        self.sources["2026-33"]["starts"]["3"] = 4
        with self.assertRaisesRegex(ValueError, "address|earlier page"):
            self.run_check()

    def test_missing_appeal_pin(self):
        del self.sources["2017-35"]["starts"]["135"]
        with self.assertRaisesRegex(ValueError, "reasoning step"):
            self.run_check()

    def test_ambiguous_json_rejected(self):
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            collate.unique([("23", "one"), ("23", "two")])


class TextTests(unittest.TestCase):
    def test_quotation_has_to_end_in_the_same_paragraph(self):
        text = "6. Start claim\f Page 31 for £500.\n7. Start another claim.\n8. Costs."
        self.assertEqual(witnesses.select(text, 6, "Start", "£500."), "Start claim for £500.")
        with self.assertRaisesRegex(ValueError, "Missing or repeated"):
            witnesses.select(text, 6, "Start", "another claim.")
        with self.assertRaisesRegex(ValueError, "Ambiguous"):
            witnesses.select(text + "\n" + text, 6, "Start", "£500.")

    def test_indentation_is_not_omission(self):
        body = '<cn-section><h2>LORD JUSTICE TUCKEY:</h2>'
        for i in range(1, 22):
            if i in (20, 21):
                body += f'<h2>LORD JUSTICE {collate.SPEAKERS[i]}:</h2>'
            body += f'<cn-paragraph id="para-{i}"><span>[{i}]</span>reason</cn-paragraph>'
            if i == 18:
                body += '<cn-prose>answer &amp; <b>qualification</b>.</cn-prose>'
        body += '<h2>ORDER</h2>separate</cn-section>'
        out = collate.transcription("oak-15", body)
        self.assertEqual(collate.tokens(out[18]), ["reason", "answer", "&", "qualification", "."])
        self.assertEqual(out[19].strip(), "reason")
        self.assertEqual(out[20].strip(), "reason")
        self.assertEqual(out["order"].strip(), "separate")
        for change in (body.replace("TUCKEY", "OTHER"), body.replace("para-4", "para-5"),
                       body.replace("ORDER", "ORDER ORDER"), body.replace("</cn-section>", "")):
            with self.assertRaises(ValueError):
                collate.transcription("oak-15", change)

    def test_leaf_blocks_skip_scripts_and_credits(self):
        pieces = {1: "QBENI 97/0044/E", 10: "LORD JUSTICE BELDAM",
                  79: "before<script>junk</script> after", 107: "order Source: www.bailii.org"}
        inner = "".join(f"<div>{pieces.get(n, 'content')}</div>" for n in range(1, 108))
        body = f'<div class="entry-content"><div></div><div>{inner}</div></div>'
        blocks = collate.transcription("ash-16", body)
        self.assertEqual(blocks[79], "before after")
        self.assertEqual(blocks[107].strip(), "order")
        with self.assertRaises(ValueError):
            collate.transcription("ash-16", body.replace("<div></div>", "<div>inserted</div>"))

    def test_recheck_plain_text_without_hiding_edits(self):
        ref = {"ash-1": {"15": [collate.fingerprint(s) for s in ("no duty.", "a duty.")]}}
        def match(text):
            return collate.check_passage("ash-1", "15", text, ref)
        self.assertEqual(match("no\n duty ."), ["first"])
        self.assertEqual(match("a duty."), ["second"])
        for edited in ("no duty", "noduty.", "duty.", "No duty.", "no duty?"):
            self.assertFalse(match(edited))

    def test_empty_or_reversed_ranges(self):
        for s in ("", "0", "1–2,2", "4–2", "2,1", "1–2–3"):
            with self.assertRaises(ValueError):
                verify.paragraphs(s)


class VATTests(unittest.TestCase):
    def setUp(self):
        self.roots = vat.capture(vat.source("manifest"))
        self.titles = vat.named_amendments(self.roots["title_search"])

    def test_title_search_and_revocations_are_not_interchangeable(self):
        revoked = vat.concordance(self.roots["schedules"], self.titles)
        self.assertEqual(set(self.titles) - set(revoked), {"1991/2312", "1992/1617", "1992/2868"})
        self.assertNotEqual(revoked["1985/1650"], self.titles["1985/1650"])
        self.assertIn("1993/764", revoked)
        self.assertIn("1993/856", revoked)
        feed = self.roots["title_search"]
        feed.remove(feed.find("{*}entry"))
        with self.assertRaisesRegex(ValueError, "coverage"):
            vat.named_amendments(feed)

    def test_blank_derivation_cell_depends_on_previous_rows(self):
        root = self.roots["schedules"]
        row = next(r for r in root.find(".//{*}Appendix").findall(".//{*}Tabular")[-1].findall(".//{*}tr")
                   if r.findtext("{*}td") == "81")
        row.findall("{*}td")[1].text = "Other"
        with self.assertRaisesRegex(ValueError, "Derivation"):
            vat.concordance(root, self.titles)

    def test_amending_provision_number_alone_cannot_identify_target(self):
        clause = vat.regulation(self.roots["1992/3102"], 23)
        target = clause.find(".//{*}Text")
        self.assertIn("37B", target.text)
        target.text = target.text.replace("37B", "23")
        with self.assertRaisesRegex(ValueError, "references"):
            vat.correction(self.roots)
        with self.assertRaisesRegex(ValueError, "references"):
            vat.changes(self.roots, self.titles, vat.concordance(self.roots["schedules"], self.titles))

    def test_missing_provision(self):
        vat.regulation(self.roots["1992/3102"], 9).set("id", "other")
        with self.assertRaisesRegex(ValueError, "numbering"):
            vat.changes(self.roots, self.titles, vat.concordance(self.roots["schedules"], self.titles))

    def test_clause_and_explanatory_note_separately(self):
        words = vat.wording(self.roots)
        self.assertIn("tax invoice", words["substitution"][0])
        target = vat.regulation(self.roots["1989/1132"], 5).find(".//{*}Text")
        target.text = target.text.replace("23", "22")
        with self.assertRaisesRegex(ValueError, "substitution"):
            vat.wording(self.roots)

    def test_day_before_first_commencement(self):
        node = next(n for n in self.roots["1993/856"].iter() if n.text and "on 31st March" in n.text)
        node.text = node.text.replace("31st March", "1st April")
        with self.assertRaisesRegex(ValueError, "commencement"):
            vat.correction(self.roots)

    def test_different_numbers_same_statement(self):
        data = vat.correction(self.roots)
        self.assertEqual(data["existing"], [1, 2, 3, 4])
        self.assertEqual(data["new_paragraph"], 5)
        insert = vat.regulation(self.roots["1993/764"], 2).find(".//{*}BlockAmendment")
        text = insert.find(".//{*}Text")
        text.text = text.text.replace("shall", "may")
        with self.assertRaisesRegex(ValueError, "numbering"):
            vat.correction(self.roots)
