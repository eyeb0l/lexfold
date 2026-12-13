"""Challenges to the count, occurrence matching and contextual checks."""
from copy import deepcopy
import gzip
import json
import unittest
from xml.etree import ElementTree as ET

import check_outward as study
import chapters
import contexts
import film
import outward_evidence as evidence
import ranges
from outward import (KINDS, LEG, SITE, X, align, identifier, panel_links, paths, profile,
                     sources, spans, window, words)


def parents(root):
    return {c: n for n in root.iter() for c in n}


def extract(body):
    return ET.fromstring(f'<P1 xmlns="{LEG[1:-1]}" id="section-9">{body}</P1>')


def numbered(i, text):
    return (f'<P2 id="section-9-{i}"><Pnumber>{i}</Pnumber>'
            f'<P2para><Text>{text}</Text></P2para></P2>')


def instruction(text, siblings=(2, 3)):
    return extract("<P1para>" + numbered(1, text) +
                   "".join(numbered(i, "Words.") for i in siblings) + "</P1para>")


class Addresses(unittest.TestCase):
    def test_shape_and_scope(self):
        path = "/id/ukpga/1994/19/welsh"
        self.assertEqual(paths(path), {"form": "root", "scheme": "id", "instrument": "ukpga/1994/19",
                                      "scope": "instrument", "tail": "welsh"})
        self.assertEqual(paths("/ukpga/Geo6/12-13/14/section/3")["instrument"], "ukpga/Geo6/12-13/14")
        self.assertEqual(paths(SITE + "ukpga/2004/34/contents")["scope"], "contents")
        self.assertEqual(paths("/ukpga/2018/12/#section-3-4")["scope"], "fragment")
        self.assertEqual(paths("/ukpga/2011/20/section/205")["scope"], "provision")

    def test_structural_issues(self):
        for uri, issue in [
            ("", "empty"), ("An Act 1992 schedule 4", "text in path"),
            ("ukpga/2016/25", "unexpected relative path"), ("//www.legislation.gov.uk", "scheme or host"),
            ("https://www.legislation.gov.uk.example/ukpga/2011/20", "scheme or host"),
            ("https://[foo", "unreadable"), ("/ukpga/2011", "missing identity"),
            ("/ukpga/2011/0X/section/9", "unexpected identity"), ("/ukpga/2011//section/9", "empty segment"),
            ("/ukpga/2016/25/part9/chapter/1", "joined segments"),
            ("/ukpga/1988/41/schedule/7part/A1", "joined segments"),
            ("/ukpga/2016/25/section", "unrecognised path"), ("/ukpga/2016/25#", "unexpected suffix"),
        ]:
            with self.subTest(uri=uri):
                self.assertEqual(paths(uri)["issue"], issue)

    def test_consistent_xml_does_not_make_a_number_right(self):
        node = ET.Element(LEG + "Citation", Class="UnitedKingdomPublicGeneralAct",
                          Year="2011", Number="20", SectionRef="section-206")
        identifier(node, paths("/id/ukpga/2011/20/section/206"))
        for bad in ("2011/20/section/205", "2011/21/section/206", "2012/20/section/206"):
            with self.assertRaises(ValueError):
                identifier(node, paths("/id/ukpga/" + bad))
        with self.assertRaisesRegex(ValueError, "series"):
            identifier(node, paths("/id/asp/2011/20/section/206"))

    def test_non_address_forms_are_separate(self):
        panel = ET.fromstring(f'<div xmlns="{X[1:-1]}"><a class="LegAnchorID"/>'
                              '<a href="#"/><a href=""/><a href="#x">word</a>'
                              '<a class="previewImg" href="/formula"><img/></a>'
                              '<a href="title of Act">Part</a></div>')
        tally, outward = panel_links(panel)
        self.assertEqual(tally, {"marker": 1, "empty": 2, "local": 1, "formula": 1, "outward": 1})
        self.assertEqual([words(n) for n in outward], ["Part"])
        ET.SubElement(panel, X + "a").text = "another word"
        with self.assertRaisesRegex(ValueError, "marker"):
            panel_links(panel)


