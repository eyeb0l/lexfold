"""Offline controls for note selection, address comparisons and published totals."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree as ET

import verify_notes as study


ACT = study.SITE + "id/ukpga/2022/36"
STEM = ACT + "/schedule/7/paragraph/"
NOTE = "M_F_example"


def fixture(label="Sch. 7 para. 11(a)", path="11/a", tail=""):
    note = ET.Element(study.LEG + "Commentary", Type="F", id=NOTE)
    ET.SubElement(note, study.LEG + "Citation", id="c", URI=ACT, Year="2022", Number="36",
                  Class="UnitedKingdomPublicGeneralAct").text = "2022 Act"
    ref = ET.SubElement(note, study.LEG + "CitationSubRef", CitationRef="c", URI=STEM + path,
                        Operative="true", SectionRef="schedule-7-paragraph-11-a")
    ref.text, ref.tail = label, tail
    return note


def first(note):
    return next(study.read_note(note))


class SelectionTests(unittest.TestCase):
    def test_punctuation_and_spacing_do_not_create_different_labels(self):
        a = first(fixture())
        b = first(fixture("SCH  7 para.11 ( a )"))
        c = first(fixture("Sch. 7 para11(a)"))
        self.assertEqual(a.normal, b.normal)
        self.assertEqual(b.normal, c.normal)
        s = study.score([a, replace(b, note="other"), c])
        self.assertEqual((s["shared"], s["repeated_agreement"], s["mixed"]), (1, 1, 0))

    def test_whole_labels_preserve_case_and_depth(self):
        for text, path in (("Sch. 7 para. 12A", "12A"), ("Sch 7 para.12(1A)", "12/1A"),
                           ("Sch. 7 para. 12(iv)", "12/iv"), ("Sch. 7 para. 12(a)", "12/a")):
            self.assertTrue(first(fixture(text, path)).agrees)
        for text in ("Sch. 7 para. 12a", "Sch. 7 paras. 11, 12", "Sch. 7 para. 11(a)(b)",
                     "Sch. 7 para. 11(a)–(b)", "11(a)", "Sch. 7 para. 11(28.6.2022)",
                     "Sch. 7 para. 11(2022)", "Sch. 7 para. 11(a) (1.1.2025)"):
            self.assertEqual(first(fixture(text)), "outside_label_grammar")

    def test_only_a_complete_address_of_the_same_kind_and_depth_counts(self):
        for path in ("11", "11/a/b", "11/a?x=1", "11/a#note", "11/a/2025-01-01", "11/a-b"):
            self.assertIsInstance(first(fixture(path=path)), str)
        for path in ("schedule/7", "section/11/a", "schedule/7/paragraph"):
            note = fixture()
            note[1].set("URI", ACT + "/" + path)
            self.assertEqual(first(note), "outside_address_grammar")
        self.assertEqual(first(fixture("Sch. 7 para. 11")), "unequal_depth")

    def test_range_markup_and_ranges_crossing_elements(self):
        for field in study.RANGE_KEYS:
            note = fixture()
            note[1].set(field, "b")
            self.assertEqual(first(note), "range_markup")
        for join in ("–", " - ", " to "):
            note = fixture()
            ET.SubElement(note, study.LEG + "Emphasis").text = join
            end = ET.SubElement(note, study.LEG + "CitationSubRef", dict(note[1].attrib))
            end.text = "Sch. 7 para. 11(b)"
            self.assertEqual(list(study.read_note(note)), ["split_range_or_continuation"] * 2)
        self.assertEqual(first(fixture(tail=", (b)")), "split_range_or_continuation")
        self.assertTrue(first(fixture(tail=" (28.6.2022)")).agrees)
        note = fixture(tail=", ")
        ET.SubElement(note, study.LEG + "CitationSubRef", URI=STEM + "12", CitationRef="c").text = "12"
        named, bare = study.read_note(note)
        self.assertTrue(named.agrees)
        self.assertEqual(bare, "outside_label_grammar")

    def test_local_citation_binding(self):
        note = fixture()
        note[1].set("CitationRef", "other")
        self.assertEqual(first(note), "unresolved_citation")
        ET.SubElement(note, study.LEG + "Citation", dict(note[0].attrib))
        note[1].set("CitationRef", "c")
        self.assertEqual(first(note), "unresolved_citation")
        note = fixture()
        note[0].set("Number", "35")
        self.assertEqual(first(note), "citation_metadata")
        note = fixture()
        note[1].set("URI", STEM.replace("/36/", "/35/") + "11/a")
        self.assertEqual(first(note), "different_or_missing_act")

    def test_neither_duplicate_positions_nor_missing_agreement_can_win(self):
        a = first(fixture())
        b = first(fixture("Sch. 7 para. 11(b)"))
        self.assertEqual(study.score([a, replace(b, index=2)])["shared"], 0)
        c = replace(b, normal="Sch. 7 para. 12(a)", note="other")
        s = study.score([b, c])
        self.assertEqual((s["mixed"], s["qualifying_addresses"]), (1, 0))
        unflagged = replace(c, operative=False)
        scores = dict(study.variants([a, unflagged]))
        self.assertEqual(study.score(scores["paragraph"])["qualifying_addresses"], 0)
        self.assertEqual(study.score(scores["paragraph_all_flags"])["qualifying_addresses"], 1)
        self.assertEqual(scores["paragraph_except_2022_36"], [])

    def test_swapping_two_targets_preserves_totals_but_both_disagree(self):
        a, b = fixture(), fixture("Sch. 7 para. 11(b)", "11/b")
        b.set("id", "other")
        before = study.score([first(a), first(b)])
        a[1].set("URI", STEM + "11/b")
        b[1].set("URI", STEM + "11/a")
        after = study.score([first(a), first(b)])
        self.assertEqual((before["addresses"], after["addresses"], after["shared"]), (2, 2, 0))
        self.assertEqual((before["disagree"], after["disagree"]), (0, 2))


class ArchiveTests(unittest.TestCase):
    def test_xml_identity_and_duplicate_id(self):
        key = study.FIRST
        root = ET.Element(study.LEG + "Legislation", IdURI=study.SITE + "id/" + key,
                          DocumentURI=study.SITE + key + "/" + study.DAY)
        root.append(fixture())
        with self.assertRaisesRegex(ValueError, "identity"):
            study.read_xml(ET.tostring(root), "ukpga/2000/8")
        root.append(fixture())
        with self.assertRaisesRegex(ValueError, "duplicate"):
            study.read_xml(ET.tostring(root), key)

    def test_missing_host_and_incomplete_or_changed_body(self):
        with TemporaryDirectory() as folder:
            path = Path(folder)
            (path / "sample.txt").write_bytes((study.DATA / "sample.txt").read_bytes())
            with self.assertRaisesRegex(ValueError, "inventory"):
                list(study.xml_inventory(path))
            raw = b"<source/>"
            digest = study.digest(raw)
            file = path / "one.gz"
            with self.assertRaises(FileNotFoundError):
                study.sealed(file, digest, True)
            file.write_bytes(study.gzip.compress(raw)[:-4])
            with self.assertRaises(EOFError):
                study.sealed(file, digest, True)
            file.write_bytes(study.gzip.compress(b"<other/>"))
            with self.assertRaisesRegex(ValueError, "Changed input"):
                study.sealed(file, digest, True)

    def test_display_uses_whole_anchors_and_ordered_pairs(self):
        note = fixture()
        html = ET.fromstring(f'''<div xmlns="{study.XHTML[1:-1]}"><p class="LegCommentaryText">
            <a class="LegCitation" href="/id/ukpga/2022/36">2022 Act</a>
            <a class="LegCitation" href="/id/ukpga/2022/36/schedule/7/paragraph/11/a">
            <strong>Sch. 7</strong> para. 11(<i>a</i>)</a></p></div>''')
        self.assertEqual(study.compare_links(note, html), 2)
        a, b = html[0]
        a.attrib["href"], b.attrib["href"] = b.attrib["href"], a.attrib["href"]
        with self.assertRaisesRegex(ValueError, "label or address"):
            study.compare_links(note, html)
        a.attrib["href"], b.attrib["href"] = b.attrib["href"], a.attrib["href"]
        html[0].append(b)
        with self.assertRaisesRegex(ValueError, "label or address"):
            study.compare_links(note, html)

    def test_dated_alternate_and_complete_snippet(self):
        row = {"url": "https://www.legislation.gov.uk/ukpga/1971/77/section/1/2025-01-01",
               "html": {"note_count": 1}}
        raw = f'''<html xmlns="{study.XHTML[1:-1]}"><head>
        <link rel="alternate" href="{row['url']}/data.xml"/></head>
        <body><div id="viewLegSnippet"></div></body></html>'''.encode()
        with self.assertRaisesRegex(ValueError, "Missing note text"):
            list(study.items(raw, row, {}))
        with self.assertRaisesRegex(ValueError, "Wrong dated page"):
            list(study.items(raw.replace(b"2025-01-01", b"2024-01-01"), row, {}))


class PublishedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = study.report()
        cls.hosts = cls.result["instruments"]
        cls.other = cls.result["other_hosts"]

    def test_replay_and_complete_partition(self):
        self.assertEqual(study.serial(self.result), (study.HERE / "results.json").read_bytes())
        self.assertEqual((len(self.hosts), self.other["hosts"]), (61, 60))
        for host, row in self.hosts.items():
            accepted = sum(row["scores"][family + "_all_flags"]["references"] for family in study.LABEL)
            self.assertEqual(row["subreferences"], sum(row["excluded"].values()) + accepted, host)

    def test_immigration_pages_and_whole_file(self):
        row = self.hosts[study.FIRST]
        self.assertEqual((row["notes"], row["subreferences"]), (594, 2362))
        groups = {g["encoded"]: g["references"] for g in row["examples"] if not g["control"]}
        seven = groups["Sch. 7 para. 11(a)"]
        self.assertEqual({r["normal"] for r in seven},
                         {f"Sch. 7 para. {n}({s})" for n in (11, 12, 13, 14, 15, 16, 18) for s in "ab"})
        self.assertEqual(len({r["note"] for r in seven}), 14)
        self.assertEqual(sum(len(r["pages"]) for r in seven), 12)
        self.assertEqual({u.split("/")[-2] for r in seven for u in r["pages"]},
                         {"1", "6", "12", "17", "23", "28"})
        self.assertEqual({r["subject"] for r in seven if not r["pages"]},
                         {"Sch. 4A para. 4(2)", "Sch. 4A para. 4(3)"})
        six = groups["Sch. 6 para. 10(3)"]
        self.assertEqual((len(six), sum(bool(r["pages"]) for r in six)), (6, 4))

    def test_separate_test_and_sensitivities(self):
        self.assertTrue(self.result["prediction_met"])
        self.assertEqual((self.other["notes"], self.other["subreferences"]), (37954, 136288))
        scores = self.other["scores"]
        self.assertEqual(scores["paragraph"], {
            "references": 9004, "notes": 8999, "addresses": 8229, "shared": 390,
            "repeated_agreement": 386, "disagree": 9, "mixed": 4, "qualifying_addresses": 4,
            "largest": 2, "hosts_with_references": 45, "hosts_with_two_notes": 42,
            "hosts_with_shared": 32, "hosts_with_qualifying_addresses": 3,
        })
        for variant in ("paragraph_except_2022_36", "paragraph_all_flags"):
            self.assertEqual(scores[variant]["qualifying_addresses"], 4)
        self.assertEqual((scores["section"]["shared"], scores["section"]["mixed"]), (75, 0))
        self.assertEqual({k: r["scores"]["paragraph"]["mixed"] for k, r in self.hosts.items()
                          if k != study.FIRST and r["scores"]["paragraph"]["mixed"]},
                         {"ukpga/2000/8": 1, "ukpga/2003/1": 1, "ukpga/2007/3": 2})

    def test_section_refs_and_real_exchange(self):
        pairs = set()
        for host, row in self.hosts.items():
            for group in row["examples"]:
                if group["control"]:
                    continue
                for ref in group["references"]:
                    self.assertTrue(ref["subject"])
                    self.assertTrue(group["uri"].endswith("/" + ref["section_ref"].replace("-", "/")))
                    if host != study.FIRST:
                        self.assertFalse(ref["pages"])
                    if ref["subject"].startswith("s. 114(2)"):
                        pairs.add((ref["normal"], group["encoded"]))
        self.assertEqual(pairs, {("Sch. 2 para. 19(b)", "Sch. 2 para. 19(c)"),
                                 ("Sch. 2 para. 19(c)", "Sch. 2 para. 19(b)")})
        series = self.hosts["ukpga/2003/1"]["section_114"]
        self.assertEqual([r["subject"] for r in series], [f"s. 114(2)({x})" for x in "abcd"])
        self.assertEqual([r["printed"] for r in series], [f"Sch. 2 para. 19({x})" for x in "abcd"])
        self.assertEqual([r["uri"].rsplit("/", 1)[1] for r in series], list("acbd"))

    def test_html_counts_appearances_separately(self):
        html = study.combined(self.hosts)["html"]
        self.assertEqual((html["pages"], html["pages_with_F"], html["unique_F"]), (842, 551, 100))
        self.assertEqual((html["exact_appearances"], html["suffix_appearances"]), (582, 25))
        self.assertEqual((html["exact_links"], html["suffix_links"]), (4970, 155))
        self.assertEqual((html["paragraph_references"], html["paragraph_disagree"]), (23, 15))

    def test_swapping_the_amending_instructions_breaks_the_comparison(self):
        checks = self.result["further_check"]["comparisons"]
        self.assertEqual([r["subsections"] for r in checks], [["1"], ["1A", "2", "3"]])
        raw = study.gzip.decompress((study.DATA / "raw" / "ukpga-2012-21.xml.gz").read_bytes())
        root = ET.fromstring(raw)
        a, b = [next(n for n in root.iter(study.LEG + "P2") if n.get("IdURI") == row["id_uri"])
                for row in checks]
        path = study.LEG + "P2para/" + study.LEG + "Text"
        a.find(path).text, b.find(path).text = b.find(path).text, a.find(path).text
        with self.assertRaisesRegex(ValueError, "subsection list"):
            study.check_finance(self.hosts, ET.tostring(root))


if __name__ == "__main__":
    unittest.main()
