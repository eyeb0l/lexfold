"""Small, deliberately perturbed documents plus checks on the published tables."""
import csv
import gzip
import json
import unittest
import xml.etree.ElementTree as ET

if __package__:
    from . import inventory as inv
else:
    import inventory as inv


def clml(body, pre="", schedules=""):
    return ET.fromstring(f"""<Legislation xmlns="{inv.CL[1:-1]}"><Primary>
        <PrimaryPrelims>{pre}</PrimaryPrelims><Body>{body}</Body><Schedules>{schedules}</Schedules>
        </Primary></Legislation>""")


def page(snippet, outside=""):
    return ET.fromstring(f"""<html xmlns="{inv.H[1:-1]}"><body>{outside}
        <div id="viewLegSnippet">{snippet}</div></body></html>""")


def by_id(xml, html):
    rows, headings, x, h = inv.compare("test", xml, html)
    return {row["id"]: row for row in rows}, headings, x, h


class InventoryTests(unittest.TestCase):
    def test_different_perimeters_hash_only_and_nonlocal(self):
        xml = clml('<InternalLink Ref="p"/>', pre='<InternalLink Ref="front"/>',
                   schedules='<InternalLink Ref="p"/><FootnoteRef Ref="f"/>')
        html = page('<a href="#p"/><a href="#p"/><a id="p"/><a href=""/>'
                    '<a href="https://example.org/#p"/><div class="LegFootnote"><a href="#f"/></div>',
                    '<a href="#p"/><a href="#"/>')
        rows, _, x, h = by_id(xml, html)
        self.assertEqual((x["out_of_scope_internal"], x["FootnoteRef"]), (1, 1))
        self.assertNotIn("front", rows)
        self.assertEqual([rows["p"][k] for k in ("xml", "snippet", "surround", "html_ids")], [2, 2, 1, 1])
        self.assertEqual([h[k] for k in ("snippet_no_href", "snippet_empty_href", "surround_hash_only",
                                         "other_with_hash", "marginal_fragment")], [1, 1, 1, 1, 1])
        self.assertEqual(inv.summarise(rows.values())["html_excess"], 1)

    def test_changed_href_makes_two_frequency_differences(self):
        xml = clml('<InternalLink Ref="a"/><InternalLink Ref="a"/>')
        rows, *_ = by_id(xml, page('<a href="#a"/><a href="#b"/><p id="a"/><p id="b"/>'))
        summary = inv.summarise(rows.values())
        self.assertEqual((summary["unequal_identifiers"], summary["xml_excess"], summary["html_excess"]),
                         (2, 1, 1))

    def test_balanced_swap_is_invisible_to_this_method(self):
        xml = clml('<InternalLink Ref="a">first</InternalLink><InternalLink Ref="b">second</InternalLink>')
        rows, *_ = by_id(xml, page('<a href="#b">first</a><a href="#a">second</a>'))
        self.assertEqual(inv.summarise(rows.values())["unequal_identifiers"], 0)

    def test_id_change_is_detected_without_reassigning_a_named_or_near_match(self):
        xml = clml('<P1 id="p001"><Pnumber>1</Pnumber></P1><InternalLink Ref="p001"/>')
        for marker, expected in [('<p id="p001"/>', ("single", 0, 0)),
                                 ('<p id="P-001"/>', ("missing", 1, 0)),
                                 ('<a name="p001"/>', ("missing", 0, 1))]:
            rows, *_ = by_id(xml, page('<a href="#p001"/>' + marker))
            r = rows["p001"]
            self.assertEqual((r["shape"], r["near"], r["names"]), expected)
            self.assertEqual(r["xml"], r["snippet"])

    def test_hidden_target_and_surround_are_in_full_page_count(self):
        xml = clml('<InternalLink Ref="p"/>')
        rows, *_ = by_id(xml, page('<a href="#p"/>', '<div style="display: none"><p id="p"/></div>'))
        self.assertEqual([rows["p"][k] for k in ("html_ids", "outside_ids", "hidden_ids")], [1, 1, 1])

    def test_two_identical_numbers_must_actually_be_nested(self):
        xml = clml('<P1 id="v"><Pnumber>8</Pnumber></P1><InternalLink Ref="v"/>')
        for value, expected in [('<span id="v">8</span><span id="v">8</span>', "other_multiple"),
                                ('<span id="v"><span id="v">7</span></span>', "other_multiple"),
                                ('<span id="v"><span id="v">8</span></span>', "one_number"),
                                ('<span id="v"><span id="v"><span xml:lang="cy">8</span></span></span>',
                                 "one_number")]:
            rows, *_ = by_id(xml, page('<a href="#v"/>' + value))
            self.assertEqual(rows["v"]["shape"], expected)

    def test_separate_headings_retain_their_order(self):
        marker = '<a id="s" class="LegAnchorID"/>'
        html = page(marker + '<h3 class="LegP1Container"><span>1</span><span>Words</span></h3>'
                    + marker + '<h4 class="LegP2GroupTitle">Next</h4><a href="#s"/>')
        rows, headings, *_ = by_id(clml('<InternalLink Ref="s"/>'), html)
        self.assertEqual(rows["s"]["shape"], "several_headings")
        self.assertEqual(headings[0]["headings"], ["1 Words", "Next"])

    def test_quoted_target_uses_nearest_context_and_is_counted_without_a_pointer(self):
        xml = clml('<BlockAmendment Context="schedule"><BlockAmendment Context="main">'
                   '<P1group><Title>Words</Title><P1 id="u"><Pnumber>2</Pnumber></P1></P1group>'
                   '</BlockAmendment></BlockAmendment>')
        host = '<h2><span class="LegP1No">2</span><span class="LegP1GroupTitle">Words</span></h2>'
        quote = '<h3><span class="LegP1NoC1Amend">“2</span><span class="LegP1GroupTitle">Words</span></h3>'
        for body, expected in [(host + quote, (2, 1, 0)), (quote.replace("“2", "“2."), (0, 1, 0)),
                               (host, (1, 0, 0)), ('<a id="alternative"/>' + quote, (1, 1, 1))]:
            rows, *_ = by_id(xml, page(body))
            u = rows["u"]
            self.assertEqual((u["xml"], u["context"], u["shape"]), (0, "main", "missing"))
            self.assertEqual((u["strict_heads"], u["amend_heads"], u["anchored_heads"]), expected)

    def test_unhandled_link_forms_fail_explicitly(self):
        for body in ('<base href="/elsewhere"/>', '<area href="#p"/>', '<a href="#%70"/>',
                     '<a href="/test#p"/>', '<div xml:base="other"/>'):
            with self.subTest(body=body), self.assertRaises(ValueError):
                by_id(clml(""), page(body))

    def test_edition_and_language_check_takes_precedence_over_english_interface(self):
        key = "asc/2025/1/enacted/welsh"
        raw = f"""<html xmlns="{inv.H[1:-1]}" xml:lang="en"><head>
              <meta name="DC.language" content="cy"/></head><body>
              <div id="viewLegSnippet" class="LegSnippet">
              <p class="crest"><a href="/asc/2025/1/introduction/enacted/welsh"/></p></div>
              </body></html>""".encode()
        inv.page_tree(raw, key)
        for wrong in (raw.replace(b'content="cy"', b'content="eng"'), raw.replace(b'/welsh', b'')):
            with self.assertRaises(ValueError):
                inv.page_tree(wrong, key)


