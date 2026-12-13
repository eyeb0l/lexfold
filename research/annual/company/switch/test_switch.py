"""Checks of the documents independently of the amount proofs."""
from copy import deepcopy
import gzip
import json
import unittest
from xml.etree import ElementTree as ET

import history
import verify
import guidance
from observed import act,serial,unique
from inputs import fields


class Printed(unittest.TestCase):
    def test_evidence_matches(self):
        self.assertEqual(serial(verify.verify()),verify.OUT.read_bytes())

    def test_agreement_does_not_recategorise_games(self):
        base=act(verify.TRANS,"tabled.xml")
        records=verify.triplet(base)
        self.assertEqual([r["match"] for r in records],[True,True,False])
        edited=deepcopy(base)
        item=unique(edited,"schedule-2-paragraph-21-1-b-iii").find(".//{*}Text")
        item.text=item.text.replace("Part 15 of","Part 15B of")
        with self.assertRaises(ValueError):
            verify.triplet(edited)

    def test_wrong_sibling(self):
        doc=deepcopy(act(verify.TRANS,"current.xml"))
        x=unique(doc,"schedule-2-paragraph-21-3")
        y=unique(doc,"schedule-2-paragraph-21-4")
        x.attrib["id"],y.attrib["id"]=y.get("id"),x.get("id")
        with self.assertRaises(ValueError):
            verify.copy_21(doc)

    def test_empty_and_duplicated_addresses(self):
        for body in ("",'<span id="address" />'*2):
            with self.assertRaises(ValueError):
                unique(ET.fromstring("<x>"+body+"</x>"),"address")

    def test_html_sentence_acquires_link(self):
        page=deepcopy(act(verify.PERIOD,"text.html"))
        row,=[p for p in page.findall(".//{*}p") if history.GAME in "".join(p.itertext())]
        ET.SubElement(row,"a",href="/")
        with self.assertRaises(ValueError):
            verify.rendered(page)

    def test_associated_document(self):
        page=deepcopy(act(verify.PERIOD,"old.html"))
        group,=[p for p in page.findall(".//{*}div") if p.findtext("{*}h3")=="Associated Documents"]
        ET.SubElement(group,"a",href="new.pdf").text="Explanatory note"
        with self.assertRaises(ValueError):
            verify.catalogue(page,"Finance Act 2024")

    def test_adjacent_section_is_not_commencement(self):
        body=("39 Finance Act 2026 "+history.APPLIES+" "+history.START+
              " 24A for Step 2 not European expenditure not UK expenditure")
        follow="(4) The amendments made by this section concern "+history.APPLIES+" "+history.END
        self.assertEqual(history.amendment("Act 2026",body,follow)["printed"],[39,40])
        with self.assertRaises(ValueError):
            history.amendment("Act 2026",body,follow.replace("2025","2026"))
        with self.assertRaises(ValueError):
            history.amendment("Act 2026",body,history.END+" "+follow)

    def test_whole_thousands_recover_comma(self):
        t=guidance.load()["crec061100"]
        self.assertEqual(verify.company(t)["old_world"],1000000)
        for edited in (t.replace("£900,000","£800,000"),t.replace("£1,000,000,","£1,00,000,"),
                       t.replace("£100,000 non-European","£110,000 non-European"),t+" A different answer"):
            with self.assertRaises(ValueError):
                verify.company(edited)

    def test_published_and_inferred_steps(self):
        case=verify.company(guidance.load()["crec061100"])
        self.assertIsNone(case["old_uk"])
        self.assertNotIn("combined",case)
        self.assertEqual(verify.projection(case),dict(previous=800000,combined=700000,
            current_only=600000,combined_step5=238000,current_step5=204000))
        with self.assertRaises(ValueError):
            verify.projection(dict(case,second=1600000))

    def test_receipt_clocks(self):
        timings=verify.changes()["versions"]
        self.assertEqual([r["version"] for r in timings if r["paragraph24A"]],["2026-03-18","2026-12-01"])
        self.assertEqual(timings[3]["version"],"2025-11-26")
        self.assertFalse(timings[3]["paragraph24A"])


class Guidance(unittest.TestCase):
    def setUp(self):
        self.data=json.loads(gzip.decompress(fields.FILE.read_bytes()))

    def test_attached_calculation_and_dates(self):
        result=fields.inspect(self.data)
        self.assertEqual(fields.REGISTER.read_bytes(),serial(result))
        self.assertEqual(len(result["sources"]),15)
        self.assertEqual({r["section"] for r in result["sources"]},set(fields.PAGES))

    def test_request_date_does_not_stand_for_archival_date(self):
        sample=self.data["requests"]["20251126-crec092200"]
        self.assertTrue(sample["memento"].startswith("2025-12-05"))
        sample["memento"]=sample["memento"].replace("12-05","11-26")
        with self.assertRaises(ValueError):
            fields.chronology(self.data)

    def test_replaced_item(self):
        body=next(iter(self.data["texts"].values()))
        body.append("Another explanation")
        with self.assertRaises(ValueError):
            fields.chronology(self.data)

    def test_missing_phases(self):
        for field in ["QE4","CP3","QE5","QE8","QE9","a computation showing how the amount"]:
            with self.assertRaises(ValueError):
                fields.reported([s for s in fields.description() if field not in s])

    def test_new_field_breaks_historical_assumption(self):
        with self.assertRaises(ValueError):
            fields.reported(fields.description()+["European expenditure to date"])

    def test_dont_count_items_instead_of_letters(self):
        doc=deepcopy(act(fields.EVIDENCE,"december.xml"))
        initial=fields.fields(doc)
        self.assertEqual(len(initial[0]),5)
        entry,=[n for n in doc.findall('.//*[@NumberOverride="i"]') if "relevant global expenditure" in "".join(n.itertext())]
        entry.set("NumberOverride","c")
        with self.assertRaises(ValueError):
            fields.fields(doc)

    def test_table_cells_and_editorial_boundary(self):
        raw=(b'<p>Old</p><main><div data-module="govspeak"><p>One <strong>word</strong></p>'
             b'<table><tr><th><div><p>Video games</p></div></th><td>34%</td></tr></table>'
             b'<script>10%</script><p>Two.</p></div><p>Footer</p></main>')
        self.assertEqual(guidance.Speech().extract(raw),([["One word","Video games | 34%","Two."]],[]))
        with self.assertRaises(ValueError):
            guidance.Speech().extract(raw[:-10])

    def test_shared_example_different_missing_costs(self):
        inputs=json.loads((fields.HERE/"model/cases.json").read_bytes())
        cases={r["id"]:r for r in inputs["cases"]}
        evidence=verify.company(guidance.load()["crec061100"])
        self.assertEqual(inputs["old_world"],evidence["old_world"])
        self.assertEqual(inputs["new_world"],evidence["new_world"])
        self.assertIsNone(evidence["old_uk"])
        a,b,c=[cases[k] for k in ("at-limit","more-europe","shifted-uk")]
        self.assertEqual((b["old_europe"],b["new_uk"]),(evidence["old_europe"],evidence["new_uk"]))
        self.assertEqual({(x["old_e"],x["old_uk"]+x["new_uk"]) for x in (a,b,c)},{(800000,1200000)})
        self.assertEqual(a["new_uk"],b["new_uk"])
        self.assertEqual(b["old_europe"],c["old_europe"])
        self.assertEqual([x["revised"] for x in (a,b,c)],[600000,700000,600000])
