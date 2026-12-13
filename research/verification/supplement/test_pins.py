"""Negative controls for the distinction between a link, a document and a reading."""
from __future__ import annotations

import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import pins


class Sources(unittest.TestCase):
    def setUp(self):
        self.bill=json.loads(pins.CACHE.read_bytes())

    def test_originals_are_paired_in_full(self):
        reviews=pins.assemble(self.bill)
        initial={r["url"]:r for r in pins.cases()}
        self.assertEqual(set(initial),{r["url"] for r in reviews if r["selection"]=="original"})
        for row in reviews:
            if row["url"] in initial:
                old=initial[row["url"]]
                for key in ("outcome","judgement","evidence"):
                    self.assertEqual(row.get("earlier",row)[key],old[key])
        self.assertEqual({r["url"] for r in reviews if "earlier" in r},{pins.INDEX,pins.BILL,pins.HISTORICAL})

    def test_published_bytes(self):
        self.assertEqual(pins.OUTPUT.read_bytes(),pins.serialise(pins.assemble(self.bill)))

    def test_duplicate_and_missing_readings(self):
        rows=pins.cases()
        for damaged in [rows+[rows[3]], [r for r in rows if r["url"]!=pins.BILL]]:
            with patch.object(pins,"cases",return_value=damaged),self.assertRaises(ValueError):
                pins.assemble(self.bill)

    def test_no_evidence(self):
        rows=copy.deepcopy(pins.cases())
        rows[0]["evidence"]=[]
        with patch.object(pins,"cases",return_value=rows),self.assertRaises(ValueError):
            pins.assemble(self.bill)

    def test_hash(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"receipt.json"
            path.write_text("{}")
            with self.assertRaises(ValueError):
                pins.read(path,"0"*64)

    def test_page_controls(self):
        left=pins.HEAD+" In Article 15 of the UK GDPR 91 "+pins.PRINT
        right=(pins.PRINT+" 92 (a) after paragraph 1 insert "+pins.SEARCH+
               " (b) in paragraph 3, "+pins.SEARCH+" "+pins.SEARCH+" (5) "+pins.DATE+" 79 Data subjects’ rights")
        self.assertEqual(pins.printed(left,right),self.bill["comparison"])
        for first,second in [(right,left),(left.replace("91","92"),right),
                             (left,right.replace(pins.SEARCH,"",1)),(left,right.replace("2024","2025"))]:
            with self.assertRaises(ValueError):
                pins.printed(first,second)

    def test_duplicated_html_pin(self):
        html='<div id="a"><p data-page="92">Hello</p></div><div id="b"></div>'
        self.assertEqual(pins.provision(html,"a","b",92),"Hello")
        for document,page in ((html,91),(html+html,92),(html.replace('id="b"','id="d"'),92)):
            with self.assertRaises(ValueError):
                pins.provision(document,"a","b",page)

    def test_print_page_is_not_pdf_page(self):
        self.bill["comparison"]["start"]=91
        with self.assertRaises(ValueError):
            pins.assemble(self.bill)
