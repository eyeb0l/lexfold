"""In-memory counterexamples and integrity checks. No downloads or Lean dependency."""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
import csv
from dataclasses import replace
from itertools import combinations
import json
import sqlite3
import unittest

from breadth import table
from dictionary import assignments, certify, challenge, conflicts
from evidence import HERE, STUDY, inputs, read, reduce_text, validate
from grammar import MARKER, find_junctions, reports
from grouping import FORWARD, REVERSE, describe, experiment, sensitivities
from observations import Site, all_sites, extract, match_pdf
from proof import inventory, witness_block
from secondary import align, check as check_second
from timing import chronology, timing
from verify import comparisons, material, notes


def matches(text):
    return [hit for marker in MARKER.finditer(text) for hit in find_junctions(text, marker.start())]


def row(label, i=1, owner="2024-3"):
    marker, = extract(reduce_text([label]))
    return Site(owner, i, 1, "1", 1, "X", 1, marker)


FIRST = "[2014] UKSC 12"
RPT = "[2015] 2 AC 214"
BASE = FIRST + "; " + RPT


class Grammar(unittest.TestCase):
    def test_seven_court_forms(self):
        for raw in (FIRST, "[2011] EWCA Civ 1", "[2013] EWCA Crim 31", "[2006] UKHL 24",
                    "[2007] UKPC D1", "[2009] UKPC 36", "[2014] EWHC 28 (QB)"):
            with self.subTest(raw=raw):
                site = row(raw + "; " + RPT)
                self.assertTrue(site.mark.standard)
                self.assertEqual(site.n.label, raw)
                self.assertEqual(site.r.label, RPT)

    def test_legible_variants(self):
        for label in ("[2014] U.K.S.C 12", "[2014] ukSc 12", "[2014] UKS C 12", "[2014]UKSC12"):
            with self.subTest(label=label):
                result = row(label + ",[2015]2 AC 214")
                self.assertTrue(result.mark.complete)
                self.assertFalse(result.mark.standard)
                self.assertEqual(result.n.label, FIRST)
                self.assertEqual(result.r.label, RPT)

    def test_reverse_and_chain(self):
        pair = row(RPT + ", " + FIRST)
        self.assertEqual(pair.mark.order, "RN")
        chain = RPT + "; " + FIRST + "; [2014] 1 WLR 351"
        self.assertCountEqual([r[5] for r in matches(chain)], ["NR", "RN"])
        with self.assertRaisesRegex(ValueError, "chain"):
            extract(reduce_text([chain]))

    def test_intervening_text_and_pin(self):
        for sep in (" and ", ", 222, ", " per X, ", " [142], ", ", at [6], ", " and 16; "):
            self.assertFalse(matches(FIRST + sep + RPT))
            self.assertFalse(matches(RPT + sep + FIRST))
        self.assertEqual(row(BASE + ", 220-221 at [17]").r.page, "214")
        self.assertFalse(matches(FIRST + "; [2015] 2 AC, para 123"))

    def test_short_number_and_non_reports(self):
        for cite in ("2015 2 AC 214", "[2015] 2 Unknown 214", "(2015) 45 Legal Studies 149",
                     "[2015] 1 AC 214A", "[2015] 3 WLR 0", "[2015] WLR [12]", "[2015] WLR"):
            self.assertFalse(matches(FIRST + "; " + cite), cite)
        self.assertEqual(row(FIRST + ", (2015) 144 BMLR 136").r.year, "(2015)")
        self.assertEqual(row(FIRST + "; [2015] ETMR [56]").r.page, "[56]")
        self.assertEqual(row(FIRST + "; [2015] PIQR P17").r.page, "P17")

    def test_split_junction_and_privacy(self):
        book = reduce_text(["Secret name " + FIRST + ";", RPT + " private material"])
        self.assertEqual(extract(book)[0].r.label, RPT)
        for term in ("Secret", "name", "private", "material"):
            self.assertNotIn(term, json.dumps(book))

    def test_ordinary_words_do_not_complete_neutral(self):
        for label in ("[2011] EWCA 13", "[2013] EWHC 483", "[2018] UKSC", "2016 UKHL 18"):
            if label.startswith("[2013] EWHC"):
                site = row(label + "; " + RPT)
                self.assertEqual(site.mark.status, "division omitted, paired")
            else:
                self.assertFalse(matches(label + "; " + RPT))
        self.assertFalse(MARKER.search("the UK scope of the duty"))

    def test_series_and_page_preserved(self):
        m = row(FIRST + ", [2014] 1 W.L.R. 16")
        self.assertEqual((m.r.series, m.r.variant), ("W.L.R.", "WLR"))
        self.assertNotEqual(row(FIRST + "; [2014] 2 All ER (Comm) 123").r.series, "All ER")
        self.assertEqual(len(list(reports(BASE + "; [2015] 2 AC 214"))), 2)

    def test_report_years_and_special_markers(self):
        d = extract(reduce_text(["[2016] UKSC 51; 2017 SC (UKSC) 29. UKSC 2025/1234."]))
        self.assertEqual([m.status for m in d], ["bare report year", "report series", "docket"])
        self.assertEqual(d[0].r.label, "2017 SC (UKSC) 29")

    def test_two_competing_chambers(self):
        a = row("[2012] EWHC 77 (Ch); [2012] 2 WLR 10")
        b = row("[2012] EWHC 77 (QB); [2012] 2 WLR 10", 2)
        with self.assertRaisesRegex(ValueError, "Ambiguous"):
            sensitivities([a, b])

    def test_boundary_guards(self):
        self.assertEqual(align("[2 014] UK SC 12", 8, FIRST, 7), (0, 16))
        with self.assertRaisesRegex(ValueError, "Unconsumed"):
            align("[2014] UKSC 123", 7, FIRST, 7)
        with self.assertRaisesRegex(ValueError, "suffix"):
            align("[2014] UKSC 19", 7, FIRST, 7)


