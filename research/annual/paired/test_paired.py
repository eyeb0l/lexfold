"""Controls for scope, language pairing, repeated references and target resolution."""
from copy import deepcopy
import gzip
import importlib.util
import json
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET

SPEC = importlib.util.spec_from_file_location("paired_verify", Path(__file__).with_name("verify.py"))
audit = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(audit)
L = audit.LEG


def xml(key):
    filename = key.replace("/", "-") + ".xml.gz"
    return gzip.decompress((audit.ANNUAL / "evidence" / filename).read_bytes())


def pair(number):
    key = f"asc/2025/{number}/enacted"
    return {lang: ET.fromstring(xml(key + suffix)).find(f"{L}Primary/{L}Body")
            for lang, suffix in (("en", ""), ("cy", "/welsh"))}


def item(body, addr):
    return body.find(f".//*[@id='section-{addr}']")


class Paired(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = audit.replay()
        cls.decisions = json.loads(audit.DECISIONS.read_text(encoding="utf-8"))

    def test_frozen_observations(self):
        self.assertEqual(self.data, json.loads(audit.RESULT.read_text(encoding="utf-8")))
        sources = [entry for entry in self.data["sources"].values() if "internal_links" in entry]
        self.assertEqual([entry["internal_links"] for entry in sources], [0] * 16)
        self.assertEqual(len(self.data["acts"]), 11)
        self.assertEqual(sum(a["numbered_addresses"] for a in self.data["acts"].values()
                             if "section_example" in a), 2557)

    def test_aggregate_edition(self):
        rows = self.data["totals"]
        keys = ["section_heads", "subsection_heads", "within_act", "number_found",
                "number_wrong", "full_id_found", "full_id_wrong"]
        self.assertEqual([rows["asc"][k] for k in keys], [453, 374, 292, 349, 59, 343, 55])
        self.assertEqual([rows["nia"][k] for k in keys], [65, 31, 23, 29, 6, 27, 4])

    def test_english_cannot_stand_in_for_welsh(self):
        key = "asc/2025/2/enacted"
        with self.assertRaisesRegex(ValueError, "document identity"):
            audit.check_document(xml(key), key + "/welsh", "wrong", "cy")
        with self.assertRaisesRegex(ValueError, "language"):
            audit.check_document(xml(key), key, self.data["sources"][key]["title"], "cy")

    def test_duplicate_address_rejected(self):
        body = pair(3)["en"]
        body.append(deepcopy(item(body, "2")))
        with self.assertRaisesRegex(ValueError, "Repeated address"):
            audit.index(body)

    def test_printed_address_and_tag_must_agree(self):
        body = pair(3)["cy"]
        item(body, "2-2").find(L + "Pnumber").text = "3"
        with self.assertRaisesRegex(ValueError, "identifier differ"):
            audit.index(body)

    def test_missing_partner_rejected_even_without_a_reference(self):
        docs = pair(3)
        target = item(docs["cy"], "10")
        parent = next(p for p in docs["cy"].iter() if target in p)
        parent.remove(target)
        with self.assertRaisesRegex(ValueError, "unpaired structural addresses"):
            audit.study("asc/2025/3", docs, self.decisions, set())

    def test_omitted_blocks_and_included_inline_text(self):
        body = ET.fromstring("""
        <Body xmlns="http://www.legislation.gov.uk/namespaces/legislation">
          <P1 id="section-1"><Pnumber>1</Pnumber><P1para>
            <Text>subsection (3) and <InlineAmendment>subsection (4)</InlineAmendment></Text>
            <BlockAmendment><Text>subsection (9)</Text></BlockAmendment>
            <BlockExtract><Text>subsection (9)</Text></BlockExtract>
            <Tabular><Text>subsection (9)</Text></Tabular>
          </P1para></P1>
        </Body>""")
        _, texts = audit.index(body)
        self.assertEqual(audit.heads(texts, "en")["subsection"], {"1": ["(3)", "(4)"]})

    def test_head_and_suffix_are_bounded(self):
        en = audit.heads({"a": ["sub-section (4)(a)(ii) to (6) and subsection (5A), "
                                 "sections 23 and 24, section 7A"]}, "en")
        cy = audit.heads({"a": ["is-adrannau (4)(a)(ii) i (6), adrannau 23 a 24"]}, "cy")
        self.assertEqual(en, cy)
        self.assertEqual(en, {"section": {"a": ["23"]}, "subsection": {"a": ["(4)(a)(ii)"]}})

    def test_repeated_head_cannot_be_dropped(self):
        en = audit.heads({"a": ["section 3, section 3 and section 2"]}, "en")
        cy = audit.heads({"a": ["adran 2 ac adran 3"]}, "cy")
        self.assertFalse(audit.differences(en, cy)[0]["order_only"])

    def test_changed_number_at_same_address_rejected(self):
        docs = pair(3)
        span = next(item(docs["cy"], "9-2-b").iter(L + "Text"))
        span.text = "adran 5"
        with self.assertRaisesRegex(ValueError, "changed number"):
            audit.study("asc/2025/3", docs, self.decisions, set())

    def test_same_numbers_wrong_expressions(self):
        en = ["“return” (“ffurflen”) section 36", "“provide” (“darparu”) section 3"]
        cy = ["“darparu” (“provide”) adran 36", "“ffurflen” (“return”) adran 3"]
        self.assertFalse(audit.differences(audit.heads({"a": en}, "en"), audit.heads({"a": cy}, "cy")))
        with self.assertRaisesRegex(ValueError, "different expression"):
            audit.check_order(en, cy)

    def test_ambiguous_context_codes_fail(self):
        decisions = deepcopy(self.decisions)
        decisions["other_section"]["asc/2025/1"] = {"10": "4"}
        with self.assertRaisesRegex(ValueError, "conflicting"):
            audit.decision("asc/2025/1", "10-5", decisions, set())

    def test_reordering_reviewed_in_both_languages(self):
        rows = [row for act in self.data["acts"].values() for row in act.get("differences", [])]
        self.assertEqual({r["address"] for r in rows}, {"51-3", "47-10", "66-1"})
        self.assertEqual(sum(bool(item["terms"]) for r in rows for item in r["paired_terms"]), 12)
        narrow = [r for a in self.data["acts"].values() for r in a.get("simple_differences", [])
                  if not r["order_only"]]
        self.assertEqual({r["address"] for r in narrow}, {"1-2", "3-3-a", "27-4-b"})

    def test_same_number_same_host_different_destination(self):
        items = self.data["acts"]["asc/2025/1"]["subsection_readings"]
        a, b = (items[k][0] for k in ("10-2", "10-5"))
        self.assertEqual(a["head"], b["head"])
        self.assertEqual(a["head"], "(3)")
        self.assertTrue(a["enclosing_full_id_exists"] and b["enclosing_full_id_exists"])
        self.assertEqual((a["destination"], b["destination"]), ("10-3", "2014 Act s 75"))

    def test_another_section_of_this_act(self):
        for act, addr, expected in ((3, "9-2-a", "2-1"), (4, "43-9", "40-3")):
            row = self.data["acts"][f"asc/2025/{act}"]["subsection_readings"][addr][0]
            self.assertTrue(row["enclosing_number_exists"])
            self.assertEqual(row["destination"], expected)

    def test_unidentified_formula_lists(self):
        rows = self.data["acts"]["asc/2025/5"]["subsection_readings"]
        for addr in ("7-4-a", "7-4-b"):
            self.assertTrue(rows[addr][0]["formula_list"])
            self.assertFalse(rows[addr][0]["enclosing_full_id_exists"])
        body = pair(5)["cy"]
        span = next(t for t in item(body, "7-5").iter(L + "Text") if "£1000" in audit.words(t))
        span.text = span.text.replace("£1000", "£10")
        with self.assertRaisesRegex(ValueError, "formula pairing"):
            audit.check_formula(body, "cy")

    def test_ni_real_self_address(self):
        data = self.data["acts"]["nia/2025/5"]["subsection_readings"]
        self.assertTrue(data["2-1-a"][0]["enclosing_full_id_exists"])
        self.assertEqual(data["2-1-a"][0]["destination"], "2011 Act s 2")
        self.assertEqual(data["8-1"][0]["destination"], "8-2")
        self.assertEqual(self.data["acts"]["nia/2025/3"]["subsection_readings"], {})


if __name__ == "__main__":
    unittest.main()
