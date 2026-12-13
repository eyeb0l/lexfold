"""Controls for the 19 dated comparisons and the retained legislation receipts."""
from collections import Counter
from copy import deepcopy
import csv
import gzip
from hashlib import sha256
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import verify as audit
import dated
from compare import Incomparable

HERE = Path(__file__).resolve().parent
STORE = HERE / "evidence"
SECTION = "ukpga/1981/61/section/40A"
WELFARE = "ukpga/2012/5/section/10"
DAYS = ("2025-01-01", "2026-12-01")
SITE = "https://www.legislation.gov.uk/"
DIRECT = {
    "2025-6": ("ukpga/1981/61/section/40", "2025-02-26"),
    "2025-11": ("ukpga/1972/70/schedule/12/paragraph/42", "2025-03-26"),
    "2025-16": ("ukpga/2010/15/section/11", "2025-04-16"),
    "2025-27": ("ukpga/2000/36/section/2", "2025-07-23"),
    "2025-35": ("ukpga/1990/8/section/70", "2025-10-22"),
    "2025-36": ("uksi/1998/3132/rule/44.2", "2025-10-22"),
    "2025-49": (SECTION, "2025-12-18"),
}


class EditionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.archive = json.loads((STORE / "manifest.json").read_bytes())
        cls.docs = dated.evidence(STORE)
        cls.rows = dated.compare_all()
        cls.notes = {(n["case"],n["instrument"]):n for n in audit.annotations()}
        records = json.loads((HERE / "results.json").read_bytes())["records"]
        cls.short = {(r["case"],r["instrument"]) for r in records if r["method"]=="short"}
        cls.dates = {r["case"]:r["date"] for r in records}

    def test_identifiers_receipts_and_digests(self):
        self.assertEqual((len(self.archive),len(self.docs)),(65,64))
        for key, receipt in self.archive.items():
            self.assertEqual(receipt["url"], SITE + key + "/data.xml")
            if key=="uksi/2004/339/made":
                self.assertEqual(receipt["http"],404)
                self.assertTrue({"file","sha256"}.isdisjoint(receipt))
                self.assertNotIn(key, self.docs)
                continue
            self.assertEqual(receipt["http"],200)
            xml = gzip.decompress((STORE / receipt["file"]).read_bytes())
            self.assertEqual(sha256(xml).hexdigest(),receipt["sha256"])
        self.assertIn("uksi/2004/3391/made",self.docs)
        self.assertEqual(self.docs["uksi/2004/3391/made"].findtext(".//{*}title"),
                         "The Environmental Information Regulations 2004")

    def test_missing_digit_is_not_a_second_successful_capture(self):
        old = Path.read_text
        changed = deepcopy(self.archive)
        changed["uksi/2004/339/made"]["http"] = 200

        def altered(file, *args, **kwargs):
            if file == STORE / "manifest.json":
                return json.dumps(changed)
            return old(file,*args,**kwargs)

        with patch.object(Path, "read_text", altered):
            with self.assertRaisesRegex(ValueError,"incomplete identifier"):
                dated.evidence(STORE)

    def test_all_selection_days_and_hashes(self):
        with (HERE / "follow.tsv").open() as file:
            selected = list(csv.DictReader(file, delimiter="\t"))
        self.assertEqual(len(selected),19)
        self.assertEqual(len({r["path"] for r in selected}),16)
        self.assertEqual(len({r["case"] for r in selected}),12)
        expected = {(r["case"],r["path"],r["pin"],r["role"]) for r in selected}
        self.assertEqual({(r["case"],r["path"],r["pin"],r["role"]) for r in self.rows},expected)
        for row in self.rows:
            dates = [DAYS[0],self.dates[row["case"]],DAYS[1]]
            self.assertEqual(row["date"],dates[1])
            self.assertEqual([t["day"] for t in row["texts"]],dates)
            self.assertEqual(len(row["edits"]),2)
            for t in row["texts"]:
                self.assertEqual(t["url"], SITE + row["path"] + "/" + t["day"])
                blocks = dated.wording(self.docs,row["path"],t["day"])
                pairs = [(block.extent,block.text) for block in blocks]
                payload = json.dumps(pairs,ensure_ascii=False,separators=(",",":")).encode()
                self.assertEqual(sha256(payload).hexdigest(),t["digest"])
            hashes = [t["digest"] for t in row["texts"]]
            self.assertEqual(list(map(bool,row["edits"])), [hashes[0]!=hashes[1], hashes[1]!=hashes[2]])

    def test_direct_wording_changes_before_or_after_judgment(self):
        direct = [r for r in self.rows if r["role"]=="direct"]
        self.assertEqual(len(direct),7)
        self.assertEqual({r["case"]:(r["path"],r["date"]) for r in direct}, DIRECT)
        self.assertEqual({r["case"] for r in direct if r["edits"][0]}, {"2025-36","2025-49"})
        self.assertEqual({r["case"] for r in direct if r["edits"][1]}, {"2025-35"})
        self.assertEqual(Counter(r["role"] for r in self.rows),Counter({
            "direct":7,"neighbour":1,"comparator":3,"conditional":1,"borderline":2,
            "structure":1,"route":1,"short-name":3,
        }))

    def test_same_section_has_two_different_temporal_relationships(self):
        neighbour = next(r for r in self.rows if r["case"]=="2025-6" and r["role"]=="neighbour")
        later = next(r for r in self.rows if r["case"]=="2025-49" and r["role"]=="direct")
        self.assertEqual(neighbour["path"], SECTION)
        self.assertEqual(later["path"],SECTION)
        self.assertEqual((neighbour["edits"][0],later["edits"][1]),([],[]))
        self.assertEqual(neighbour["edits"][1],later["edits"][0])
        self.assertEqual({r["anchor"] for r in later["edits"][0] if r["anchor"].count("-")==2},
                         {"section-40A-2B","section-40A-2C","section-40A-2D"})
        self.assertNotEqual(neighbour["texts"][1]["digest"],later["texts"][1]["digest"])
        # The neighbouring provision uses additional judgment paragraphs.
        self.assertIn("31–33",neighbour["pin"])
        self.assertNotIn("31–33",self.notes["2025-6","ukpga/1981/61"]["paragraphs"])

    def test_staged_gates_around_both_changes(self):
        for path, before, after, phrase in (
            (SECTION,"2025-10-26","2025-10-27","continues to have effect during the appeal period"),
            (WELFARE,"2026-04-05","2026-04-06","a maximum of two"),
        ):
            day = lambda d: [(b.extent,b.text) for b in dated.wording(self.docs,path,d)]
            self.assertEqual(day(before),day(DAYS[0]))
            self.assertEqual(day(after),day(DAYS[1]))
            self.assertNotEqual(day(before),day(after))
            for d, present in ((before,path==WELFARE),(after,path==SECTION)):
                self.assertEqual(any(phrase in text for _,text in day(d)),present)

    def test_selection_rejects_duplicates_even_when_count_balances(self):
        incomplete = self.rows[:-1]
        for variant in (incomplete, [*self.rows,self.rows[0]], [*incomplete,self.rows[0]]):
            with self.assertRaisesRegex(ValueError, "Dated selection"):
                audit.dated(variant, self.notes, self.short)

    def test_follow_pin_date_and_role_are_bound_to_the_selected_case(self):
        for field,value in (("pin","1"),("date","2025-02-13"),("role","unknown")):
            changed = deepcopy(self.rows)
            changed[0][field] = value
            with self.assertRaisesRegex(ValueError,"Dated reading"):
                audit.dated(changed, self.notes, self.short)

    def test_role_changes_cannot_hide_in_the_same_total(self):
        notes = deepcopy(self.notes)
        first, second = notes["2025-11","nia/2011/25"], notes["2025-27","ukpga/1978/30"]
        first["role"],second["role"] = second["role"],first["role"]
        self.assertEqual(Counter(n["role"] for n in notes.values()),
                         Counter(n["role"] for n in self.notes.values()))
        with self.assertRaisesRegex(ValueError,"Reading role"):
            audit.dated(self.rows, notes, self.short)
        with self.assertRaisesRegex(ValueError,"Short-name"):
            audit.dated(self.rows, self.notes, self.short - {("2025-25", "uksi/1998/3132")})

    def test_same_instrument_wrong_day_and_nearby_section(self):
        changed = deepcopy(self.rows)
        adjacent = next(r for r in changed if r["role"]=="neighbour")
        direct = next(r for r in changed if r["case"]=="2025-49" and r["role"]=="direct")
        adjacent["texts"][1] = direct["texts"][1]
        with self.assertRaisesRegex(ValueError,"Mismatched edition"):
            audit.dated(changed, self.notes, self.short)
        with self.assertRaises(Incomparable):
            dated.inspect(self.docs[SECTION+"/2025-02-26"], SECTION[:-1], "2025-02-26")
        with self.assertRaises(Incomparable):
            dated.inspect(self.docs[SECTION+"/2025-02-26"], SECTION, "2025-12-18")

    def test_versions_can_start_earlier_but_never_later(self):
        root = self.docs[SECTION+"/2025-02-26"]
        self.assertEqual(root.findtext(".//{*}valid"),"2023-12-15")
        self.assertTrue(dated.inspect(root,SECTION,"2025-02-26")["main"])
        for date in ("2025-02-27","impossible",""):
            changed = deepcopy(root)
            changed.find(".//{*}valid").text = date
            with self.assertRaises(Incomparable):
                dated.inspect(changed,SECTION,"2025-02-26")

    def test_excluded_edition_and_unresolved_branch(self):
        root = self.docs[SECTION+"/2025-02-26"]
        for attribute,value in (("Status","Repealed"),("Status","Prospective"),("Match","false"),
                                ("RestrictStartDate","2025-02-27"),("RestrictEndDate","2025-02-25"),
                                ("AltVersionRefs","missing"), ("DocumentURI","https://example.invalid/wrong")):
            changed = deepcopy(root)
            changed.find(".//{*}P1").set(attribute, value)
            with self.subTest(attribute=attribute,value=value),self.assertRaises(Incomparable):
                dated.inspect(changed,SECTION,"2025-02-26")

    def test_missing_and_duplicated_amending_provision(self):
        key = "ukpga/2025/25/enacted"
        with self.assertRaisesRegex(ValueError,"Missing or repeated"):
            dated.quote(self.docs,key,"missing")
        root = deepcopy(self.docs[key])
        root.append(deepcopy(root.find(".//*[@id='section-1-2']")))
        with self.assertRaisesRegex(ValueError,"Missing or repeated"):
            dated.check_controls({**self.docs,key:root})

    def test_misplaced_assessment_date_is_rejected(self):
        key = "ukpga/2026/13/enacted"
        root = deepcopy(self.docs[key])
        provision = root.find(".//*[@id='section-1-4']")
        link = provision.find(".//{*}InternalLink")
        self.assertIn("6 April 2026",link.tail)
        link.tail = link.tail.replace("6 April 2026","5 April 2026")
        with self.assertRaisesRegex(ValueError,"Assessment periods"):
            dated.check_controls({**self.docs,key:root})


if __name__ == "__main__":
    unittest.main()