class Identification(unittest.TestCase):
    def test_other_series_do_not_conflict(self):
        rows = [row(BASE), row(FIRST + "; [2015] 1 WLR 556", 2)]
        self.assertFalse(conflicts(rows, "full"))
        self.assertEqual(describe(rows, REVERSE, "any_series")[0]["warnings"], 1)

    def test_missing_volume_is_observable(self):
        rows = [row(BASE), row(FIRST + "; [2015] AC 214", 2)]
        self.assertFalse(describe(rows, FORWARD)[1])
        self.assertEqual(describe(rows, REVERSE)[0]["warnings"], 1)

    def test_number_only_fails(self):
        rows = [row(BASE), row("[2014] UKHL 12; " + RPT, 2)]
        self.assertTrue(describe(rows, FORWARD)[1])
        self.assertFalse(describe(rows, FORWARD, "number_only")[1])

    def test_condition_for_detection(self):
        rows = [row(BASE, i) for i in range(1, 4)] + [row(BASE, 1, "2025-2")]
        for direction in (FORWARD, REVERSE):
            result = experiment(rows, direction)
            self.assertEqual((result["one_site"], result["one_site_within"],
                              result["one_decision"], result["whole_group"]), (4, 3, 2, 0))
            single = experiment(rows[:1], direction)
            self.assertEqual((single["one_site"], single["whole_group"]), (0, 0))
            together = experiment(rows[:3], direction)
            self.assertEqual((together["one_site"], together["one_decision"]), (3, 0))

    def test_packing_compared_with_exhaustive_enumeration(self):
        # A fork of two conflicts where the same removal solves both.
        rows = [row(BASE), row(FIRST + "; [2015] 2 AC 215", 2), row("[2014] UKSC 13; " + RPT, 3)]
        choices = []
        for k in range(len(rows)+1):
            for skipped in combinations(rows, k):
                if assignments([s for s in rows if s not in skipped], "full"):
                    choices.append(sorted(x.code for x in skipped))
            if choices:
                break
        self.assertEqual(certify(rows)["choices"], choices)
        self.assertEqual(choices, [["2024-3-001"]])

    def test_bound_not_always_achieved(self):
        # One key, three different answers. One disjoint edge is insufficient.
        rows = [row(f"[2014] UKSC {i}; " + RPT, i) for i in range(1, 4)]
        with self.assertRaisesRegex(ValueError, "not sharp"):
            certify(rows)

    def test_duplicate_occurrences(self):
        with self.assertRaisesRegex(ValueError, "Duplicate occurrence"):
            certify([row(BASE), row(BASE)])


