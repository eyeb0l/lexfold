"""Closed-cohort tests, including changes which preserve the reported sample size."""
from copy import deepcopy
import unittest
from unittest.mock import patch

import attribute as study
from attribute import destinations as dest


class TestAttribution(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, cls.census = study.attach()
        cls.register, cls.positions = study.bylines.load()
        cls.answers = [study.read(study.HERE.parent / file) for file in ("blue.json", "green.json")]

    def test_frame_and_replay(self):
        study.verify(study.products(self.rows, self.census))
        self.assertEqual([self.census[k] for k in ("cases","editions","word_copies","citation_copies")],
                         [130,161,391,131])
        self.assertEqual(len(self.rows), len({(r["source"],r["kind"],r["ordinal"]) for r in self.rows}))
        self.assertEqual(self.census["without_either"],41)
        self.assertEqual([self.census[k] for k in ("without_word_hits","without_citing_sites")],[63,79])

    def test_same_count_reassigned_word(self):
        rows = deepcopy(self.rows)
        x, y = [r for r in rows if r["source"]=="2024-1" and r["ordinal"] in {1,16}]
        x["opinion"],y["opinion"] = y["opinion"],x["opinion"]
        # Swapping speakers inside a single judgment leaves these summary tables unchanged.
        self.assertEqual(study.summary(rows,self.census)["annual"],study.summary(self.rows,self.census)["annual"])
        with self.assertRaisesRegex(ValueError, "passages.tsv"):
            study.verify(study.products(rows,self.census))

    def test_boundaries(self):
        case = self.register["[2026] UKSC 5"]
        positions = self.positions[case["url"]]
        bounds = case["bylines"]
        for i, by in enumerate(bounds,1):
            for pin in (by["first"],by["last"]):
                hit = dict(block=positions[pin],family="overrule")
                self.assertEqual(study.locate("overrule@"+str(pin),hit,bounds,positions),i)
            with self.assertRaises(ValueError):
                study.locate("overrule@"+str(by["first"]),dict(block=by["heading"],family="overrule"),
                             bounds,positions)

    def test_annex_excluded(self):
        case = next(c for c in self.register.values()
                    if c["bylines"][-1]["text_end"] < c["bylines"][-1]["end"])
        last = case["bylines"][-1]
        with self.assertRaises(ValueError):
            study.locate("cite@"+str(last["last"]), dict(block=last["text_end"]+1,family="cite"),
                         case["bylines"],self.positions[case["url"]])

    def test_heading_does_not_become_paragraph(self):
        entry = next(r for r in self.rows if r["kind"]=="citation" and r["pin"].startswith("h"))
        self.assertEqual((entry["source"],entry["pin"]),("2026-25","h125"))
        case = self.register["[2026] UKSC 25"]
        record = dict(family="cite",block=entry["block"])
        with self.assertRaises(ValueError):
            study.locate("cite@125",record,case["bylines"],self.positions[case["url"]])

    def test_unlabelled_later_reason(self):
        site, = [r for r in self.rows if r["source"]=="2024-24" and r["kind"]=="citation"]
        self.assertEqual((site["pin"],site["label"],site["opinion"],site["support"]),
                         ("227","",3,"aligned"))

    def test_shared_names(self):
        case = self.register["[2026] UKSC 5"]
        self.assertEqual(study.classify(case, ["allow","allow","allow","dismiss"]),
                         ["aligned","aligned","aligned","opposed"])
        with self.assertRaisesRegex(ValueError,"shared judge"):
            study.classify(case, ["allow","allow","dismiss","dismiss"])
        self.assertEqual(study.classify(self.register["[2024] UKSC 36"],["part","part"]),
                         ["majority","majority"])

    def test_unsupported_or_mixed_outcome(self):
        sample = self.register["[2025] UKSC 30"]
        self.assertEqual(study.classify(sample, ["dismiss","mixed"]), ["majority","split"])
        with self.assertRaisesRegex(ValueError,"No clear outcome"):
            study.classify(sample, ["mixed","allow"])

    def test_qualified_or_incomplete_heading(self):
        case = deepcopy(self.register["[2025] UKSC 10"])
        case["bylines"][0]["qualified"] = ["Lord Reed"]
        with self.assertRaisesRegex(ValueError,"Unresolved"):
            study.classify(case,["dismiss"]*4)
        case["bylines"][0]["qualified"] = []
        case["bylines"][0]["agree"].pop()
        with self.assertRaisesRegex(ValueError,"Missing role"):
            study.classify(case,["dismiss"]*4)

    def test_wrong_disposition_or_name(self):
        for field,value,message in (("result","allow","Reconcile"),("authors",["Lord Reed"],"Writer"),
                                    ("pins",[9999],"No disposition")):
            evidence=deepcopy(self.answers)
            evidence[1][0][field]=value
            with self.assertRaisesRegex(ValueError,message):
                study.orders(self.register,evidence)

    def test_opposed_words_and_filters(self):
        rejected=[r for r in self.rows if r["item"]=="overrule" and r["support"]=="opposed"]
        self.assertEqual(len(rejected),7)
        self.assertTrue(all(r["group"]=="decision" and not r["selected"] for r in rejected))
        stats=study.summary(self.rows,self.census)
        self.assertEqual(stats["filters"]["heading_majority"]["narrow"]["direct"],3)
        self.assertEqual(stats["filters"]["first"]["narrow"]["direct"],4)
        self.assertEqual(stats["filters"]["aligned_outcome"]["narrow"]["direct"],4)

    def test_pair_regrouping(self):
        data = study.summary(self.rows,self.census)
        self.assertEqual(data["citing_pairs_in_several_opinions"],
                         [["2024-41","2024-28"],["2026-25","2024-16"],["2026-25","2025-3"]])
        after = data["filters"]["heading_majority"]["after"]
        self.assertEqual([after[k] for k in ("passages","pairs","citing")],[28,26,20])
        self.assertEqual(data["filters"]["unlabelled"]["after"]["pairs"],27)

    def test_pins_cross_sets(self):
        case = self.register["[2024] UKSC 28"]
        args = case["bylines"],self.positions[case["url"]]
        self.assertEqual(dest.selected_sets(dest.expand("85-86,137-138"),*args),[1,2,3])
        self.assertEqual(dest.selected_sets(dest.expand("3-5,150-153|4"),*args),[1,3])
        self.assertEqual(dest.selected_sets(dest.expand("104-106"),*args),[2])
        for bad in ("153-152","0","1-154","4,,9","1.5","150-155"):
            with self.assertRaises(ValueError):
                dest.selected_sets(dest.expand(bad),*args)

    def test_same_size_pin_swap(self):
        record=dict(pins="10-12,20",other="38-40")
        sample="A [2024] UKSC 12, paras 10 – 12 and 20. Another case at paras 38-40."
        dest.check_groups(record,sample,"[2024] UKSC 12")
        with self.assertRaises(ValueError):
            dest.check_groups(record,sample.replace("10 – 12","11 – 13"),"[2024] UKSC 12")
        with self.assertRaises(ValueError):
            dest.check_groups(record,sample+sample,"[2024] UKSC 12")

    def test_target_coverage_and_reassignment(self):
        notes = dest.evidence(study.HERE/"readings.tsv")
        for changed in (dict(notes,unexpected=notes["2024-19",2]),{**notes,("2024-19",2):
                        dict(notes["2024-19",2],target="2024-2")}):
            with patch.object(dest,"evidence",return_value=changed):
                with self.assertRaises(ValueError):
                    study.attach()
        target=dest.summary(self.rows)
        self.assertEqual([target[k] for k in ("passages","pairs","numbered","cases","opinions")],
                         [20,18,16,8,9])
        self.assertEqual(target["later_writers"],["2024-28"])


if __name__ == "__main__":
    unittest.main()
