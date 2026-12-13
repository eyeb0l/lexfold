"""Offline mutations and archived examples for the dated HTML comparison."""

from collections import Counter
from copy import deepcopy
from datetime import date
import json
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

import verify_display as v

URL = v.SITE + "ukpga/1971/77/section/15/" + v.DAY
DAY = "2025-02-24"
HEADING = "Valid from 24/02/2025"


def body(markup):
    return v.projection(ET.fromstring(f'<div xmlns="{v.XHTML[1:-1]}">{markup}</div>'), DAY)


def block(text, heading=HEADING):
    return (f'<div class="LegBlockNotYetInForce"><p class="LegBlockNotYetInForceHeading">'
            f'<span>{heading}</span></p>{text}</div>')


def page(snippet, alt="/ukpga/1971/77/section/15/2025-01-01/data.xml"):
    return (f'<html xmlns="{v.XHTML[1:-1]}"><head><link rel="alternate" href="{alt}"/>'
            f'<link rel="canonical" href="{URL.rsplit("/", 1)[0]}"/></head>'
            f'<body><p class="warning">Open whole Act</p><div id="changesOverTime">'
            '<p class="warning">Version Superseded: 02/10/2000</p></div>'
            f'{snippet}</body></html>').encode()


class Body(unittest.TestCase):
    def test_non_body_labels_and_editorial_material(self):
        number = '<span class="LegDS LegP1No">32B</span>'
        heading = '<span class="LegP1GroupTitleFirst">Appeals</span>'
        notes = ('<div class="LegAnnotations">Sch. 2 repealed</div>'
                 '<div class="eniw">Explanatory Notes</div>'
                 '<span class="LegExtentRestriction">E+W</span>')
        self.assertEqual(body(notes)["display"], "blank")
        self.assertEqual(body(number + notes)["display"], "number_only")
        self.assertEqual(body(number + heading + notes)["display"], "heading_only")
        text = body(number + heading + notes + ". . .")
        self.assertEqual(text["display"], "heading_and_dots")
        self.assertEqual(text["with_headings"], "letters")
        self.assertEqual(text["extents"], ["E+W"])
        self.assertFalse(text["words_outside_blocks"])

    def test_section_heading_can_carry_the_dots_in_a_tail(self):
        result = body('<h5 class="LegClearFix LegP1ContainerFirst">'
                      '<span class="LegP1No">16A</span>. . .</h5>')
        self.assertEqual((result["display"], result["runs"]), ("number_and_dots", 0))
        self.assertEqual(body("…")["display"], "dots")
        self.assertEqual(body("..")["display"], "other")
        self.assertEqual(body("123")["display"], "other")

    def test_spans_preserve_inline_joins_and_notes_do_not_erase_following_text(self):
        result = body('<p><span class="LegSN1No">2A</span>re<span>ad</span> the'
                      '<a class="LegCommentaryLink">F2</a> note</p><p>carefully</p>')
        self.assertEqual(result["body_sha256"], v.digest(b"read the note carefully"))
        self.assertEqual(result["runs"], 4)
        self.assertTrue(result["words_outside_blocks"])

    def test_date_coverage_body_and_labels_are_distinct(self):
        result = body('<h4 class="LegSP1GroupTitleFirst">Scope</h4>' + block("<p>words</p>"))
        self.assertEqual((result["coverage"], result["labelled_coverage"]), ("whole", "part"))
        self.assertFalse(result["words_outside_blocks"])
        self.assertEqual(result["warnings"], [HEADING])
        self.assertEqual(body(block(""))["coverage"], "empty")
        self.assertEqual(body(block(" ") + "outside")["coverage"], "none")

    def test_other_date_or_prospective_is_a_warning_but_no_match(self):
        for label in ("Valid from 23/02/2025", "Prospective"):
            with self.subTest(label=label):
                result = body(block("words", label))
                self.assertEqual(result["coverage"], "none")
                self.assertFalse(result["words_outside_blocks"])
                self.assertEqual(result["warnings"], [label])
        self.assertEqual(body(block("a") + block("b", "Prospective"))["coverage"], "part")
        self.assertIsNone(v.warning_date("Valid from 24/02/2025 or later"))
        with self.assertRaises(ValueError):
            v.warning_date("Valid from 29/02/2025")

    def test_nested_warnings_and_tails(self):
        result = body(block("a" + block("b", "Prospective")) + " c")
        self.assertEqual(result["warnings"], [HEADING, "Prospective"])
        self.assertEqual(result["coverage"], "part")
        self.assertTrue(result["words_outside_blocks"])
        self.assertEqual(body(block("a" + block("b", "Prospective")))["coverage"], "whole")

    def test_broken_warning_is_an_error(self):
        for malformed in ('<div class="LegBlockNotYetInForce">a</div>',
                          '<p class="LegBlockNotYetInForceHeading">Prospective</p>'):
            with self.subTest(malformed=malformed), self.assertRaises(ValueError):
                body(malformed)