class Files(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = inputs()
        cls.choices, _, _, cls.sources, _ = cls.inputs
        cls.data = material()
        cls.sites, cls.editions, cls.gaps, cls.forms = all_sites(cls.data, cls.inputs)
        cls.full = [s for s in cls.sites if s.mark.complete]
        cls.by_id = {s.code:s for s in cls.sites}
        cls.measures = table(cls.sites, cls.editions, cls.forms)
        cls.profile, cls.warnings = sensitivities(cls.sites)
        cls.model = challenge(cls.sites, cls.choices)

    def test_marker_totals(self):
        observed = self.measures
        self.assertEqual([observed[k] for k in ("html","pdf","incl_front","markers","parsed","paired")],
                         [161,130,1821,1768,1746,1490])
        self.assertEqual(observed["order"], {"NR":1490})
        self.assertEqual(len(observed["through"]), 7)
        self.assertEqual(observed["matching_year"], ["2025-10-001"])
        self.assertEqual(observed["annex"]["distinct"], 20)
        self.assertEqual(observed["annex"]["also_in_same_judgment"], 18)

    def test_opinions_headings_and_annex(self):
        self.assertEqual([self.by_id[k].pin for k in self.measures["headings"]],
                         ["heading before 131", "heading before 125"])
        self.assertTrue(all(s.writer and s.page for s in self.full if s.opinion))
        self.assertEqual(Counter(r.opinion for r in self.full if r.key == "2025-10" and
                                 r.r.label == "[2019] Bus LR 1166"), {1:1, 3:2, 4:1})
        self.assertFalse(self.by_id["2026-24-048"].writer)

    def test_observed_conflicts(self):
        self.assertEqual(notes(self.sites, self.warnings)[FORWARD], 3)
        self.assertEqual(notes(self.sites, self.warnings)[REVERSE], 5)
        for mode, expected in [("all",(3,5)), ("no_control",(2,5)), ("no_rukhadze",(2,4)),
                               ("number_only",(2,5)), ("allow_missing_division",(4,5)),
                               ("bare_scottish_year",(3,6)), ("any_series",(3,28))]:
            self.assertEqual(tuple(self.profile[mode][d]["warnings"] for d in (FORWARD,REVERSE)), expected)

    def test_covered_edges_exact(self):
        main = self.model["main"]
        self.assertEqual((len(main["edges"]), main["tested"], main["solutions"], main["maximum"]),
                         (13, 256, 16, 1482))
        self.assertEqual(main["always"], ["2024-1-012", "2024-17-014", "2024-3-011", "2025-10-001"])
        for candidate in main["choices"]:
            self.assertEqual(len(set(candidate)), 8)
            self.assertTrue(assignments([s for s in self.full if s.code not in candidate], "full"))
        self.assertEqual(self.model["spelling"], main)
        self.assertEqual(self.model["allow_missing"]["solutions"], 32)
        dup = self.model["count_each_url"]
        self.assertEqual((dup["remove"], dup["solutions"]), (11,4))
        self.assertIn("2024-26x1-013", dup["always"])

    def test_bad_packing(self):
        bad = deepcopy(self.model["main"])
        bad["witness"][1] = bad["witness"][0]
        with self.assertRaisesRegex(ValueError, "Not a packing"):
            witness_block(self.full, bad)

    def test_swapped_identifiers_same_totals(self):
        changed = list(self.full)
        a = changed.index(self.by_id["2025-10-001"])
        b = changed.index(self.by_id["2025-10-025"])
        changed[a] = replace(changed[a], mark=changed[b].mark)
        changed[b] = replace(changed[b], mark=self.full[a].mark)
        with self.assertRaisesRegex(ValueError, "Witness inputs"):
            inventory(changed, self.model["main"])

    def test_bad_secondary(self):
        data = self.data
        k = "[2024] UKSC 17"
        bad = deepcopy(data["second"][k])
        bad["checks"][9][2] = bad["checks"][9][2].replace("UKSC","UKHL")
        with self.assertRaisesRegex(ValueError, "Different printed"):
            check_second(bad, data["pdf"][k])
        bad = deepcopy(data["second"][k])
        bad["checks"][9][0] += 1
        with self.assertRaisesRegex(ValueError, "Different page"):
            check_second(bad, data["pdf"][k])

    def test_nonidentical_engines(self):
        results = comparisons(self.data, self.sites, self.choices, self.sources)
        self.assertEqual(results["second"]["raw_pairs"], 1487)
        self.assertEqual(set(results["second"]["missed"]), {"2024-37-010", "2025-39-002", "2025-49-004"})
        self.assertEqual(len(results["wider"]["after"]), 10)
        self.assertEqual(results["wider"]["before"], [])
        self.assertEqual(len(self.gaps), 4)

    def test_raw_offsets(self):
        book = deepcopy(self.data["pdf"]["[2024] UKSC 17"])
        book["markers"][0][0] += 1
        with self.assertRaisesRegex(ValueError, "Report-first|masked pairs"):
            extract(book)
        book["starts"][1] = 0
        with self.assertRaisesRegex(ValueError, "lengths"):
            validate(book, len(book["starts"]), book["size"])

    def test_edition_reordering(self):
        primary = self.data["pdf"]["[2024] UKSC 17"]
        rows = [s for s in self.sites if s.key == "2024-17"]
        rows[9],rows[13] = rows[13],rows[9]
        with self.assertRaisesRegex(ValueError, "disagrees"):
            match_pdf(rows, primary, "2024-17")

    def test_timing(self):
        summary, passages, peers = timing(self.sites, self.choices)
        self.assertEqual((len(passages), len(peers)), (97, 2980))
        self.assertEqual(summary["chronology"]["after"]["missing"], {"later":5, "never":2})
        self.assertEqual(summary["chronology"]["after"]["edges_paired"],24)
        self.assertTrue(all(r["timing"]=="after" for r in passages if not r["paired"]))
        self.assertEqual({r["at"] for r in passages if not r["paired"]}, {"","2025-29-020","2025-43-011"})

    def test_timing_controls(self):
        raw = read(STUDY/"chronology/results.json")["pairs"]
        for key in ("block", "page", "ordinal", "pin"):
            bad = deepcopy(raw)
            site = bad[0]["sites"][0]
            site[key] = "wrong" if key=="pin" else site[key]+1
            with self.subTest(key=key), self.assertRaises(ValueError):
                chronology(self.sites,self.choices,bad)
        raw[0]["timing"] = "before"
        with self.assertRaisesRegex(ValueError, "interval"):
            chronology(self.sites,self.choices,raw)


class PublishedTable(unittest.TestCase):
    """Recount from the reader's table, without using the scanner or grouping code."""

    def setUp(self):
        self.record = read(HERE / "results.json")
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.execute("CREATE TABLE pairs (site TEXT PRIMARY KEY, owner TEXT, neutral TEXT,"
                        " series TEXT, report TEXT)")
        columns = ("code", "citation", "neutral", "series", "report")
        with (HERE / "occurrences.tsv").open(encoding="utf-8", newline="") as source:
            records = csv.DictReader(source, delimiter="\t")
            self.db.executemany("INSERT INTO pairs VALUES (?, ?, ?, ?, ?)",
                                (tuple(r[c] for c in columns) for r in records if r["category"] == "pair"))
        self.assertEqual(self.db.execute("SELECT count(*) FROM pairs").fetchone(), (1490,))

    def test_sql_group_coverage_and_changes(self):
        for direction, keys, answer in (("from_report", "report", "neutral"),
                                         ("from_neutral_in_series", "neutral, series", "report")):
            groups = self.db.execute(f"""
                SELECT count(*), count(DISTINCT owner), count(DISTINCT {answer})
                FROM pairs GROUP BY {keys}
            """).fetchall()
            summary = self.record["scopes"]["all"][direction]
            self.assertEqual(len(groups), summary["keys"])
            self.assertEqual(sum(n for n, _, _ in groups if n > 1), summary["with_peer"])
            self.assertEqual(sum(n for n, j, _ in groups if j > 1), summary["with_another_decision"])
            self.assertEqual(sum(v > 1 for _, _, v in groups), summary["warnings"])
            # One fresh value splits a consistent group exactly when a peer is left.
            sizes = [(n, j) for n, j, v in groups if v == 1]
            trials = self.record["mutations"][direction]
            self.assertEqual(sum(n for n, _ in sizes), trials["eligible_sites"])
            self.assertEqual(sum(n for n, _ in sizes if n > 1), trials["one_site"])
            self.assertEqual(sum(j for _, j in sizes), trials["decision_keys"])
            self.assertEqual(sum(j for _, j in sizes if j > 1), trials["one_decision"])

    def test_all_subsets_without_assuming_any_bound(self):
        edges = self.db.execute("""
            SELECT a.site, b.site FROM pairs a JOIN pairs b ON a.site < b.site
            WHERE (a.report = b.report AND a.neutral <> b.neutral)
               OR (a.neutral = b.neutral AND a.series = b.series AND a.report <> b.report)
            ORDER BY a.site, b.site
        """).fetchall()
        main = self.record["dictionary"]["main"]
        self.assertEqual([list(e) for e in edges], main["edges"])
        # Isolated rows can always be retained. One bit per disputed row makes
        # it practical to check all 2^21 subsets, including non-minimal ones.
        sites = sorted({site for edge in edges for site in edge})
        self.assertEqual(len(sites), 21)
        bits = {site: 1 << i for i, site in enumerate(sites)}
        links = [bits[x] | bits[y] for x, y in edges]
        best, winners = len(sites), []
        for mask in range(1 << len(sites)):
            if not all(mask & link for link in links):
                continue
            if mask.bit_count() < best:
                best, winners = mask.bit_count(), []
            if mask.bit_count() == best:
                winners.append([site for site in sites if mask & bits[site]])
        self.assertEqual(best, main["remove"])
        self.assertEqual(sorted(winners), main["choices"])


if __name__ == "__main__":
    unittest.main()
