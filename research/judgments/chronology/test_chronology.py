"""Adversarial checks on location, identity, timing and the closed proof inputs."""
import copy
from datetime import date
import unittest

from html_check import HERE, OUTPUT, Links, canonical, describe_links, read_json, scan, sequence
from chronology import combine, compare, read_reviews, read_uses, records, shifts, window
from crosscheck import make_table, shift
from verify import results


class Sites(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = read_json(OUTPUT)
        cls.primary = canonical(cls.raw)
        cls.mentions = read_json(HERE/"paper/mentions.json")

    def test_headings_followed_by_own_reference(self):
        example = scan(["2025", "[2025] UKSC 2", "Lord A:", "1. [2025] UKSC 2"],
                       "[2025] UKSC 2", {"2025-2"})
        self.assertEqual(1, len(sequence(example)))
        self.assertTrue(example["hits"][0]["heading"])
        self.assertFalse(example["hits"][1].get("heading",False))

    def test_split_block(self):
        example = scan(["Lord A (with whom Lady B agrees):", "1. Decide [2024]", "UKSC 7"],
                       "[2025] UKSC 2", {"2024-7"})
        self.assertEqual(("2024-7","1",False,("A","")), sequence(example)[0])
        self.assertEqual(3,example["hits"][0]["through"])

    def test_review_unknown_spelling(self):
        for form in ["[2024] U.K.S.C. 7", "[2024] UK SC 7", "UKSC 7", "[2024] UKSC A7"]:
            with self.assertRaises(ValueError):
                scan([form], "[2025] UKSC 2", set())

    def test_keep_negative_forms_distinct(self):
        sample = ["UK scope", "1997 SC (UKSC) 2", "[2017] UKSC; [2017] NI 301",
                  "UKSC 2024/0122", "See [2024] UKSC 8"]
        seen = scan(sample, "[2025] UKSC 9", set())
        self.assertEqual(["word","report","no number","docket"], [x[2] for x in seen["variants"]])
        self.assertEqual(1,len(sequence(seen)))

    def test_href_not_label(self):
        page = Links()
        page.feed('<a href="excluded">x</a><article><h3 id="judgment-details">Details</h3>'
                  '<p>1. See <a href="https://caselaw.nationalarchives.gov.uk/uksc/2024/23#">'
                  '<i>[2020]</i> 1 WLR 3426</a></p></article>')
        page.close()
        found = describe_links(page.lines,page.links)
        self.assertEqual(1,len(page.links))
        self.assertEqual([1,"[2020] 1 WLR 3426"],found["case_links"][0][:2])
        self.assertTrue(found["case_links"][0][2].endswith("/2024/23#"))

    def test_agree_all_occurrences(self):
        for key,doc in self.primary.items():
            self.assertEqual([x[0] for x in sequence(doc)],[m["target"] for m in self.mentions[key]])

    def test_do_not_collapse_different_edition(self):
        changed = copy.deepcopy(self.raw)
        versions = [r for r in changed.values() if r["key"] == "2025-29"]
        self.assertGreater(len(versions),1)
        versions[-1]["hits"][-1]["form"] = "[2023] UKSC 4"
        with self.assertRaises(ValueError):
            canonical(changed)

    def test_never_match_on_dates_or_totals_alone(self):
        changed = copy.deepcopy(self.mentions)
        changed["2024-19"][1]["target"] = "2024-7"
        with self.assertRaises(ValueError):
            compare(self.primary,changed,read_uses(),read_reviews())

    def test_review_misalignment(self):
        for name in ("source","target","ordinal","page","pin","authors"):
            rows = read_reviews()
            rows[0][name] = "99"
            with self.assertRaises(ValueError):
                compare(self.primary,self.mentions,read_uses(),rows)
        with self.assertRaises(ValueError):
            compare(self.primary,self.mentions,read_uses()[:-1],read_reviews())

    def test_annex_and_heading(self):
        self.assertEqual(10,sum(x[2] for x in sequence(self.primary["2026-24"])))
        self.assertEqual(["heading before 125","201"],
                         [pin for target,pin,_,_ in sequence(self.primary["2026-25"]) if target=="2025-3"])

    def test_judicial_headings(self):
        rows = compare(self.primary,self.mentions,read_uses(),read_reviews())
        cases = [x for x in rows if x["source"] == "2026-25" and x["target"] == "2025-3"]
        self.assertEqual(["limit","point"],[x["use"] for x in cases])
        self.assertEqual(["","dissenting"],[x["heading"] for x in cases])
        self.assertEqual(12,sum(x["different"] for x in rows))


class Dates(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.evidence = records()
        cls.rows = cls.evidence["pairs"]
        cls.times = read_json(HERE/"hearings/hearings.json")

    def test_coincident_events(self):
        checks = ["before","hearing interval","hearing interval","hearing interval",
                  "after","after","same delivery","later"]
        self.assertEqual(checks,[window(1,3,6,k) for k in range(len(checks))])
        with self.assertRaises(ValueError):
            window(3,1,6,0)

    def test_split_hearing(self):
        times = copy.deepcopy(self.times)
        times["2024-2"]["handed"]="2024-10-15"
        row = combine([{"source":"2025-3","target":"2024-2"}],times)[0]
        self.assertEqual("hearing interval",row["timing"])
        self.assertFalse(row["listed"])

    def test_dates_and_february(self):
        self.assertEqual(0,shift("2023-01-01"))
        self.assertEqual(2,shift("2024-03-01")-shift("2024-02-28"))
        self.assertEqual(1,shift("2025-03-01")-shift("2025-02-28"))
        for row in self.rows:
            self.assertEqual(row["until_reasons"],
                             date.fromisoformat(row["handed"]).toordinal()-date.fromisoformat(row["cited"]).toordinal())

    def test_roles_not_pair_filters(self):
        v = self.evidence["dates"]["variants"]["without labelled dissents"]
        self.assertEqual(91,v["all"]["occurrences"])
        self.assertEqual(88,v["all"]["pairs"])
        self.assertEqual(28,v["after"]["pairs"])

    def test_alternatives(self):
        answer = shifts(self.rows,self.times)
        self.assertEqual([dict(after_first=29,after_last=29,changed=0,configurations=48)],answer)
        changed = copy.deepcopy(self.times)
        changed["2024-41"]["alternatives"] = [dict(start="2024-09-12",end="2024-11-14")]
        different = shifts(self.rows,changed)
        self.assertEqual(2,len(different))
        self.assertEqual({27,29},{r["after_last"] for r in different})

    def test_derived_evidence(self):
        counts = self.evidence["dates"]
        self.assertEqual("2026-4",next(r["source"] for r in self.rows if r["listed"]))
        self.assertEqual(29,len([p for p in self.rows if p["from_end"]>0]))
        self.assertEqual(32,sum(len(p["sites"]) for p in self.rows if p["from_end"]>0))
        self.assertEqual([1,324],counts["from_last_day"])
        self.assertEqual(6,counts["target_argument_began_later"]["pairs"])
        self.assertEqual(3,counts["next_day"]["pairs"])
        self.assertEqual(21,counts["last_day_before_2024"])
        self.assertEqual(7,min(r["until_reasons"] for r in self.rows))
        self.assertEqual(9,counts["variants"]["without updates"]["least_lead"])
        self.assertEqual(7,len(self.evidence["HTML"]["same_path"]))

    def test_three_shared_authorities(self):
        for source,pin in {"2026-4":"10","2026-7":"27","2026-10":"69","2026-22":"63"}.items():
            selected = [p["target"] for p in self.rows if p["source"]==source and
                        any(s["pin"] == pin for s in p["sites"])]
            self.assertEqual(["2025-6","2025-20","2025-44"],selected)

    def test_table_preserves_duplicate_mentions(self):
        exact,trace = make_table(self.rows)
        self.assertEqual(exact,(HERE/"Decisions.lean").read_text())
        self.assertEqual(92,len(trace.splitlines()))
        changed = copy.deepcopy(self.rows)
        changed[0]["sites"] *= 2
        self.assertNotEqual(exact,make_table(changed)[0])

    def test_replay(self):
        import json
        self.assertEqual(read_json(HERE/"results.json"),json.loads(json.dumps(results())))


if __name__ == "__main__":
    unittest.main()
