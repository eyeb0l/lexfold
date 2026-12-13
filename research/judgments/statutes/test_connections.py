"""Independent literal search and adversarial checks on the restricted Court records."""
from collections import Counter
from copy import deepcopy
import csv
import json
import lzma
from pathlib import Path
import unittest
from unittest.mock import patch

import verify as audit
import projection

HERE = Path(__file__).resolve().parent
WORKING = ("2024-29", "uksi/1998/1833")
PLANNING = ("2025-11", "nia/2011/25")
RULES = "uksi/1998/3132"


def load(path):
    return json.loads((HERE / path).read_bytes())


def literal(lines, terms):
    """Search one string at a time. Work out block numbers by counting earlier ends."""
    joined = " ".join(lines)
    ends, cursor = [], 0
    for line in lines:
        cursor += len(line)
        ends.append(cursor)
        cursor += 1

    def word(ch):
        return ch.isalnum() or ch == "_"

    def locate(offset):
        return 1 + sum(end <= offset for end in ends)

    hits = []
    for term, key in terms.items():
        cursor = 0
        while (pos := joined.find(term, cursor)) >= 0:
            cursor = pos + 1
            end = pos + len(term)
            if (pos and word(joined[pos-1])) or (end < len(joined) and word(joined[end])):
                continue
            hits.append((pos, key, locate(pos), locate(end-1)))
    return [(key, a, b) for _, key, a, b in sorted(hits)]


class ConnectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.judgments = {r["key"]:r for r in load("../results.json")["records"]}
        cls.matches = load("matches.json")
        cls.index = json.loads(lzma.decompress((HERE / "projection.json.xz").read_bytes()))
        cls.published = load("results.json")
        cls.rows = {(r["case"],r["instrument"]):r for r in cls.published["records"]}
        cls.names = {d["title"].removeprefix("The ").lower():d["id"]
                     for d in load("../../../data/analysis.json")["summary"]}
        cls.aliases = {"civil procedure rules": "civil procedure rules", "cpr": "cpr"}
        cls.scans = {digest: literal(lines, cls.names) for digest, lines in cls.index["texts"].items()}
        cls.html, cls.pdf, cls.single, cls.short = (Counter() for _ in range(4))
        for case, versions in cls.matches.items():
            main = versions["html"][0]["digest"]
            pdf = versions["pdf"]["digest"]
            cls.html.update((case, law) for law, *_ in cls.scans[main])
            cls.pdf.update((case, law) for law, *_ in cls.scans[pdf])
            # Search each page afresh. Discarding first != last here would reuse
            # the precise assumption behind the page-break diagnostic.
            for page in cls.index["texts"][pdf]:
                cls.single.update((case, law) for law, *_ in literal([page], cls.names))
            if cls.judgments[case]["year"] == 2025:
                cls.short.update((case, RULES) for _ in literal(cls.index["texts"][main], cls.aliases))

    def test_all_versions_and_positions(self):
        self.assertEqual(len(self.judgments), 130)
        self.assertEqual(len(self.names), 61)
        self.assertEqual(len(self.scans), 263)
        self.assertEqual(sum(len(v["html"]) for v in self.matches.values()), 161)
        for case, bundle in self.matches.items():
            for item in [*bundle["html"], bundle["pdf"]]:
                def signature(field):
                    return [(r["target"],r["first"],r["last"]) for r in item[field]]
                digest = item["digest"]
                self.assertEqual(self.scans[digest], signature("titles"), case)
                if self.judgments[case]["year"] == 2025:
                    self.assertEqual(literal(self.index["texts"][digest], self.aliases),
                                     signature("procedure"), case)
                else:
                    self.assertNotIn("procedure", item)

    def test_same_95_are_different_sets(self):
        self.assertEqual((len(self.html), len(self.single), len(self.pdf)), (95,95,96))
        self.assertEqual((self.html.total(), self.single.total(), self.pdf.total()), (179,179,180))
        self.assertEqual(len(self.html.keys() & self.single.keys()), 94)
        # Multiplicities matter. Losing a repeat can leave the set unchanged.
        self.assertEqual(self.html - self.single, Counter({PLANNING:1}))
        self.assertEqual(self.single - self.html, Counter({WORKING:1}))
        self.assertEqual(self.pdf, self.html + Counter({WORKING:1}))
        self.assertEqual(self.pdf, self.single + Counter({PLANNING:1}))
        self.assertEqual([len({i for _,i in c}) for c in (self.html,self.single,self.pdf)], [33,32,33])
        self.assertEqual(self.published["summary"]["common"], 94)

    def test_page_break_and_missing_spaces_are_different_failures(self):
        def locations(pair, edition):
            key, law = pair
            bundle = self.matches[key]
            record = bundle["html"][0] if edition == "html" else bundle["pdf"]
            return [(first,last) for name,first,last in self.scans[record["digest"]] if name==law]
        self.assertEqual(locations(PLANNING,"html"), [(56,56)])
        self.assertEqual(locations(PLANNING,"pdf"), [(11,12)])
        self.assertEqual(locations(WORKING,"html"), [])
        self.assertEqual(locations(WORKING,"pdf"), [(11,11)])
        for text in ("theWorking TimeRegulations 1998", "Working Time Regulations 1998_",
                     "XWorking Time Regulations 1998"):
            self.assertEqual(audit.search([text], projection.TITLES, projection.LOOKUP), [])
        raw = ["The Working Time", "Regulations 1998."]
        self.assertEqual(projection.signature(audit.search(raw, projection.TITLES, projection.LOOKUP)),
                         [(WORKING[1],1,2)])

    def test_repeated_mentions_and_row_status(self):
        self.assertEqual(len(self.published["records"]), 106)
        self.assertEqual(set(self.rows), self.html.keys() | self.pdf.keys() | self.short.keys())
        self.assertEqual(Counter(r["method"] for r in self.rows.values()),
                         Counter(title=95, short=10, pdf=1))
        for pair, row in self.rows.items():
            self.assertEqual((row["title_count"],row["pdf_count"],row["short_count"]),
                             (self.html[pair],self.pdf[pair],self.short[pair]), pair)
            method = "title" if self.html[pair] else "short" if self.short[pair] else "pdf"
            self.assertEqual(row["method"], method, pair)
            self.assertEqual(row["date"], self.judgments[pair[0]]["handed"])
            self.assertEqual(row["id"], "uksc-"+pair[0]+"-"+pair[1].replace("/", "-"))
        self.assertEqual(self.html["2025-16", "ukpga/2010/15"], 8)
        self.assertEqual(self.rows[WORKING]["role"], "unread")

    def test_years_and_short_names(self):
        expected = {2024:(43,17,16,24,52), 2025:(49,24,26,44,76), 2026:(38,18,18,27,51)}
        for year, counts in expected.items():
            cohort = {k for k,v in self.judgments.items() if v["year"]==year}
            hits = {k:n for k,n in self.html.items() if k[0] in cohort}
            self.assertEqual((len(cohort),len({k for k,_ in hits}),len({i for _,i in hits}),
                              len(hits),sum(hits.values())), counts)
        self.assertEqual((len(self.short),self.short.total()), (12,28))
        self.assertEqual(self.html.keys() & self.short.keys(), {("2025-36", RULES), ("2025-48", RULES)})
        self.assertEqual(audit.search(["CPRs XCPR CPR_ 1CPR"], audit.CPR), [])
        self.assertEqual(projection.signature(audit.search(["CPR.", "Civil Procedure", "Rules"], audit.CPR)),
                         [("cpr",1,1), ("civil procedure rules",2,3)])

    def test_roles_and_selection_boundaries(self):
        with (HERE / "annotations.tsv").open() as file:
            annotations = list(csv.DictReader(file, delimiter="\t"))
        primary = {p for p in self.html if self.judgments[p[0]]["year"]==2025}
        extra = self.short.keys() - primary
        self.assertEqual(len(annotations),54)
        self.assertEqual({(r["case"],r["instrument"]) for r in annotations},primary | extra)
        for note in annotations:
            record = self.rows[note["case"],note["instrument"]]
            self.assertEqual((record["role"],record["reading"]), (note["role"],note["note"]))
            self.assertEqual(", ".join(p["paragraphs"] for p in record["pinpoints"]), note["paragraphs"])
        self.assertEqual(Counter(self.rows[k]["role"] for k in primary),
                         Counter(direct=7, route=10, comparison=15, mention=9, conditional=1, borderline=2))
        self.assertEqual(Counter(self.rows[k]["role"] for k in extra),
                         Counter(route=4, mention=3, comparison=1, borderline=2))
        self.assertEqual({p for p,r in self.rows.items() if r["role"]=="unread"},
                         set(self.rows) - (primary | extra))
        self.assertEqual({law:r["role"] for (case,law),r in self.rows.items() if case=="2025-11"},
                         {"ukpga/1972/70":"direct","nia/2011/25":"comparison","nia/2014/8":"comparison"})
        self.assertEqual({law for (case,law),r in self.rows.items()
                          if case=="2025-19" and r["role"]=="borderline"}, {"ukpga/1971/77","ukpga/1981/61"})
        self.assertEqual({case for (case,law),r in self.rows.items()
                          if law==RULES and r["role"]=="borderline"}, {"2025-25","2025-30"})

    def test_duplicate_or_substituted_pair_even_at_constant_total(self):
        notes = projection.annotations()
        keys = {(x["case"],x["instrument"]) for x in notes}
        for changes in (notes[1], {"case":"2024-29","instrument":WORKING[1]},
                        {"role":"unknown"}, {"note":"Missing."}):
            changed = deepcopy(notes)
            changed[0].update(changes)
            with self.assertRaises(ValueError):
                audit.editorial(changed, keys)
        with self.assertRaisesRegex(ValueError, "All 2025 pairs"):
            audit.editorial(notes[:-1], keys)

    def test_pinpoint_counts_and_pages(self):
        pins = self.index["pins"]
        self.assertEqual((len(pins),sum(map(len,pins.values()))), (31,208))
        self.assertEqual(len({(case,p["page"]) for case,ns in pins.items() for p in ns.values()}),117)
        self.assertEqual((pins["2025-11"]["38"]["block"], pins["2025-11"]["38"]["page"]),(56,11))
        self.assertEqual(pins["2024-29"]["41"]["page"],11)
        for (key,number),(block,page) in projection.DUPLICATES.items():
            item = pins[key][str(number)]
            self.assertEqual((item["block"],item["page"]),(block,page))
        self.assertEqual(projection.unpack("38, 81–84"),[38,81,82,83,84])
        for invalid in ["1–1","3–2","3, 2","2, 2","3–5, 5","0","4-5","3,4","04"]:
            with self.assertRaises(ValueError):
                projection.unpack(invalid)

    def test_ambiguous_quotation_requires_an_explicit_choice(self):
        lines = ["1. This sufficiently long numbered opening"]
        repeated = lines * 2
        with self.assertRaises(ValueError):
            projection.align("other",{1},repeated,lines)
        with self.assertRaisesRegex(ValueError,"Revisit the duplicate"):
            projection.align("2025-2",{6},["6. Simple opening phrase"],["6. Simple opening phrase"])
        with self.assertRaises(ValueError):
            projection.align("other",{1},lines,["11. This sufficiently long numbered opening"])

    def test_mask_that_preserves_totals_but_changes_the_law(self):
        doc = self.matches["2025-11"]["pdf"]
        version = load("../papers.json")["documents"]["[2025] UKSC 11"]["reading"]
        lines = self.index["texts"][doc["digest"]]
        changed = deepcopy(doc)
        changed["titles"][1]["target"],changed["titles"][2]["target"] = (
            changed["titles"][2]["target"],changed["titles"][1]["target"])
        with self.assertRaisesRegex(ValueError,"Search cannot"):
            audit.check_document(changed,version,lines,2025)
        with self.assertRaisesRegex(ValueError,"page count"):
            audit.check_document(doc,version,[*lines,"x"],2025)
        with self.assertRaisesRegex(ValueError,"Version identity"):
            audit.check_document(doc,{**version,"sha256":"0"*64},lines,2025)
        with self.assertRaisesRegex(ValueError,"Unexpected vocabulary"):
            audit.check_document(doc,version,["unmaskedword",*lines[1:]],2025)

    def test_page_progress_date_and_pin_spelling(self):
        # Only isolate the text search here. The integration replay exercises
        # the unmodified check for all 291 Court versions.
        with patch.object(audit,"check_document"):
            wrong = {**self.judgments, "2025-11":{**self.judgments["2025-11"],"handed":"2025-03-27"}}
            with self.assertRaisesRegex(ValueError,"Metadata mismatch"):
                audit.audit_documents(wrong,self.index,self.matches)
            for key, value in (("82", {"page":22}), ("081", {})):
                pins = deepcopy(self.index["pins"])
                pins["2025-11"][key] = {**pins["2025-11"]["81"], **value}
                if key == "82":
                    pins["2025-11"][key]["block"] += 1
                with self.assertRaisesRegex(ValueError,"Invalid paragraph alignment|Unmatched pinpoints"):
                    audit.audit_documents(self.judgments,{**self.index,"pins":pins},self.matches)

    def test_published_replay_and_label_legend(self):
        rebuilt = audit.compile_tables()
        self.assertEqual(rebuilt, self.published)
        self.assertEqual(rebuilt["labels"], {
            "direct":"Direct application", "route":"Part of the reasoning", "comparison":"Comparison",
            "mention":"Background", "conditional":"Conditional answer", "borderline":"Borderline"})


if __name__ == "__main__":
    unittest.main()
