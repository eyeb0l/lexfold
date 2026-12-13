"""In-memory challenges using the Arbitration Act and observed native clicks."""
import copy
from collections import Counter
import unittest
from xml.etree import ElementTree as ET

import alignment
from alignment import SITE, X, inputs, documents, mapping
import observations
from recover import reconstruct


class Display(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.key="ukpga/2025/4/enacted"
        cls.url=SITE+cls.key
        cls.xml=next(root for _,key,_,_,root in inputs() if key==cls.key)
        cls.raw=next(raw for url,_,_,raw in documents() if url==cls.url)
        cls.rows=mapping(cls.xml,cls.raw,cls.url)
        cls.missing=Counter(r["ref"] for r in cls.rows if not r["ids"])

    def setUp(self):
        self.tree,self.body,self.links=alignment.page(self.raw,self.url)

    def page(self):
        return ET.tostring(self.tree)

    def map(self):
        return mapping(self.xml,self.page(),self.url)

    def recover(self):
        return reconstruct(self.xml,self.page(),self.url,self.missing)

    def test_observed_targets(self):
        self.assertEqual(self.missing,{"p00186":1,"p00263":1,"p00548":3})
        self.assertEqual(self.map(),self.rows)
        self.assertEqual(len(self.recover()["targets"]),3)

    def test_adds_named_fallback(self):
        self.links[0].set("name","p00186")
        with self.assertRaisesRegex(ValueError,"fallback"):
            self.map()

    def test_equal_counts_but_changed_destinations(self):
        a,b=self.links[2:4]
        a.attrib["href"],b.attrib["href"]=b.attrib["href"],a.attrib["href"]
        with self.assertRaisesRegex(ValueError,"Different address"):
            self.map()

    def test_target_in_page_furniture(self):
        self.tree.set("id","p00186")
        with self.assertRaisesRegex(ValueError,"outside"):
            self.map()

    def test_changed_label_with_old_href(self):
        next(n for n in self.links[2].iter() if n.text and n.text.strip()).text="6B"
        with self.assertRaisesRegex(ValueError,"rendered label"):
            self.map()

    def test_same_label_different_sentence(self):
        self.links[2].tail=" a different provision"+(self.links[2].tail or "")
        with self.assertRaisesRegex(ValueError,"surrounding"):
            self.map()

    def test_plain_label_or_extra_anchor(self):
        del self.links[0].attrib["title"]
        with self.assertRaisesRegex(ValueError,"extra marks"):
            self.map()

    def test_unmarked_address(self):
        ET.SubElement(self.body,X+"a",href="#p00186").text="6A"
        with self.assertRaisesRegex(ValueError,"fragment"):
            self.map()

    def test_different_number(self):
        n=list(self.body.iter(X+"span"))[self.recover()["targets"][0]["span"]]
        self.assertEqual(n[0][0].tail,"6A")
        n[0][0].tail="6B"
        with self.assertRaisesRegex(ValueError,"Numbers diverge"):
            self.recover()

    def test_lookalike_edited_title(self):
        n=list(self.body.iter(X+"span"))[self.recover()["targets"][0]["span"]]
        heading=next(h for h in self.body if n in h)
        heading[1].text="Wrong law"
        with self.assertRaisesRegex(ValueError,"heading text"):
            self.recover()

    def test_duplicate_xml_destination(self):
        mistaken=copy.deepcopy(self.xml)
        ET.SubElement(mistaken,alignment.L+"P1",id="p00186")
        with self.assertRaisesRegex(ValueError,"Unresolved CLML"):
            mapping(mistaken,self.raw,self.url)

    def test_invented_prior_anchor(self):
        self.links[0].set("id","p00186")
        with self.assertRaisesRegex(ValueError,"Unresolved destination"):
            self.recover()


class Observations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.archive=observations.unpack(observations.ARCHIVE)
        cls.source=observations.unpack(alignment.OUTPUT)["documents"]
        cls.headings=observations.unpack(alignment.HERE/"headings.json.gz")

    def check(self,record,name="restored",engine="chrome"):
        return observations.run_report(record,self.source,self.headings,name,engine)

    def setUp(self):
        self.record=copy.deepcopy(self.archive["restored-chrome"])

    def test_missing_row(self):
        self.record["results"].pop()
        with self.assertRaisesRegex(ValueError,"Missing document"):
            self.check(self.record)

    def test_random_digest(self):
        self.record["results"][0]["trace"]="0"*64
        with self.assertRaisesRegex(ValueError,"sequence"):
            self.check(self.record)

    def test_same_total_changed_status(self):
        r=self.record["results"][0]
        r["status"]={"missing absent-still":r["activated"]}
        with self.assertRaisesRegex(ValueError,"Status"):
            self.check(self.record)

    def test_wrong_browser(self):
        with self.assertRaisesRegex(ValueError,"Wrong run"):
            self.check(self.record,engine="webkit")

    def test_wrong_number_of_insertions(self):
        self.record["results"][0]["load"]["added"]+=1
        with self.assertRaisesRegex(ValueError,"intervention"):
            self.check(self.record)

    def test_swapped_references(self):
        d=next(d for d in self.source if d["key"]=="ukpga/2025/4/enacted")
        rows=d["rows"]
        self.assertNotEqual(observations.trace(rows,False),observations.trace(rows[::-1],False))
        self.assertNotEqual(observations.trace(rows,True),observations.trace(rows,False))

    def test_missing_heading_observation(self):
        change=copy.deepcopy(self.archive["print-webkit"])
        del change["results"][0]["print"]["marker in hit"]
        with self.assertRaisesRegex(ValueError,"print"):
            self.check(change,"print","webkit")


if __name__=="__main__":
    unittest.main()