class Occurrences(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.welsh = "asc/2025/3/enacted/welsh"
        cls.esa = "ukpga/2025/22/enacted"
        cls.docs = {k: (b, x) for k, _, _, b, x in sources() if k in {cls.welsh, cls.esa, film.KEY}}

    def test_prose_address_is_already_in_the_xml(self):
        panel, root = self.docs[self.esa]
        d, nodes, _ = profile(self.esa, panel, root)
        r = d["rows"][206]
        self.assertEqual((r["label"], r["id"], r["issue"]), ("Part 3", "i00266", "text in path"))
        self.assertEqual(r["href"], nodes[206].get("Title"))
        self.assertEqual(d["rows"][207]["href"], SITE + "nisr/2008/280/schedule/4")

    def test_moved_link_without_changed_words(self):
        panel, root = self.docs[self.esa]
        links = panel_links(panel)[1]
        fake = deepcopy(links[206])
        fake.set("href", links[207].get("href"))
        node = [n for n in root.iter() if n.tag in KINDS][206]
        with self.assertRaisesRegex(ValueError, "Changed URI"):
            align(self.esa, 207, node, fake, parents(root))
        fake.set("title", "A different Act")
        fake.set("href", links[206].get("href"))
        with self.assertRaisesRegex(ValueError, "title"):
            align(self.esa, 207, node, fake, parents(root))
        fake.text = "Part 4"
        with self.assertRaisesRegex(ValueError, "Label"):
            align(self.esa, 207, node, fake, parents(root))

    def test_change_to_context_only(self):
        panel, root = self.docs[film.KEY]
        link = panel_links(panel)[1][52]
        node = [n for n in root.iter() if n.tag in KINDS][52]
        text, bounds = spans(panel)
        self.assertEqual(window(node, parents(root), text, bounds[link]), "text")
        pos = bounds[link][1]
        with self.assertRaisesRegex(ValueError, "Surrounding"):
            window(node, parents(root), text[:pos] + "?" + text[pos + 1:], bounds[link])

    def test_whole_heading_needs_next_text(self):
        panel, root = self.docs[self.welsh]
        link = panel_links(panel)[1][24]
        text, bounds = spans(panel)
        node = [n for n in root.iter() if n.tag in KINDS][24]
        self.assertEqual(window(node, parents(root), text, bounds[link]), "whole heading")
        self.assertTrue(text.startswith("5(a)", bounds[link][1]))
        with self.assertRaisesRegex(ValueError, "Heading"):
            window(node, parents(root), text[:bounds[link][1]] + "5(b)", bounds[link])

    def test_occurrence_joins_reject_same_label_and_href_in_next_group(self):
        panel, root = self.docs[film.KEY]
        doc, _, par = profile(film.KEY, panel, root)
        doc.update(endpoints=[], directions=[])
        wrong = dict(evidence.notes()[0][0], index=63)
        self.assertEqual(wrong["href"], doc["rows"][62]["href"])
        self.assertEqual(wrong["label"], doc["rows"][62]["label"])
        with self.assertRaisesRegex(ValueError, "out-ukpga-8-53"):
            study.join_notes(doc, root, panel, par, [wrong], [])

    def test_half_of_the_identical_addresses_disagree_with_their_instruction(self):
        panel, root = self.docs[film.KEY]
        doc, nodes, par = profile(film.KEY, panel, root)
        pairs = film.comparison(root, nodes, doc["rows"], par)["pairs"]
        self.assertEqual([p["same_body"] for p in pairs], [True, False, True, False])
        checks = [d for d in ranges.ranges(root, doc["rows"], nodes, par) if d["host"] == "section-27"]
        self.assertEqual([[v["result"] for v in d["links"]] for d in checks],
                         [["different"] * 8, ["same"] * 8])


class Interpretation(unittest.TestCase):
    def test_a_section_match_can_hide_a_subsection_mismatch(self):
        uri = SITE + "ukpga/1988/50/section/25/2"
        self.assertEqual(contexts.level("section 25", uri)["result"], "same")
        self.assertEqual(contexts.depth("subsection (1)", uri)["result"], "different")
        self.assertEqual(contexts.depth("subsection (2)", uri)["result"], "same")
        self.assertIsNone(contexts.depth("subsection (2)", uri.rsplit("/", 1)[0]))

    def test_do_not_invent_a_missing_level_or_equate_roman_numerals(self):
        self.assertEqual(contexts.level("paragraph (b)", "/section/2")["result"], "absent")
        self.assertEqual(contexts.level("paragraph (b)", "/paragraph/2/paragraph/b")["result"], "same")
        self.assertEqual(contexts.level("Part 2", "/part/II")["result"], "different")
        for label in ("Part 2 of", "(2)", "section (c)", "subsection (1)(b)"):
            self.assertIsNone(contexts.level(label, "/part/2"))

    def test_qualified_list_overrides_previous_section_mention(self):
        root = extract('<Text>In section 7, omit <ExternalLink>subsection (1)</ExternalLink>, '
                       '(2) or (3) of section 9.</Text>')
        n = root.find(".//" + LEG + "ExternalLink")
        self.assertEqual(contexts.citation_context(n, parents(root))[:2], ("following", "9"))

    def test_candidate_is_independent_of_target_links(self):
        root = extract('<Text>Section 7 (see section 51) is amended.</Text>'
                       '<BlockAmendment><Text>Section 8</Text></BlockAmendment>'
                       '<Text>In <ExternalLink URI="/section/3">subsection (1)</ExternalLink> omit this.</Text>')
        n = root.find(".//" + LEG + "ExternalLink")
        for address in ["/section/51", "/section/7", "/section/8", ""]:
            n.set("URI", address)
            self.assertEqual(contexts.citation_context(n, parents(root))[1], "51")
            self.assertEqual(contexts.citation_context(n, parents(root), instruction=True)[1], "7")

    def test_range_is_derived_without_links(self):
        wording = "Section 25 is amended by subsections (2) to (3)."
        row, = list(ranges.openings(instruction(wording)))
        self.assertEqual((row[0]["status"], row[0]["linked"], len(row[1])), ("range", False, 2))
        for seq in [(2,), (3, 2), (2, 2, 3), (2, 4, 3), ()]:
            with self.subTest(siblings=seq):
                e, = list(ranges.openings(instruction(wording, seq)))
                self.assertEqual(e[0]["status"], "check siblings")

    def test_partial_and_shared_spans_are_never_two_local_links(self):
        for text, expected in [
            ('<InternalLink Ref="section-9-2">subsections (2) to (3)</InternalLink>', "shared"),
            ('subsections (<InternalLink Ref="section-9-2">2</InternalLink>) to (3)', "partial/plain"),
            ('subsections (2) to <InternalLink Ref="section-9-3">(3)</InternalLink>', "plain/local"),
        ]:
            root = instruction(text)
            record, = list(ranges.endpoints(root, parents(root)))
            self.assertEqual(record["status"], expected)

    def test_markers_count_even_if_anchor_wording_is_right(self):
        root = instruction('subsections <InternalLink Ref="section-9-2">(2)</InternalLink> to (3)')
        record, = list(ranges.endpoints(root, parents(root)))
        panel = ET.fromstring(f'<div xmlns="{X[1:-1]}"><a href="#section-9-2">(2)</a></div>')
        with self.assertRaisesRegex(ValueError, "local endpoint"):
            ranges.check_endpoints(panel, [], [record])
        ET.SubElement(panel, X + "span", id="section-9-2")
        ranges.check_endpoints(panel, [], [record])
        ET.SubElement(panel, X + "span", id="section-9-2")
        with self.assertRaisesRegex(ValueError, "local endpoint"):
            ranges.check_endpoints(panel, [], [record])


class ParallelPhrases(unittest.TestCase):
    def test_omitting_an_unlinked_parallel_is_detected(self):
        table = json.loads(chapters.TABLE.read_bytes())
        self.assertEqual(len(table), 13)
        self.assertEqual(sum(not row["outward"] for row in table), 11)
        del table[1]
        with self.assertRaisesRegex(ValueError, "Chapter evidence"):
            chapters.check(table)

    def test_a_phrase_straddling_lines_needs_review(self):
        body = ET.fromstring(f'<Legislation xmlns="{LEG[1:-1]}"><Primary><Text>Parts 1 to 7 or </Text>'
                             '<Text>Chapter 1 of Part 9 of the Investigatory Powers Act 2016.</Text>'
                             '</Primary></Legislation>')
        panel = ET.Element(X + "div")
        panel.text = words(body)
        with self.assertRaisesRegex(ValueError, "Phrase coverage"):
            list(chapters.extracts("ukpga/2025/10/enacted", body, panel, [], [], parents(body)))


class Evidence(unittest.TestCase):
    def test_failed_request_cannot_be_dropped(self):
        pages, logs = evidence.load_all()
        del logs["addresses/1.html"]
        with self.assertRaisesRegex(ValueError, "Failure list"):
            evidence.confirm_notes(pages, logs)

    def test_right_label_in_wrong_subsection_does_not_count(self):
        pages, logs = evidence.load_all()
        root = evidence.panel(pages, "film/1")
        active = parents(root)[evidence.one(root, "section-27-3")]
        link, = [n for n in active.iter(X + "a") if words(n) == "subsection (2)"]
        link.set("href", SITE + "ukpga/2009/4/section/1179DJ")
        self.assertIn(("subsection (2)", SITE + "ukpga/2009/4/section/1179FC"), evidence.hrefs(root))
        with self.assertRaisesRegex(ValueError, "Separate view out-ukpga-8-53"):
            evidence.confirm_notes(pages, logs)

    def test_whole_page_success_does_not_validate_a_fragment(self):
        pages, _ = evidence.load_all()
        landing = pages["alternates/12.html"]
        evidence.one(landing, "section-3-4")
        ET.SubElement(landing, X + "a", name="sec_3__subsec_4")
        with self.assertRaisesRegex(ValueError, "Now has marker"):
            evidence.chapter_names(pages)

    def test_rebuild(self):
        summary, docs = study.rebuild()
        self.assertEqual(summary, json.loads(study.SUMMARY.read_bytes()))
        self.assertEqual(docs, json.loads(gzip.decompress(study.SURVEY.read_bytes())))
        self.assertEqual(summary["short"]["count"], 815)
        self.assertEqual(summary["ranges"]["endpoints"], {"local": 281, "plain": 67, "outward": 14})
        self.assertEqual(summary["evidence"]["outward"], {"context": 16, "fragment": 1, "http": 12, "prose": 1})


if __name__ == "__main__":
    unittest.main()
