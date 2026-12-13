"""Local controls for the fragment checks. No network or PDF tools required."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree as ET

import atlas_marks
import record
import title_marks
from pinpoints import LEG, Links, bill_copy, classify, verified_parent


BASE = LEG + "uksi/2004/3391/regulation/2/2025-01-01"
PIN = BASE + "#regulation-2-1"
MISSING = {BASE: {"targets": {"regulation-2-1": "missing"}, "provision_id": "regulation-2"}}


def parse(page, source):
    links = defaultdict(Counter)
    parser = Links(page, links)
    parser.feed(source)
    parser.close()
    return links


def element(text):
    return f'<html xmlns="http://www.w3.org/1999/xhtml"><body>{text}</body></html>'.encode()


class Origins(unittest.TestCase):
    def test_warnings_belong_to_the_caption_containing_the_link(self):
        notes = Counter()
        parser = Links("atlas-example", defaultdict(Counter), {}, notes)
        warning = '<span class="repeal-tag">look again</span>'
        parser.feed(f'<figcaption><a href="{PIN}">regulation 2(1)</a>{warning}</figcaption>')
        self.assertEqual(notes, {(PIN, "repeal-tag"): 1})
        with self.assertRaisesRegex(ValueError, "warning must follow"):
            parser.feed(warning)

    def test_captions_follow_the_original_link_and_each_copy_agrees(self):
        captions = {}
        parser = Links("atlas-example", defaultdict(Counter), captions)
        parser.feed(f'<a data-pinpoint="{PIN}" href="{BASE}">regulation <b>2(1)</b> <svg></svg></a>')
        self.assertEqual(captions, {PIN: "regulation 2(1)"})
        with self.assertRaisesRegex(ValueError, "Inconsistent Atlas locator"):
            parser.feed(f'<a href="{PIN}">regulation 2(2)</a>')

    def test_entities_and_multiplicity(self):
        anchor = '<a href="https://example.org/?x=1&amp;y=2#hello">go</a>'
        self.assertEqual(parse("article", anchor * 2 + f'<script>{anchor}</script><a href="#x">here</a>'),
                         {"https://example.org/?x=1&y=2#hello": {("article", "editorial"): 2}})

    def test_published_and_suggested_addresses(self):
        tag = f'<a href="{PIN}">go</a>'
        notes = f'<dl class="compare-links"><dt>x</dt><dd>{tag}</dd><dt>y</dt><dd>{tag}</dd></dl>'
        for page, html in [
            ("annotations", notes),
            ("act-ukpga-26", f'<div id="statute"><div>{tag}</div></div>{tag}'),
            ("pointers", f'<div class="destination">{tag}</div>{tag}'),
            ("quotations", f'<div class="destination">{tag}{tag}</div>'),
        ]:
            with self.subTest(page=page):
                self.assertEqual(parse(page, html)[PIN], {(page, "publisher"): 1, (page, "editorial"): 1})

    def test_replacement_retains_original(self):
        attr = f'<a href="{BASE}" data-pinpoint="{PIN}">open</a>'
        self.assertEqual(parse("comparison", attr)[PIN], {("comparison", "provision"): 1})
        with self.assertRaises(ValueError):
            parse("comparison", attr.replace("2025", "2026", 1))
        with self.assertRaises(ValueError):
            parse("act-ukpga-26", attr)

    def test_propose_only_if_captured_and_on_expected_page(self):
        tag = f'<a href="{PIN}">open</a>'
        links = parse("comparison", tag)
        self.assertEqual(record.proposed(links, MISSING), {PIN: BASE})
        self.assertEqual(record.proposed(links, {}), {})
        with self.assertRaises(ValueError):
            record.proposed(parse("chapter", tag), MISSING)
        with self.assertRaises(ValueError):
            record.proposed(links, {BASE: dict(MISSING[BASE], effective="https://example.org")})
        with self.assertRaises(ValueError):
            record.proposed(links, {BASE: dict(MISSING[BASE], provision_id="regulation-3")})

    def test_renumbered_child_needs_a_checked_xml_caption(self):
        base = LEG + "uksi/1998/3132/rule/19.14/2025-01-01"
        response = {base: {"provision_id": "rule-19.14"}}
        self.assertTrue(verified_parent(base + "#rule-19.9-1-a", response))
        self.assertFalse(verified_parent(base + "#rule-19.9-1-b", response))


class Targets(unittest.TestCase):
    def test_literal_identity_and_named_fallback(self):
        data = b'<html><a id="a" name="a"></a><a name="b"></a><input name="c"></html>'
        self.assertEqual(record.html(data, {"a", "b", "c", "A"}, False)[0],
                         {"a": "id", "b": "name", "c": "missing", "A": "missing"})

    def test_repetition_and_nesting(self):
        raw = element('<p><span id="x"><span id="x">x</span></span></p>'
                      '<p><span id="y">b</span> first</p><p><span id="y">b</span> second</p>')
        found, repeated = record.html(raw, {"x", "y"}, True)
        self.assertEqual(found, {"x": "nested", "y": "repeated"})
        self.assertEqual([t["opening"] for t in repeated["y"]], ["b first", "b second"])
        self.assertEqual(len({t["text_sha256"] for t in repeated["y"]}), 2)

    def test_standalone_anchors_record_their_headings(self):
        label = '<a id="h" class="LegAnchorID"></a>'
        raw = element(label + '<h5>Section</h5>' + label + '<h6>Group</h6>')
        self.assertEqual([t["container"] for t in record.html(raw, {"h"}, True)[1]["h"]], ["h5", "h6"])

    def test_blocked_page_is_not_a_missing_id(self):
        with self.assertRaises(ValueError):
            record.html(b'<html><title>Just a moment...</title></html>', {"x"}, False)
        with self.assertRaises(ValueError):
            record.html(b'<response><id>ok</id></response>', {"x"}, True)

    def test_fragment_decoding_preserves_plus(self):
        data = {BASE: {"targets": {"£+3": "id"}}}
        self.assertEqual(classify(BASE + "#%C2%A3+3", data), "id")
        self.assertEqual(classify(BASE + "#%C2%A3%203", data), "unchecked-html")

    def test_pdf_last_page_and_malformed_fragments(self):
        for suffix in ("/Download", "/file.pdf"):
            base = BASE + suffix
            data = {base: {"pages": 2}}
            self.assertEqual(classify(base + "#page=2", data), "counted-pages")
            for end in ("3", "0", "02", "-1", "one", "1#page=2"):
                with self.subTest(end=end), self.assertRaises(ValueError):
                    classify(base + "#page=" + end, data)
        self.assertEqual(classify(BASE + ".pdf#page=1", {}), "unchecked-pdf")

    def test_same_bill_file_in_other_channel(self):
        base = "https://bills.parliament.uk/publications/56527/documents/5212"
        other = bill_copy(base)
        self.assertEqual(other, "https://bills-api.parliament.uk/api/v1/Publications/56527/Documents/5212/Download")
        item = dict(alternative=other, targets={"sec_78": "id"})
        self.assertEqual(classify(base + "#sec_78", {base: item}), "bill-copy")
        item["alternative"] = other.replace("5212", "5213")
        with self.assertRaises(ValueError):
            classify(base + "#sec_78", {base: item})


class TitleMarks(unittest.TestCase):
    def spans(self, source):
        root = ET.fromstring(f'<Text xmlns="{title_marks.X[1:-1]}">{source}</Text>')
        parts = list(title_marks.pieces(root))
        line = " ".join("".join(s for s, _ in parts).split())
        return [title_marks.covering(parts, hit) for hit in re.finditer("One Act", line)]

    def test_inline_change_and_unmarked_tail(self):
        inside, after = self.spans('x<Repeal>One  <Emphasis>Act</Emphasis></Repeal> One Act')
        self.assertEqual([n.tag for n in inside], [title_marks.X + "Repeal"])
        self.assertFalse(after)
        self.assertEqual(self.spans('<BlockAmendment>One Act</BlockAmendment>One Act'), [()])

    def test_inner_addition_is_distinct_from_an_enclosing_addition(self):
        span, = self.spans('<Addition><Repeal><Addition>One Act</Addition></Repeal></Addition>')
        self.assertEqual([n.tag.removeprefix(title_marks.X) for n in span], ["Repeal", "Addition"])

    def test_do_not_guess_at_partial_or_nested_changes(self):
        with self.assertRaisesRegex(ValueError, "partly marked"):
            self.spans('One <Repeal>Act</Repeal>')
        with self.assertRaisesRegex(ValueError, "nested marks"):
            self.spans('<Repeal><Repeal>One Act</Repeal></Repeal>')

    def test_paths_are_directed_and_exclude_self(self):
        found = title_marks.paths({("a", "b"), ("b", "a"), ("b", "c"), ("a", "d"), ("d", "c")})
        self.assertNotIn(("a", "a"), found)
        self.assertNotIn(("c", "a"), found)
        self.assertEqual(found["a", "c"], ["a", "b", "c"])

    def test_removing_a_title_preserves_independent_citation_tags(self):
        note = {"target": "b", "title": "Title", "replacement_match": False, "inner_changes": []}
        hit = dict(source="a", target="b", origin="a/section/1", anchor="x", status="", prospective=False,
                   snippet=["", "Title", ""])
        notes = {LEG + "a/section/1/2025-01-01#x": note}
        graph = [dict(inSample=True, source="a", target="b", methods={"SampleTitle": ["x"], "Citation": ["y"]})]
        result = title_marks.sensitivity([hit], notes, graph)
        self.assertEqual(result["all"]["hits"], [1, 0])
        self.assertEqual(result["all"]["direct"], [1, 1])
        with self.assertRaises(ValueError):
            title_marks.sensitivity([hit, hit], notes, graph)


class Evidence(unittest.TestCase):
    def test_subordinate_identifier_does_not_overrule_printed_number(self):
        raw = b'''<Legislation xmlns="http://www.legislation.gov.uk/namespaces/legislation">
                  <P1 IdURI="http://www.legislation.gov.uk/id/a/2000/1/rule/19.14">
                    <Pnumber>19.14</Pnumber>
                    <P2 id="rule-19.9-1"><Pnumber><Addition>1</Addition></Pnumber></P2>
                  </P1></Legislation>'''
        captions, changes = {}, {}
        atlas_marks.inspect(raw, {("a/2000/1/rule/19.14", "rule-19.9-1")}, captions, changes)
        url = LEG + "a/2000/1/rule/19.14/2025-01-01#rule-19.9-1"
        self.assertEqual(captions, {url: "rule 19.14(1)"})
        self.assertEqual(changes, {url: "identifier"})
        with self.assertRaisesRegex(ValueError, "Check the printed provision"):
            atlas_marks.inspect(raw.replace(b"19.14</", b"19.1</"),
                                {("a/2000/1/rule/19.14", "rule-19.9-1")}, {}, {})

    def test_markup_quoted_inside_an_amendment_is_not_an_address(self):
        raw = b'''<Legislation xmlns="http://www.legislation.gov.uk/namespaces/legislation">
                    <P1 IdURI="http://www.legislation.gov.uk/id/a">
                      <BlockAmendment><P2 id="x">incidental wording</P2></BlockAmendment>
                    </P1></Legislation>'''
        with self.assertRaisesRegex(ValueError, "Missing parent"):
            atlas_marks.inspect(raw, {("a", "x")})

    def test_redirect_with_fragment_cannot_stand_in_for_its_source(self):
        with TemporaryDirectory() as tmp:
            manifest = Path(tmp) / "manifest.json"
            (manifest.parent / "sample").write_bytes(b"invalid")
            final = BASE.replace("2025", "2026")
            info = dict(url=BASE, file="sample", http=200, effective=final+"#other",
                        sha256="a"*64, observed="2026-12-13")
            manifest.write_text(json.dumps({"x": info}))
            files = record.available([manifest], {BASE: None, final: None})
            self.assertEqual(set(files), {final})
            with self.assertRaisesRegex(ValueError, "Check the response"):
                record.examine(final, files[final], {"x"})

    def test_xml_identifier_must_be_within_the_cited_provision(self):
        raw = b'''<Legislation xmlns="http://www.legislation.gov.uk/namespaces/legislation">
                    <P1 IdURI="http://www.legislation.gov.uk/id/a"><P2 id="x">first</P2></P1>
                    <P1 IdURI="http://www.legislation.gov.uk/id/b"><P2 id="y">second</P2></P1>
                 </Legislation>'''
        self.assertEqual(atlas_marks.inspect(raw, {("a", "x")}), {})
        with self.assertRaisesRegex(ValueError, "Missing parent"):
            atlas_marks.inspect(raw, {("a", "y")})


if __name__ == "__main__":
    unittest.main()