class PublishedTables(unittest.TestCase):
    def test_selected_texts_and_pointer_totals(self):
        with (inv.HERE / "pages.tsv").open(encoding="utf-8") as f:
            pages = list(csv.DictReader(f, delimiter="\t"))
        self.assertEqual((len(pages), len({p["key"] for p in pages})), (73, 73))
        self.assertEqual(sum(int(p["xml"]) for p in pages if p["cohort"] == "extension"), 434)
        self.assertEqual(sum(int(p["xml"]) for p in pages if p["cohort"] == "original"), 19542)
        self.assertEqual(sum(p["xml"] == "0" for p in pages), 23)
        self.assertTrue(all(p["xml"] == p["snippet_fragment"] and p["unequal_identifiers"] == "0"
                            for p in pages))
        self.assertEqual(sum(p["missing"] != "0" and (p["one_number"] != "0" or p["several_headings"] != "0")
                             for p in pages), 14)

    def test_all_identifiers_and_negative_controls(self):
        with gzip.open(inv.HERE / "destinations.tsv.gz", "rt", encoding="utf-8") as f:
            rows = list(csv.DictReader(f, delimiter="\t"))
        self.assertEqual(len(rows), len({(r["key"], r["id"]) for r in rows}))
        self.assertTrue(all(r["xml"] == r["snippet"] for r in rows))
        targets = [r for r in rows if int(r["xml"])]
        self.assertEqual(len(targets), 9160)
        self.assertTrue(all(r["xml_ids"] == "1" and r["surround"] == "0" for r in targets))
        self.assertEqual(sum(int(r["xml"]) for r in targets if r["html_ids"] == "0"), 2040)
        self.assertEqual(sum(int(r["xml"]) for r in targets if int(r["html_ids"]) > 1), 751)
        missing = [r for r in rows if r["shape"] == "missing"]
        self.assertEqual(len(missing), 516)
        self.assertTrue(all(r["context"] == "main" and r["amend_heads"] == "1"
                            and r["anchored_heads"] == r["near"] == "0" for r in missing))
        self.assertEqual(len({(r["key"], r["head_positions"]) for r in missing}), 516)
        self.assertEqual([r["id"] for r in missing if r["xml"] == "0"], ["p04136"])
        self.assertEqual([r["id"] for r in missing if r["strict_heads"] == "2"], ["p00166"])
        report = json.loads((inv.HERE / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual([(r["id"], r["pointers"]) for r in report["repeated_headings"]],
                         [("section-66", 9), ("section-78", 4), ("section-89", 0), ("section-1", 21)])


if __name__ == "__main__":
    unittest.main()