class Access(unittest.TestCase):
    def test_canonical_alone_cannot_authenticate_the_date(self):
        snippet = '<div id="viewLegSnippet">words</div>'
        result, data = v.document(page(snippet, URL.replace(v.DAY, DAY) + "/data.xml"), URL, URL, DAY)
        self.assertEqual((result, data), ("unconfirmed_address", None))
        self.assertEqual(v.document(page(snippet * 2), URL, URL, DAY), ("no_unique_snippet", None))
        self.assertEqual(v.document(b"bad", URL, URL, DAY), ("unreadable", None))

    def test_timeline_and_notes_do_not_supply_body_or_heading(self):
        raw = page('<div id="viewLegSnippet"><div class="LegAnnotations">'
                   '<span class="LegCommentaryText">An insertion</span></div></div>')
        status, result = v.document(raw, URL, URL, DAY, inspect=True)
        self.assertEqual(status, "verified")
        self.assertEqual(result["timeline"], ["Version Superseded: 02/10/2000"])
        self.assertEqual(result["notes"], ["An insertion"])
        self.assertEqual(result["display"], "blank")
        self.assertEqual(result["warnings"], [])

    def test_retry_trace_must_be_complete_and_ordered(self):
        def request(code, second):
            hop = {"url": URL, "http": code, "observed": f"2026-12-13T16:00:{second:02d}+00:00"}
            return {**hop, "effective": URL, "chain": [hop]}

        record = {**request(200, 12), "file": "1.html.gz", "sha256": "0" * 64,
                  "previous": [{**request(502, 5), "failure": "HTTP 502"}]}
        v.check_receipt("1.html", record, URL)
        for mutate in [
            lambda r: r.update(file="../1.html.gz"),
            lambda r: r.update(http=404),
            lambda r: r["previous"][0].update(url=URL + "/other"),
            lambda r: r["previous"][0].update(sha256="0" * 64),
            lambda r: r["previous"][0].update(request(502, 20)),
        ]:
            bad = deepcopy(record)
            mutate(bad)
            with self.assertRaises(ValueError):
                v.check_receipt("1.html", bad, URL)

    def test_failure_or_pending_stays_in_the_denominator_and_out_of_the_score(self):
        row = dict(ended=True, instrument="ukpga/1971/77", p1=1, body="letters", match=None,
                   shape="increasing", start=None, end=None, extent="E+W", status=None, DocumentURI=URL)
        cases = [v.observe(URL, row, ("additional", "1.html", item), None)
                 for item in ({"http": 404, "failure": "HTTP 404"}, {"http": 0, "failure": "timeout"}, None)]
        result = v.describe(cases, "end")
        self.assertEqual(result["selected"], 3)
        self.assertEqual(result["response"], {"not_found": 1, "transport": 1, "pending": 1})
        self.assertEqual(result["body"], {})
        self.assertEqual(result["prediction"]["verified"], 0)

    def test_four_way_comparison_accounts_for_every_verified_pair(self):
        rows = [{"target": observed, "second_prediction": prediction}
                for observed, prediction in [(True, True), (True, False), (True, False),
                                              (False, True), (False, False)]]
        self.assertEqual(v.score(rows), {"verified": 5, "first_misses": 2, "second_misses": 3,
                                        "both_right": 1, "first_only": 2,
                                        "second_only": 1, "both_wrong": 1})


