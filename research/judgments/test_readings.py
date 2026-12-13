"""Offline regression cases for the two readings and the no-match follow-up."""
from collections import Counter
from copy import deepcopy
import csv
from pathlib import Path
import unittest
from unittest.mock import patch

from absence import check as followup
import verify as audit

# Occurrence numbers are one-based, as in the original coding sheet. The
# paragraph comes from the other reader. Retain the two contested records here.
SELECTIONS = {
    "2024-1":  "7:wrong@121 8:follow@121",
    "2024-7":  "2:follow@82",
    "2024-23": "1:overrule@81 2:overrule@83",
    "2024-33": "1:wrong@57",
    "2024-39": "2:wrong@73 3:wrong@99",
    "2024-40": "1:overrule@69",
    "2025-3":  "1:wrong@82",
    "2025-12": "1:overrule@95",
    "2026-3":  "3:follow@20",
    "2026-5":  "2:overrule@64 3:overrule@65 13:overrule@136 17:overrule@150(i)",
    "2026-6":  "3:wrong@155",
    "2026-16": "18:follow@206 19:overrule@207",
    "2026-37": "3:wrong@93 5:overrule@152",
}
DISPUTES = {"2024-40":"same", "2026-37":"agreement"}
FAMILIES = ("overrule", "depart", "disapprove", "wrong", "follow")


def selections(rows):
    chosen = {}
    for row in rows:
        entries = [f"{n}:{m['family']}@{m['pin']}" for n,m in enumerate(row["matches"],1)
                   if m["selected"]]
        if entries:
            chosen[row["key"]] = " ".join(entries)
    return chosen


class ReadingsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = audit.build()
        cls.rows = {row["key"]:row for row in cls.data["records"]}
        cls.docs = audit.read("papers.json")["documents"]
        cls.pages = audit.read("readings.json")["pages"]
        cls.subjects = audit.tsv("subjects.tsv","key short topic")
        cls.coding = audit.tsv("coding.tsv","key group hits pinpoints reading")
        cls.votes = audit.second()
        # Start mutations before the votes are attached. Reuse just the citation
        # and edition metadata after the full replay, and the original PDF hits.
        cls.cases = {}
        for row in [*cls.rows.values(), *cls.data["after_end"]]:
            base = {k:row[k] for k in ("key","citation","handed","html","pdf","variant")}
            base["matches"] = cls.docs[row["citation"]]["reading"]["matches"]
            cls.cases[row["key"]] = base
        with (audit.HERE/"absence/review.tsv").open(encoding="utf-8",newline="") as stream:
            cls.later = list(csv.DictReader(stream, delimiter="\t",strict=True))

    def replay(self, coding=None, votes=None):
        rows = audit.code(self.cases,self.subjects,self.coding if coding is None else coding)
        audit.outside(audit.compare(rows,self.votes if votes is None else votes))
        audit.validate_readings(rows,self.docs)
        return rows

    def test_full_replay_and_unmodified_control_for_mutations(self):
        self.assertEqual(self.data, audit.read("results.json"))
        self.assertEqual(self.replay(), self.data["records"])
        self.assertEqual((self.data["end"],self.data["primary_year"]),("2026-12-01",2025))

    def test_literal_frequencies_once_per_citation(self):
        by_citation = {}
        for page in self.pages:
            if page["handed"] <= "2026-12-01":
                by_citation.setdefault(page["citation"],page["matches"])
        self.assertEqual(len(by_citation),130)
        counts = Counter(hit["expression"] for matches in by_citation.values() for hit in matches)
        self.assertEqual(counts, {
            "depart from":125, "departing from":32, "departed from":24, "departs from":6,
            "departs fundamentally from":1, "departed in skf from":1, "depart further from":1,
            "overrule":26, "overruled":48, "overruling":14, "wrongly decided":21,
            "disapprove":3, "disapproved":9, "disapproving":2,
            "should not be followed":6, "should no longer be followed":1,
        })
        self.assertEqual(sum(counts.values()),self.data["totals"]["matches"])
        self.assertEqual(counts,Counter(m["expression"] for r in self.rows.values() for m in r["matches"]))

    def test_distinct_denominators_each_year(self):
        # All citations, overrule documents, wider documents, direct overrule,
        # wider decisions which contain overrule anywhere, all wider decisions.
        fields = ("judgments","narrow","wider","narrow_direct","narrow_document","wider_direct")
        cases = {
            "2024":((18,83,4,9,3), (43,8,26,1,3,5)),
            "2025":((26,63,3,6,0), (49,6,21,1,1,2)),
            "2026":((44,44,7,6,4), (38,12,20,2,4,4)),
            "all": ((88,190,14,21,7), (130,26,67,4,8,11)),
        }
        for year,(expected_freq,expected_counts) in cases.items():
            report = self.data["totals"] if year=="all" else self.data["by_year"][year]
            occurrences = Counter(m["family"] for key,row in self.rows.items()
                                  if year=="all" or key.startswith(year+"-") for m in row["matches"])
            self.assertEqual(tuple(occurrences[f] for f in FAMILIES),expected_freq,year)
            self.assertEqual(tuple(report["families"][f] for f in FAMILIES),expected_freq,year)
            self.assertEqual(tuple(report[k] for k in fields),expected_counts,year)
            self.assertEqual(report["matches"],sum(expected_freq))

    def test_which_uses_in_2025_and_what_the_court_did(self):
        uses = {}
        for key,row in self.rows.items():
            n = sum(m["family"]=="overrule" for m in row["matches"])
            if key.startswith("2025-") and n:
                uses[key] = (n,row["group"],row["second"]["context"])
        self.assertEqual(uses,{
            "2025-10":(12,"separate","no"), "2025-12":(1,"decision","yes"),
            "2025-21":(6,"request","no"), "2025-33":(1,"context","yes"),
            "2025-34":(2,"limit","uncertain"), "2025-42":(4,"context","yes"),
        })
        self.assertEqual([k for k,r in self.rows.items() if k.startswith("2025-") and r["direct"]],
                         ["2025-12"])
        self.assertEqual({k for k,r in self.rows.items() if k.startswith("2025-")
                          and r["group"]=="decision"},{"2025-3","2025-12"})

    def test_every_selected_occurrence_and_its_role(self):
        self.assertEqual(selections(self.rows.values()),SELECTIONS)
        self.assertEqual(Counter(r["group"] for r in self.rows.values()),{
            "decision":11, "same":1, "agreement":1, "request":10, "history":14,
            "context":4, "separate":1, "limit":1, "other":24, "none":63,
        })
        for row in self.rows.values():
            self.assertEqual([n for n,m in enumerate(row["matches"],1) if m["selected"]],
                             row["evidence"],row["key"])
        self.assertEqual({k for k,r in self.rows.items() if r["direct"]},
                         {"2024-23","2025-12","2026-5","2026-16"})
        self.assertEqual({k for k,r in self.rows.items() if r["group"]=="decision"
                          and r["narrow"] and not r["direct"]},{"2024-1","2024-39","2026-3","2026-6"})

    def test_headings_and_shared_paragraphs(self):
        headings = [(k,i,m["pin"]) for k,r in self.rows.items()
                    for i,m in enumerate(r["matches"],1) if m["pin"].startswith("h")]
        self.assertEqual(headings,[("2024-1",13,"h236"),("2025-10",14,"h244"),("2025-10",16,"h297"),
                                   ("2025-47",8,"h138"),("2026-5",11,"h136"),("2026-38",2,"h70")])
        pair = self.rows["2026-5"]["matches"][11:13]
        self.assertEqual([(m["pin"],m["page"],m["expression"],m["selected"]) for m in pair],
                         [("136",38,"overrule",False),("136",38,"overruled",True)])
        # A nearby occurrence passes structural checks, including both readers'
        # votes. The fixed selection benchmark must still catch the substitution.
        changed = deepcopy(self.coding)
        changed["2026-5"]["hits"] = "2,3,12,17"
        alternatives = self.replay(coding=changed)
        self.assertEqual(audit.count(alternatives),self.data["totals"])
        self.assertNotEqual(selections(alternatives),SELECTIONS)

    def test_corrections_separate_quoted_numbers_and_dissenters(self):
        corrections = {k for k,r in self.coding.items() if any(r[field]!=self.rows[k][field]
                       for field in ("pinpoints","reading"))}
        self.assertEqual(corrections,{"2024-19","2024-20","2025-22","2026-5","2026-25"})
        self.assertIn("150(i)", self.rows["2026-5"]["pinpoints"])
        examples = (
            ("2024-19","Lord Hamblen and Lord Burrows, dissenting","quote Bowen LJ"),
            ("2024-20","Lord Sales, dissenting","Sales in dissent"),
            ("2025-22","Lady Simler quotes","Etridge (No 2) [41]"),
            ("2026-5","Lord Briggs joins both sets of reasons","Reed and Briggs [64]"),
            ("2026-25","quotation from the court below","Males LJ [32, quoting 64]"),
        )
        for key,first,second in examples:
            self.assertIn(first,self.rows[key]["reading"])
            self.assertIn(second,self.rows[key]["second"]["reason"])
            self.assertEqual(self.rows[key]["group"],self.coding[key]["group"])
        for key,pin in (("2025-22","26"),("2026-25","32")):
            self.assertEqual(self.rows[key]["matches"][0]["pin"],pin)

    def test_submissions_separate_reasons_and_the_order(self):
        # These fragments check the published attributions against the recorded
        # readings. Identifying the speaker in the reasons requires a reader.
        for key,first,second in (
            ("2024-1","Lord Burrows’s dissent","Leggatt and Rose for five"),
            ("2024-7","Lady Simler","despite allowing the appeal [83]"),
            ("2025-10","separate concurring reasons","alone condemns Murad [184,195]"),
            ("2025-12","Lord Hamblen","order restoring the conviction [96]"),
            ("2025-33","respondents’ demand","The Court itself rejects Hurstanger on partial disclosure [225–226]"),
            ("2026-16","reserving the individual outcome for P","Sales and Simler for seven"),
            ("2026-38","a question in a heading","quote the judge granting a certificate [17]"),
        ):
            with self.subTest(key=key):
                self.assertIn(first,self.rows[key]["reading"])
                self.assertIn(second,self.rows[key]["second"]["reason"])
        self.assertEqual([(m["family"],m["pin"],m["selected"]) for m in
                          self.rows["2025-33"]["matches"][-2:]],
                         [("wrong","224",False),("overrule","224",False)])

    def test_same_family_counts_or_order_two_different_actions(self):
        def families(key):
            return [m["family"] for m in self.rows[key]["matches"]]
        self.assertCountEqual(families("2024-33"),families("2024-43"))
        self.assertNotEqual(families("2024-33"),families("2024-43"))
        self.assertEqual(families("2024-23"),families("2026-19"))
        for a,b in (("2024-33","2024-43"),("2024-23","2026-19")):
            self.assertEqual((self.rows[a]["group"],self.rows[b]["group"]),("decision","request"))

    def test_treatment_swaps_which_preserve_all_annual_counts(self):
        # One earlier court's disapproval, one departure from guidance.
        # A separate change moves a contextual vote from Hayes to Costantine.
        def cases_of_interest(rows):
            return {r["key"]:(r["group"],r["second"]["context"]) for r in rows
                    if r["key"] in {"2025-9","2025-29","2025-37"}}
        expected = {"2025-9":("history","no"),"2025-29":("history","yes"),"2025-37":("other","no")}
        self.assertEqual(cases_of_interest(self.rows.values()),expected)
        coding = deepcopy(self.coding)
        voting = deepcopy(self.votes)
        coding["2025-9"]["group"],coding["2025-37"]["group"] = "other","history"
        voting["[2025] UKSC 9"]["reviewed_context"] = "yes"
        voting["[2025] UKSC 29"]["reviewed_context"] = "no"
        for changed in (self.replay(coding=coding),self.replay(votes=voting)):
            self.assertEqual(audit.count([r for r in changed if r["year"]==2025]),self.data["by_year"]["2025"])
            self.assertNotEqual(cases_of_interest(changed),expected)

    def test_direct_votes_disagreements_and_wider_reading(self):
        votes = {k:r["second"] for k,r in self.rows.items() if "second" in r}
        first = {k for k,r in self.rows.items() if r["group"]=="decision"}
        self.assertEqual(first,SELECTIONS.keys()-DISPUTES.keys())
        self.assertEqual({k:self.rows[k]["group"] for k in DISPUTES},DISPUTES)
        self.assertEqual({k for k,v in votes.items() if v["wide"]},set(SELECTIONS))
        self.assertEqual({k for k,v in votes.items() if v["narrow"]},
                         {"2024-23","2025-12","2026-5","2026-16",*DISPUTES})
        self.assertEqual(Counter(v["context"] for v in votes.values()),{"yes":26,"uncertain":2,"no":39})
        self.assertEqual({k for k,v in votes.items() if v["context"]=="uncertain"},{"2025-34","2025-47"})
        self.assertEqual({k for k,v in votes.items() if k.startswith("2025-") and v["context"]=="yes"},
                         {"2025-3","2025-12","2025-26","2025-29","2025-33","2025-42"})

    def test_later_review_coverage_and_uncertainty(self):
        counts = followup.check(self.later,self.pages,self.docs)
        self.assertEqual(tuple(counts[2025][f] for f in ("yes","uncertain","none_found")),(6,5,17))
        rest = {k:r["followup"] for k,r in self.rows.items() if "followup" in r}
        self.assertEqual(set(rest),{k for k,r in self.rows.items() if not r["matches"]})
        self.assertFalse(any("second" in self.rows[k] for k in rest))
        self.assertEqual(Counter(v["reading"] for v in rest.values()),{"yes":16,"uncertain":10,"none_found":37})
        self.assertEqual(Counter(v["reasons_by"].split()[-1] for v in rest.values()),
                         {"(5/5)":57,"(4/5)":4,"(3/5)":2})
        for status,expected in (("yes",{1,23,36,38,39,48}),("uncertain",{7,8,11,14,49})):
            self.assertEqual({k for k,v in rest.items() if k.startswith("2025-") and v["reading"]==status},
                             {f"2025-{n}" for n in expected})
        brown = rest["2025-7"]
        self.assertEqual((brown["reasons_by"],brown["focus"],brown["page"]),("Briggs (5/5)","41",15))

    def test_changing_a_speaker_in_the_locked_file_is_detected(self):
        original = Path.read_bytes
        def modified(path):
            data = original(path)
            if path == audit.HERE/"coding.tsv":
                return data.replace(b"Lord Leggatt",b"Lord Burrows",1)
            return data
        with patch.object(Path,"read_bytes",modified), self.assertRaisesRegex(ValueError,"Changed coding.tsv"):
            audit.build()

    def test_bad_occurrences_or_unreviewed_citations(self):
        for key,hits in (("2024-1","7,7"),("2024-1","8,7"),("2024-1","0"),
                         ("2024-1","17"),("2024-1","-"),("2025-10","10")):
            entries = deepcopy(self.coding)
            entries[key]["hits"] = hits
            with self.subTest(key=key,hits=hits), self.assertRaises(ValueError):
                self.replay(coding=entries)
        for key in ("2025-12","2025-7","2026-39"):
            entries = deepcopy(self.coding)
            if key in entries:
                entries.pop(key)
            else:
                entries[key] = entries["2025-12"]
            with self.assertRaisesRegex(ValueError,"Each and only"):
                self.replay(coding=entries)

    def test_changed_agreements_and_disagreements(self):
        for key,change,error in (
            ("2024-40",{"narrow_direct":"no"},"both disputed votes"),
            ("2026-37",{"narrow_direct":"no"},"both disputed votes"),
            ("2025-3",{"narrow_direct":"yes"},"Invalid narrow"),
            ("2025-12",{"reviewed_context":"uncertain"},"missing from context"),
            ("2025-33",{"wide_direct":"yes"},"Reconcile differences"),
            ("2025-34",{"reviewed_context":"unknown"},"Unclear context"),
        ):
            changed = deepcopy(self.votes)
            changed[self.rows[key]["citation"]].update(change)
            with self.subTest(key=key), self.assertRaisesRegex(ValueError,error):
                self.replay(votes=changed)

    def test_wrong_ordinal_pin_and_heading_evidence(self):
        for pins,error in (("overrule@81","Missing pinpoints"),("wrong@81,overrule@83","Unmatched"),
                           ("overrule@83,overrule@81","out of order"),
                           ("overrule@81,overrule@83()","Unmatched")):
            changed = deepcopy(self.votes)
            changed["[2024] UKSC 23"]["match_pins"] = pins
            with self.assertRaisesRegex(ValueError,error):
                self.replay(votes=changed)
        coding = deepcopy(self.coding)
        coding["2026-5"]["hits"] = "11"
        with self.assertRaisesRegex(ValueError,"Heading selected"):
            self.replay(coding=coding)

    def test_followup_wrong_address_focus_or_panel(self):
        for field,value,error in (
            ("reasons_by","Leggatt (2/5)","majority"),
            ("focus","9999","uncited focus"),
            ("paragraphs","1-6, 6-8","overlapping"),
            ("court_pdf",self.later[1]["court_pdf"],"PDF source"),
            ("court_html",self.later[1]["court_html"],"HTML source"),
        ):
            altered = deepcopy(self.later)
            altered[0][field] = value
            with self.assertRaisesRegex(ValueError,error):
                followup.check(altered,self.pages,self.docs)
        altered = deepcopy(self.rows["2025-7"])
        altered["followup"]["page"] = self.docs[altered["citation"]]["reading"]["pages"]+1
        with self.assertRaisesRegex(ValueError,"outside PDF"):
            audit.validate_readings([altered],self.docs)


if __name__ == "__main__":
    unittest.main()
