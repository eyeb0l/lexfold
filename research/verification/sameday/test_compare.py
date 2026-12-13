"""Check that a stable total or a familiar URL cannot hide a changed result."""
import copy
import gzip
from hashlib import sha256
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
from xml.etree import ElementTree as ET

import compare as study


class RepeatTest(unittest.TestCase):
    def setUp(self):
        self.record = {"id": "ukpga/2003/44", "effects": [{"id":"A"}], "sha256":"first",
                       "editorialEffects": 1, "edges":[["one", "Title"], ["two", "Title"]],
                       "provisions": [{"uri":"one", "versionEnd":None}, {"uri":"two", "versionEnd":None}]}
        self.repeat = copy.deepcopy(self.record)
        self.repeat["sha256"]="second"
        self.notes = {"metadata":{"effects":{"counts":[1,1]}}, "sha256":["first","second"]}

    def test_reordered_references_are_not_equal(self):
        self.repeat["edges"].reverse()
        with self.assertRaisesRegex(ValueError, "edges"):
            study.compare_inventory(self.record,self.repeat)

    def test_substituted_reference_same_total(self):
        self.repeat["edges"][0][0]="three"
        with self.assertRaisesRegex(ValueError, "edges"):
            study.compare_inventory(self.record,self.repeat)

    def test_one_for_one_replacement_of_provision(self):
        self.repeat["provisions"][0]["uri"]="third"
        with self.assertRaisesRegex(ValueError, "physical row 1"):
            study.compare_inventory(self.record,self.repeat)

    def test_field_lost_even_when_null(self):
        del self.repeat["provisions"][1]["versionEnd"]
        self.assertEqual(study.compare_inventory(self.record,self.repeat),
                         [{"position":2,"uri":"two","fields":{"versionEnd":[None,None]}}])

    def test_effect_count_from_another_instrument(self):
        self.notes["metadata"]["effects"]["counts"]=[1,2]
        with self.assertRaisesRegex(ValueError, "XML readings"):
            study.editorial_pair(self.record,self.repeat,self.notes)

    def test_identical_counts_still_require_matched_digests(self):
        self.notes["sha256"].reverse()
        with self.assertRaisesRegex(ValueError, "pair"):
            study.editorial_pair(self.record,self.repeat,self.notes)

    def test_count_against_extracted_entries(self):
        self.repeat["effects"].clear()
        with self.assertRaisesRegex(ValueError, "extracted list"):
            study.editorial_pair(self.record,self.repeat,self.notes)

    def test_repeated_numbered_addresses_include_nodes_without_uri_in_order(self):
        xml = '<Body xmlns="http://www.legislation.gov.uk/namespaces/legislation">' \
              '<P1><P1para><P2 DocumentURI="x"/><P3/><P2 DocumentURI="x"/></P1para></P1></Body>'
        self.assertEqual(study.shared(ET.fromstring(xml)),{"x":[2,4]})

    def test_dated_identity_checked_separately_from_receipt(self):
        key=self.record["id"]
        name=key.replace("/","-")+".xml"
        url=study.BASE+key+"/2025-01-01/data.xml"
        item={"source":url,"id":key,"sha256":"earlier"}
        stamp="2026-12-13T10:13:04+00:00"
        document=(study.BASE+key+"/2025-01-02").replace("https","http")
        body=f'<Legislation DocumentURI="{document}"/>'.encode()
        receipt={"url":url,"effective":url,"sha256":sha256(body).hexdigest(),"observed":stamp,
                 "http":200,"bytes":len(body),"file":name+".gz",
                 "chain":[{"url":url,"observed":stamp,"http":200}]}
        with tempfile.TemporaryDirectory() as temp, patch.object(study,"EVIDENCE",Path(temp)):
            path=Path(temp)/receipt["file"]
            path.write_bytes(gzip.compress(body))
            with self.assertRaisesRegex(ValueError, "different edition"):
                study.recorded(name,item,receipt)
            path.write_bytes(gzip.compress(body+b" "))
            with self.assertRaisesRegex(ValueError, "Receipt changed"):
                study.recorded(name,item,receipt)

    def test_three_ways_to_count_edits(self):
        results=study.read(study.HERE/"results.json")
        readings=study.read(study.HERE/"wording/results.json")
        summed=[sum(items) for items in zip(*results["editorial_counts"].values())]
        self.assertEqual(summed,readings["summary"]["effects_counts"])
        self.assertEqual(summed,[4104,4116])
        changes=readings["summary"]["effects_records"]
        self.assertEqual(summed[0]+changes["added"]-changes["removed"],summed[1])
        self.assertEqual(results["editorial_counts"][self.record["id"]],[197,197])
        self.assertGreater(len(readings["instruments"][self.record["id"]]["metadata"]["effects"]["changes"]),0)


if __name__=="__main__":
    unittest.main()