class Archive(unittest.TestCase):
    def setUp(self):
        self.first = json.loads((v.INITIAL / "manifest.json").read_bytes())

    def read(self, key):
        entry = self.first[key]
        status, data = v.document(v.content(v.INITIAL, entry), entry["url"], entry["url"], DAY, True)
        self.assertEqual(status, "verified")
        return data

    def test_omissions_with_and_without_a_number(self):
        self.assertEqual(self.read("0243.html")["display"], "number_and_dots")
        self.assertEqual(self.read("0182.html")["display"], "dots")

    def test_same_date_has_distinct_qualifications(self):
        result = self.read("0073.html")
        self.assertEqual(result["body"], "letters")
        self.assertIn("Version Superseded: 31/05/2016", result["timeline"])
        self.assertIn("Sch. 4A inserted (31.5.2016)", result["notes"][0])

    def test_advance_warning_and_timeline(self):
        result = self.read("1186.html")
        self.assertIn("No versions valid at: 01/01/2025", result["timeline"])
        self.assertEqual(result["coverage"], "whole")
        self.assertEqual(result["body"], "letters")
        self.assertFalse(result["words_outside_blocks"])

    def test_changed_digest_is_an_error(self):
        entry = self.first["0073.html"].copy()
        entry["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "Response changed"):
            v.content(v.INITIAL, entry)

    def test_complete_manifest_and_seal_are_required_for_publication(self):
        # The 32 entries are a synthetic frame for this inventory test alone.
        selection = {r["url"]: {"ended": i < 17}
                     for i, r in enumerate(list(self.first.values())[:32])}
        selection[URL] = {"ended": True}
        manifest = {}
        incoming = v.HERE / "unwritten-test-directory"
        original_read = v.Path.read_bytes
        original_text = v.Path.read_text
        seal = "wrong seal"

        def read(path):
            if path == incoming / "manifest.json":
                return v.serial(manifest)
            return original_read(path)

        def read_text(path):
            return seal if path == v.HERE / "manifest.sha256" else original_text(path)

        with patch.object(v.Path, "read_bytes", read), patch.object(v.Path, "read_text", read_text):
            index, _ = v.archive(selection, incoming, True)
            self.assertEqual(index[URL], ("additional", "1.html", None))
            with self.assertRaisesRegex(ValueError, "every request"):
                v.archive(selection, incoming, False)
            hop = {"url": URL, "http": 404, "observed": "2026-12-13T17:00:00+00:00"}
            manifest["1.html"] = {**hop, "effective": URL, "chain": [hop], "failure": "HTTP 404"}
            with self.assertRaisesRegex(ValueError, "register changed"):
                v.archive(selection, incoming, False)
            seal = v.digest(v.serial(manifest)) + "  evidence/manifest.json\n"
            checked, _ = v.archive(selection, incoming, False)
            self.assertEqual(checked[URL][2]["http"], 404)
            manifest["2.html"] = manifest["1.html"]
            with self.assertRaisesRegex(ValueError, "Unexpected partial"):
                v.archive(selection, incoming, True)



class Publication(unittest.TestCase):
    """Recalculate reported figures from individual observations and additional page cues."""

    @classmethod
    def setUpClass(cls):
        cls.report = json.loads((v.HERE / "results.json").read_bytes())
        cls.records = cls.report["records"]
        cls.ends = [r for r in cls.records if r["test"] == "end"]
        cls.starts = [r for r in cls.records if r["test"] == "start"]
        cls.folders = {"initial": v.INITIAL, "additional": v.HERE / "evidence"}
        cls.manifests = {k: json.loads((d / "manifest.json").read_bytes()) for k, d in cls.folders.items()}

    @staticmethod
    def key(row):
        return row["url"].removeprefix(v.SITE + "ukpga/").removesuffix("/" + v.DAY)

    def source(self, row):
        item = self.manifests[row["group"]][row["receipt"]]
        self.assertEqual(item["url"], row["url"])
        return ET.fromstring(v.content(self.folders[row["group"]], item))

    def test_final_receipts(self):
        self.assertEqual(len(self.records), 842)
        self.assertEqual(len({r["url"] for r in self.records}), 842)
        self.assertTrue(all(r["http"] == 200 and r["response"] == "verified" and r["html"]["canonical"]
                            for r in self.records))
        additional = self.manifests["additional"].values()
        self.assertEqual(Counter(tuple(a["http"] for a in m.get("previous", [])) for m in additional),
                         {(): 805, (0,): 4, (502,): 1})
        self.assertTrue(all("timed out" in a["failure"] for m in additional
                            for a in m.get("previous", []) if a["http"] == 0))

    def test_both_predictions_in_each_group(self):
        for group, end, start in [
            # Cases, dated prediction correct, second prediction false positives and false negatives.
            ("initial", (17, 16, 0, 0), (15, 15, 0, 15)),
            ("additional", (544, 502, 4, 2), (266, 263, 2, 263)),
            ("combined", (561, 518, 4, 2), (281, 278, 2, 278)),
        ]:
            for signal, table, expected in [("end", self.ends, end), ("start", self.starts, start)]:
                with self.subTest(group=group, signal=signal):
                    pairs = []
                    for row in table:
                        if group != "combined" and row["group"] != group:
                            continue
                        xml, html = row["xml"], row["html"]
                        if signal == "end":
                            pairs.append((html["body"] == "dots", xml["match"] == "false"))
                        else:
                            pairs.append((html["coverage"] == "whole", xml["status"] == "Prospective"))
                    self.assertEqual((len(pairs), sum(hit for hit, _ in pairs),
                                      pairs.count((False, True)), pairs.count((True, False))), expected)
                    scores = self.report["summary"][group][signal]["prediction"]
                    self.assertEqual((scores["verified"], scores["first_misses"], scores["second_misses"]),
                                     (expected[0], expected[0] - expected[1], sum(expected[2:])))

    def test_end_display_and_sensitivity(self):
        self.assertEqual(Counter(r["html"]["display"] for r in self.ends if r["group"] == "initial"),
                         {"dots": 14, "number_and_dots": 2, "letters": 1})
        self.assertEqual(Counter(r["html"]["display"] for r in self.ends),
                         {"dots": 402, "number_and_dots": 116, "heading_only": 4, "letters": 39})
        self.assertEqual(Counter((r["xml"]["body"], r["html"]["body"]) for r in self.ends),
                         {("letters", "dots"): 496, ("letters", "blank"): 4, ("letters", "letters"): 38,
                          ("blank", "dots"): 19, ("dots", "letters"): 1, ("dots", "dots"): 3})
        self.assertEqual(sum(r["html"]["with_headings"] == "letters" for r in self.ends), 43)
        self.assertEqual(sum(r["html"]["runs"] >= 20 for r in self.ends), 36)
        self.assertEqual(sum(r["html"]["runs"] >= 20 for r in self.starts), 231)
        self.assertTrue(all(r["xml"]["end"] < v.DAY for r in self.ends))
        self.assertEqual(Counter((r["xml"]["shape"], r["html"]["body"]) for r in self.ends),
                         {("end_only", "dots"): 132, ("end_only", "blank"): 4, ("equal", "dots"): 47,
                          ("equal", "letters"): 10, ("inverted", "letters"): 9,
                          ("increasing", "dots"): 339, ("increasing", "letters"): 20})
        for rows, expected in [
            ([r for r in self.ends if r["xml"]["shape"] not in ("inverted", "equal")], (495, 24, 6)),
            ([r for r in self.ends if not r["territorial_path"]], (559, 41, 6)),
            ([r for r in self.starts if r["xml"]["shape"] != "equal"], (146, 3, 145)),
        ]:
            self.assertEqual((len(rows), sum(not r["target"] for r in rows),
                              sum(r["target"] != r["second_prediction"] for r in rows)), expected)

    def test_later_start_exceptions_and_concentration(self):
        self.assertEqual(Counter(r["html"]["coverage"] for r in self.starts), {"whole": 278, "none": 3})
        for row in self.starts:
            html, xml = row["html"], row["xml"]
            label = "Valid from " + date.fromisoformat(xml["start"]).strftime("%d/%m/%Y")
            self.assertEqual(html["body"], "letters")
            self.assertEqual(html["coverage"], html["labelled_coverage"])
            self.assertEqual(html["warnings"] == [label], html["coverage"] == "whole")
            self.assertEqual(html["warnings"] == ["Prospective"], xml["status"] == "Prospective")
            self.assertEqual(html["timeline"], ["No versions valid at: 01/01/2025"] if row["target"] else [])
        self.assertEqual({self.key(r): r["html"]["warnings"] for r in self.starts if not r["target"]},
                         {"2020/17/schedule/22/paragraph/101": ["Prospective"],
                          "2020/17/schedule/22/paragraph/102": ["Prospective"], "2023/50/section/71": []})
        self.assertEqual([self.key(r) for r in self.starts if r["html"]["words_outside_blocks"]],
                         ["2023/50/section/71"])
        self.assertEqual({r["xml"]["start"] for r in self.starts if not r["target"]}, {"2026-06-29"})
        self.assertEqual(Counter((r["instrument"] == "ukpga/2023/54", r["target"]) for r in self.starts),
                         {(True, True): 254, (False, True): 24, (False, False): 3})
        self.assertEqual(Counter(r["xml"]["start"] for r in self.starts if r["instrument"] == "ukpga/2023/54"),
                         {"2025-02-24": 252, "2026-01-01": 1, "2026-04-01": 1})

    def test_named_end_exceptions_and_relevant_notes(self):
        words = [r for r in self.ends if r["html"]["body"] == "letters"]
        self.assertEqual(Counter(r["instrument"] for r in words),
                         {"ukpga/1971/77": 34, "ukpga/1990/43": 2, "ukpga/2003/1": 1, "ukpga/2007/3": 2})
        self.assertEqual({self.key(r) for r in self.ends if r["target"] and not r["second_prediction"]},
                         {"1972/70/schedule/11/paragraph/2", "2009/4/schedule/1/paragraph/156"})
        self.assertEqual({self.key(r) for r in self.ends if r["html"]["display"] == "heading_only"},
                         {f"1988/50/section/{n}" for n in [104, 111, 112, 114]})
        for r in self.ends:
            t = r["html"]["timeline"]
            d = date.fromisoformat(r["xml"]["end"]).strftime("%d/%m/%Y")
            self.assertEqual(t == ["Version Superseded: " + d], r["xml"]["match"] is None)
            if r["html"]["display"] == "heading_only":
                self.assertTrue(r["html"]["number"] and r["html"]["extents"] == ["E+W"])
                self.assertEqual(r["xml"]["end"], "1996-10-01")
        self.assertEqual({self.key(r) for r in words if self.key(r).startswith("1971/77/section/")},
                         {f"1971/77/section/{n}" for n in range(15, 24)})
        schedule = [r for r in words if self.key(r).startswith("1971/77/schedule/4A/")]
        self.assertEqual(len(schedule), 25)
        for row in schedule:
            self.assertEqual(row["xml"]["end"], "2016-05-31")
            annotations = v.marked(self.source(row), "LegCommentaryText")
            self.assertTrue(any("Sch. 4A inserted (31.5.2016)" in v.words(n) for n in annotations))

    def test_qualifications_in_the_notes(self):
        by_key = {self.key(r): r for r in self.records}
        self.assertEqual(by_key["1971/77/section/15"]["html"]["runs"], 684)
        for number in range(15, 24):
            xml = by_key[f"1971/77/section/{number}"]["xml"]
            self.assertEqual((xml["start"], xml["end"]), ("2000-10-02", "2000-10-02"))
        for key, required in [
            ("1971/77/section/13", ("ss. 12-23", "saving", "transitional provisions")),
            ("1972/70/schedule/11/paragraph/2", ("repealed by Local Government Act 1985",)),
            ("1988/50/section/104", ("inserted", "substituted")),
            ("1990/43/section/36", ("repealed (E.W.)", "Scotland only")),
            ("2003/1/section/534", ("534(7) inserted", "retrospective to 1.10.2014")),
            ("2007/3/section/11C", ("30.11.2016", "tax year 2017-18 and subsequent tax years")),
            ("2007/3/section/11D", ("30.11.2016", "tax year 2017-18 and subsequent tax years")),
            ("2009/4/schedule/1/paragraph/156", ("in accordance with s. 26(3)",)),
            ("2020/17/schedule/22/paragraph/101", ("29.6.2021", "28.6.2022")),
            ("2020/17/schedule/22/paragraph/102", ("28.4.2022",)),
        ]:
            with self.subTest(address=key):
                notes = " ".join(v.words(n) for n in v.marked(self.source(by_key[key]), "LegCommentaryText"))
                for phrase in required:
                    self.assertIn(phrase, notes)

    def test_territorial_labels_and_anchor_suffix(self):
        """Split only the two undivided pages where the XML selects England and Wales."""
        alternatives = {}
        adjusted = []
        for row in self.ends:
            key = self.key(row)
            display = row["html"]["body"]
            if row["territorial_path"]:
                node, = self.source(row).findall(".//*[@id='viewLegSnippet']")
                offsets = [i for i, child in enumerate(node) if "LegAnchorID" in v.classes(child)]
                self.assertEqual(len(offsets), 2)
                self.assertEqual(offsets[0], 0)
                choices = {}
                for i, j in zip(offsets, [offsets[1], len(node)]):
                    part = ET.Element(node.tag, node.attrib)
                    part.extend(node[i:j])
                    info = v.projection(part, row["xml"]["start"])
                    extent, = info["extents"]
                    choices[extent] = (info["body"], info["runs"])
                    if extent == "S":
                        self.assertTrue(node[i].get("id").endswith("_E_W"))
                alternatives[key] = choices
                display = choices[row["xml"]["extent"]][0]
            adjusted.append((display, row["xml"]["match"] == "false"))
        self.assertEqual(alternatives, {
            "1990/43/section/36": {"E+W": ("dots", 0), "S": ("letters", 1036)},
            "1990/43/section/78X": {"E+W": ("letters", 568), "S": ("letters", 627)},
        })
        self.assertEqual(Counter(kind for kind, _ in adjusted), {"dots": 519, "letters": 38, "blank": 4})
        self.assertEqual(sum((kind == "dots") != predicted for kind, predicted in adjusted), 7)

    def test_separate_status_introduction_and_warning_locations(self):
        """Post hoc reading of the printed introduction, independent of the help link or CSS."""
        intro = "Point in time view as at 01/01/2025."
        provision = "This version of this provision "
        not_valid = "not valid for this point in time."
        superseded = provision + "has been superseded."
        area = ("There are multiple versions of this provision on screen. "
                "These apply to different geographical extents. ")
        scope = "This version of this "
        warning = "contains provisions that are "
        counts = Counter()
        locations = Counter()
        for row in self.records:
            root = self.source(row)
            section, = root.findall(".//*[@id='infoSection']")
            paragraph, = [p for p in section.iter(v.XHTML + "p") if "intro" in v.classes(p)]
            text = " ".join("".join(paragraph.itertext()).split())
            self.assertTrue(text.startswith(intro))
            status = text.removeprefix(intro).strip()
            self.assertEqual(row["html"]["qualification"], status)
            counts[row["test"], status] += 1
            html = row["html"]
            locations[html["body"], bool(status), bool(html["timeline"]), bool(html["warnings"])] += 1
            if self.key(row) == "2023/50/section/71":
                self.assertEqual(status, provision + "is " + not_valid)
                timeline, = root.findall(".//*[@id='timelineData']")
                self.assertIn("29/06/2026", v.words(timeline))
                self.assertIn("not in force at Royal Assent", v.words(v.marked(root, "LegCommentaryText")[0]))
            if not status and html["body"] == "letters":
                self.assertTrue(self.key(row).startswith("1971/77/schedule/4A/"))
        self.assertEqual(counts, {
            ("end", provision + "no longer has effect."): 512,
            ("end", provision + "never came into effect."): 4,
            ("end", superseded): 12,
            ("end", area + superseded): 2,
            ("end", ""): 31,
            ("start", provision + "is " + not_valid): 249,
            ("start", scope + "part " + warning + not_valid): 28,
            ("start", scope + "cross heading " + warning + not_valid): 1,
            ("start", scope + warning + not_valid): 1,
            ("start", scope + "cross heading " + warning + "prospective."): 2,
        })
        # An unqualified introduction can accompany a warning elsewhere on the same page.
        self.assertEqual(locations, {
            ("letters", True, True, True): 278,
            ("letters", True, False, True): 2,
            ("letters", True, False, False): 1,
            ("letters", True, True, False): 14,
            ("letters", False, True, False): 25,
            ("dots", True, True, False): 473,
            ("dots", True, False, False): 43,
            ("dots", False, True, False): 2,
            ("blank", False, False, False): 4,
        })


if __name__ == "__main__":
    unittest.main()
