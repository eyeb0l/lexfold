"""The calendrical result and identification exercise are separate claims."""
from copy import deepcopy
from datetime import date
from itertools import combinations, product
import json
from pathlib import Path
import sys
from unittest import TestCase
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cases as c
import documents as d


class Reading(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = json.loads(d.FILE.read_bytes())

    def test_documents(self):
        self.assertEqual(d.read(),self.report)

    def test_later_withdrawal(self):
        real = d.act

        def change(folder,leaf,*rest):
            doc=real(folder,leaf,*rest)
            if (folder,leaf)==(d.EVIDENCE,"7.xml"):
                doc=deepcopy(doc)
                p=d.unique(doc,"section-15-6")
                p.find(".//"+d.t.L+"Text").text="No exception."
            return doc

        with patch.object(d,"act",change), self.assertRaisesRegex(ValueError,"outside"):
            d.series()

    def test_different_start(self):
        real = d.act

        def change(folder,leaf,*rest):
            doc=real(folder,leaf,*rest)
            if (folder,leaf)==(d.EVIDENCE,"2.xml"):
                doc=deepcopy(doc)
                p=d.unique(doc,"regulation-2")
                p.clear()
                p.set("id","regulation-2")
                p.text="The day appointed for the purposes of section 15(4) is 31st October 2024."
            return doc

        with patch.object(d,"act",change), self.assertRaisesRegex(ValueError,"Appointed"):
            d.conditions()

    def test_made_and_laid(self):
        self.assertEqual(self.report["conditions"]["laid"],{"1009":["2024-10-09"],"1010":[]})
        self.assertEqual(self.report["conditions"]["attempts"],{"8.xml":404,"9.xml":404})

    def test_inner_qualifications(self):
        self.assertIn("on that day the return is submitted", self.report["series"]["amendments"]["12"])
        self.assertNotIn("1179DJA(8)", self.report["series"]["amendments"]["15"])
        self.assertIn("1179DJ(8)",self.report["series"]["original"][6])

    def test_contact(self):
        for a,b in (("contact","apply to"),("Before 1 May","Before 30 April")):
            altered=deepcopy(self.report["external"])
            altered["manual"][2]=altered["manual"][2].replace(a,b)
            with self.assertRaisesRegex(ValueError,"guidance date"):
                d.validate(altered)

    def test_application_vs_grant(self):
        altered=deepcopy(self.report["external"])
        altered["manual"][4]=altered["manual"][4].replace("applied for","obtained")
        with self.assertRaisesRegex(ValueError,"guidance date"):
            d.validate(altered)

    def test_shifted_print(self):
        altered=deepcopy(self.report["external"])
        altered["treasury"]["pages"]=[1,3]
        with self.assertRaisesRegex(ValueError,"treasury"):
            d.validate(altered)


class Calendar(TestCase):
    def test_months(self):
        self.assertEqual(c.after_months(date(2024,10,30),6),date(2025,4,30))
        self.assertEqual(c.after_months(date(2023,9,21),6)-c.DAY,date(2024,3,20))
        self.assertEqual(c.after_months(date(2002,4,8),12)-c.DAY,date(2003,4,7))
        self.assertEqual(c.after_months(date(2025,4,6),1)-c.DAY,date(2025,5,5))
        with self.assertRaises(ValueError):
            c.after_months(date(2024,10,31),6)

    def test_actual_window(self):
        run=c.calendar()
        self.assertEqual([g["day"] for g in run["dates"] if g["same_event_reading"]!=g["legal"]],
                         ["2025-04-30"])
        self.assertEqual(sum(r["legal"] for r in run["dates"]),182)
        self.assertTrue(run["dates"][1]["legal"])
        self.assertFalse(run["dates"][0]["legal"])

    def test_no_claim_under_old_eight(self):
        data=c.calendar()
        self.assertEqual(data["gap"],12)
        self.assertFalse(any(g["enhanced_claim_allowed_by_date"] and g["claim_under_earlier_text"]
                             for g in data["dates"]))

    def test_early_last_next(self):
        rows=c.illustrations()
        expected={"early":"before-opening","opening":"overlap-permitted","last":"overlap-permitted",
                  "next":"window-closed","ordinary":"ordinary-too-late","expired":"no-overlap",
                  "declined":"overlap-permitted"}
        self.assertEqual({k:r["outcome"] for k,r in rows.items()},expected)

    def test_effect(self):
        rows=c.illustrations()
        self.assertEqual(rows["last"]["previous"]["2025-05-31"],"saved")
        self.assertEqual(rows["last"]["previous"]["2025-06-30"],"not-saved")
        self.assertEqual(rows["last"]["previous"]["2025-06-16"],"order-needed")
        for k in ("expired","declined","ordinary","next"):
            self.assertEqual(set(rows[k]["previous"].values()),{"no-change-by-section-15-7"})

    def test_no_same_day_ambiguity_in_dated_realisations(self):
        hours=c.representative("0111")
        self.assertEqual(hours.enquiry,hours.decision)
        self.assertFalse(hours.admissible(True,False))
        self.assertFalse(hours.admissible(False,True))
        self.assertFalse(hours.admissible(True,True))
        self.assertTrue(hours.admissible(False,False))

    def test_bad_order(self):
        with self.assertRaisesRegex(ValueError,"events"):
            c.representative("0210")
        with self.assertRaisesRegex(ValueError,"events"):
            c.Chronology(c.OPEN-c.DAY,c.OPEN,c.OPEN-c.DAY,c.OPEN,c.LAST)
        with self.assertRaisesRegex(ValueError,"after decision"):
            c.conversion(ordinary_application=c.OPEN,low_application=c.EDGE,decision=c.LAST)


class Identification(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.run_data=c.report()
        cls.table=cls.run_data["experiment"]
        cls.tree=cls.run_data["adaptive"]

    def test_recorded_experiment(self):
        self.assertEqual(c.serial(self.run_data),c.FILE.read_bytes())
        self.assertEqual(self.table["sampled"],5863)

    def test_rule_positions(self):
        self.assertEqual(self.table["rules"][0],
                         dict(id=1,ordinary="ordinary_application",later="application",last="2025-04-29"))
        self.assertEqual([k for k,r in self.table["cases"].items() if r["passes"][0]],
                         ["0000","0001","0002","1000","1001","1002"])

    def test_counting(self):
        for i,(k,(l,r)) in enumerate(c.CONSTRAINTS.items()):
            record=self.table["regimes"][k]
            self.assertEqual(record["smallest"],4+int(l)+int(r))
            self.assertEqual(record["size"],[17,13,13,11][i])
            only,=record["examples"]
            self.assertTrue(c.different([c.representative(key).signature() for key in only]))
            self.assertEqual(record["panels_tested"],2**record["size"])

    def test_unique_optimum(self):
        for k,(l,r) in c.CONSTRAINTS.items():
            record=self.table["regimes"][k]
            small,=record["examples"]
            masks=c.theoretical(l,r)
            keys=[x for x,m in masks.items() if len(set(m))>1]
            sets=[list(t) for t in combinations(keys,len(small)) if c.different([masks[x] for x in t])]
            self.assertEqual(sets,[small])
            # A shorter solution could be extended in more than one way.
            self.assertGreater(len(keys),len(small))

    def test_forced_not_identical_to_best(self):
        for k,(l,r) in c.CONSTRAINTS.items():
            signatures=c.theoretical(l,r)
            forced={a for a in signatures if not c.different([m for b,m in signatures.items() if b!=a])}
            self.assertEqual(forced,set(self.table["regimes"][k]["indispensable"]))
        self.assertEqual(set(self.table["regimes"]["any"]["indispensable"]),{"1000"})
        self.assertEqual(set(self.table["regimes"]["distinct"]["indispensable"]),set(self.tree["order"]))

    def test_all_binary_vectors(self):
        plausible=set(self.tree["fixed"].values())
        self.assertEqual(len(plausible),12)
        self.assertEqual(sum("".join(p) not in plausible for p in product("NY",repeat=6)),52)

    def test_replies(self):
        for index,rule in enumerate(self.table["rules"],1):
            path=""
            fixed=self.tree["fixed"][str(index)]
            while "example" in (node:=self.tree["steps"][path]):
                self.assertIn(index,node["candidates"])
                pos=self.tree["order"].index(node["example"])
                path+=fixed[pos]
            self.assertEqual(node["rule"],index)
            self.assertEqual(path,self.tree["paths"][str(index)])
            self.assertIn(len(path),(3,4))
        self.assertEqual(self.tree["paths"]["1"],"YNYY")

    def test_unidentifiable_pair(self):
        data=deepcopy(self.table)
        for r in data["cases"].values():
            r["passes"][1]=r["passes"][0]
        with self.assertRaisesRegex(ValueError,"No separating"):
            c.adaptive(data)
