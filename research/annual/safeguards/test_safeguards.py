"""Tests of the claims as well as the published digests. No network or PDF tools."""
from copy import deepcopy
import gzip
import json
import unittest
from xml.etree import ElementTree as ET

import bill_trace as bills
import verify as acts


class History(unittest.TestCase):
    def setUp(self):
        self.data=json.loads(gzip.decompress(bills.INDEX.read_bytes()))

    def test_stage_number_before_report(self):
        rows=self.data["registers"]["19940"]["rows"]
        rows[0].update(summary="Clause 131, omit subsection (4)",clause=131)
        bills.screen(self.data)
        rows[0]["clause"]=132
        with self.assertRaisesRegex(ValueError,"clause 132"):
            bills.screen(self.data)

    def test_number_after_report_even_when_not_in_field(self):
        row=self.data["registers"]["20073"]["rows"][0]
        row.update(summary="See clause 1310",clause=None)
        bills.screen(self.data)
        row["summary"]="See Clause 131(4)"
        with self.assertRaisesRegex(ValueError,"clause 131"):
            bills.screen(self.data)

    def test_substitute_duplicate_listing(self):
        rows=self.data["registers"]["17981"]["rows"]
        rows[1]["id"]=rows[0]["id"]
        with self.assertRaisesRegex(ValueError,"frame"):
            bills.screen(self.data)

    def test_missing_empty_last_result(self):
        del self.data["registers"]["20235"]
        with self.assertRaisesRegex(ValueError,"Missing stage"):
            bills.screen(self.data)

    def test_wording_in_returned_motion(self):
        self.data["registers"]["20182"]["rows"][0]["summary"]="A new clause on investigatory powers"
        with self.assertRaisesRegex(ValueError,"Review motions"):
            bills.screen(self.data)

    def test_do_not_collapse_evidence_types(self):
        self.data["items"]["53250"]["method"]="two extracts"
        with self.assertRaisesRegex(ValueError,"Manual witness"):
            bills.screen(self.data)

    def test_switched_sources(self):
        items=self.data["items"]
        a,b=items["57759"],items["61028"]
        a["url"],b["url"]=b["url"],a["url"]
        with self.assertRaisesRegex(ValueError,"Paper evidence"):
            bills.screen(self.data)

    def test_check_entire_condition(self):
        row=self.data["items"]["62274"]
        row["subsection"]=row["subsection"].replace("does not operate","does operate")
        with self.assertRaisesRegex(ValueError,"entire subsection"):
            bills.screen(self.data)

    def test_blank_page_matters(self):
        pages=["Words","Words","","Words"]
        bills.scan_print(pages,55598)
        with self.assertRaisesRegex(ValueError,"Blank PDF pages"):
            bills.scan_print(pages+[""],55598)
        with self.assertRaisesRegex(ValueError,"amendment paper"):
            bills.scan_print(pages+["Insert clause 121(2)"],55598)

    def test_bare_summary_does_not_establish_nc42(self):
        data=dict(billId=3462,billStageId=17981,amendmentId=10009476,marshalledListText="NC42",
                  decision="Agreed",amendmentLines=[dict(hangingIndentation=k,indentation=n,text=s)
                  for k,n,s in [("(4)",1,"A"),("(a)",2,"B"),("(b)",2,bills.TARGET),("(5)",1,"C")]])
        self.assertEqual(bills.project_readings(data),"(4) A (a) B (b) "+bills.TARGET)
        del data["amendmentLines"][1]
        with self.assertRaisesRegex(ValueError,"paragraph"):
            bills.project_readings(data)


class Acts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d=acts.evidence()
        cls.clause=json.loads(gzip.decompress(bills.INDEX.read_bytes()))["new_clause"]

    def with_changes(self,key,old,new):
        raw=ET.tostring(self.d[key])
        self.assertIn(old,raw)
        return ET.fromstring(raw.replace(old,new))

    def test_unchanged(self):
        self.assertEqual(acts.serialise(acts.study()),(bills.HERE/"results.json").read_bytes())

    def test_printed_words_invisible_to_link_count(self):
        root=deepcopy(self.d["evidence/later"])
        line=acts.unit(root,"section-132-4-b").find(".//{*}Text")
        prev=line[1]
        self.assertIn("Chapter 9",prev.tail)
        link=ET.Element(prev.tag)
        link.text="Chapter 9"
        prev.tail,link.tail=prev.tail.split(link.text)
        line.insert(2,link)
        self.assertEqual(acts.body(line),bills.TARGET)
        with self.assertRaisesRegex(ValueError,"Mark"):
            acts.verify_clause(root,self.clause)

    def test_wrong_number_without_word_change(self):
        root=deepcopy(self.d["evidence/later"])
        acts.unit(root,"section-132-4-b").find("{*}Pnumber").text="c"
        with self.assertRaisesRegex(ValueError,"paragraph numbering"):
            acts.verify_clause(root,self.clause)

    def test_data_condition_matters(self):
        key="comparators/chapter"
        r=self.with_changes(key,b"is to be taken into account",b"may be taken into account")
        with self.assertRaisesRegex(ValueError,"full restriction"):
            acts.verify_clause(r,self.clause)
        with self.assertRaisesRegex(ValueError,"Scope"):
            acts.anchors({**self.d,key:r})

    def test_qualifier_in_offence(self):
        key="comparators/chapter"
        r=self.with_changes(key,b"without reasonable excuse",b"")
        with self.assertRaisesRegex(ValueError,"Scope 131"):
            acts.anchors({**self.d,key:r})

    def test_separate_permission(self):
        r=self.with_changes("evidence/december",b"must not disclose the existence",b"may disclose the existence")
        with self.assertRaisesRegex(ValueError,"Notice restriction"):
            acts.chapters(self.d["comparators/current"],r)

    def test_equal_chapter_sizes_do_not_protect_against_moves(self):
        r=deepcopy(self.d["evidence/december"])
        a=acts.unit(r,"section-258A")
        b=acts.unit(r,"section-266")
        a.attrib["id"],b.attrib["id"]=b.get("id"),a.get("id")
        with self.assertRaisesRegex(ValueError,"Notice restriction"):
            acts.chapters(self.d["comparators/current"],r)

    def test_other_enforcer_is_not_a_copy(self):
        key="earlier/1"
        r=self.with_changes(key,b"court thinks it is reasonable",b"enforcer thinks it is reasonable")
        with self.assertRaisesRegex(ValueError,"Compare the notice"):
            acts.earlier({**self.d,key:r})

    def test_wrong_page_even_at_same_total(self):
        pages=[acts.compact(acts.LONG)*acts.PAGES.get(i,0) for i in range(1,306)]
        acts.count_print(pages)
        pages[287],pages[288]=pages[288],pages[287]
        with self.assertRaisesRegex(ValueError,"printed passages"):
            acts.count_print(pages)

    def test_counterexample_shifted(self):
        readings=json.loads((acts.ANNUAL/"display/outward/chapters.json").read_bytes())
        row,=[r for r in readings if r["chapter"]=="9"]
        row["line"]+=" (revised)"
        with self.assertRaisesRegex(ValueError,"Counterexample"):
            acts.edition(readings)


if __name__=="__main__":
    unittest.main()
