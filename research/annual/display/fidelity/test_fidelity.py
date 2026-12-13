"""In-memory mutations of readings and a temporary local resource. No network access."""
from hashlib import sha256
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fidelity import HERE, PUBLISHER, XHTML, compare, page_name


KEY = "ukpga/2025/8/enacted"
ROW = dict(ref="missing", status="located", number_text="“2A.", number="2A", pointers=1,
           number_css="#viewLegSnippet > h3:nth-of-type(2) > span.LegP1NoC1Amend:nth-child(1)")
TABLE = """<h4 class="LegTableTitle">Scale</h4>
<table><colgroup><col/><col/><col/></colgroup>
<thead><tr><th scope="col" rowspan="2">Rate</th><th scope="colgroup" colspan="2">Years</th></tr>
<tr><th></th><th>2</th></tr></thead>
<tbody><tr><td>100</td><td>25</td><td>30</td></tr></tbody></table>"""
FIGURE = PUBLISHER + "ukpga/2025/8/images/ukpga_20250008_en_001"
RESOURCE = b"synthetic local file for the byte comparison"
ARCHIVE = {FIGURE: (sha256(RESOURCE).hexdigest(), "A divided by B")}
SOURCE = f"""<html xmlns="{XHTML[1:-1]}"><body><a href="#chrome">Menu</a>
<div id="viewLegSnippet"><p class="crest"><a href="/intro"><img src="crest.gif"/></a></p>
<h3><span class="LegSN1No" id="one"><span class="LegP1No" id="one">1</span></span><span class="LegPartTitle">Rates</span></h3>
<p>A <em>rate</em> may not exceed 20%. See <a href="#one">it</a> and <a href="#missing">it</a>.</p>
<h3><span class="LegP1NoC1Amend">“2A.</span><span class="LegP1GroupTitle">Dŵr</span></h3>
<p><a href="/other#s2">Part 2</a> and <a href="Other Part 3">Part 3</a>. X<sub>1</sub>”</p>
<a id="start"></a><ul><li>Dogs</li><li>Cats</li></ul><a id="start"></a>
{TABLE}<p><a href="{FIGURE}"><img src="{FIGURE}" alt="Formula"/></a></p>
</div></body></html>"""
READING = f"""<!doctype html><html lang="en-GB"><body><nav><a href="#search">Search</a></nav>
<article id="statute"><section>
<h3><span class="LegSN1No" id="one"><span class="LegP1No">1</span></span> <span class="LegPartTitle">Rates</span></h3>
<p>A <em>rate</em> may  not exceed 20%. See <a id="ref-1" data-address="repeated" data-positions="1"
aria-describedby="repeated-note" href="#one">it</a> and <a id="ref-2" data-address="restored" data-origin="one"
aria-describedby="restored-note" href="#missing">it</a>.</p>
<h3><span class="LegP1NoC1Amend" data-restored="2A" id="missing">“2A.</span> <span class="LegP1GroupTitle">Dŵr</span></h3>
<p><a id="out-1" data-from="section 2" href="{PUBLISHER}other#s2">Part 2</a> and <a id="out-2" data-from="section 2(1)" href="{PUBLISHER}ukpga/2025/8/Other%20Part%203">Part 3</a>. X<sub>1</sub>”</p>
<a id="start"></a><ul><li>Dogs</li><li>Cats</li></ul>
<div>{TABLE}</div><p><a href="local.gif" data-source="{FIGURE}"><img src="local.gif" alt="A divided by B"></a></p>
</section></article><p id="restored-note">Restored destination.</p><p id="repeated-note">Repeated destination.</p>
<script>void 0</script></body></html>"""


def outward_rows(key=KEY):
    book, suffix = key.split("/enacted")
    origin = PUBLISHER + book + "/section/2"
    return [dict(index=1, href="/other#s2", label="Part 2", source=origin + "/enacted" + suffix),
            dict(index=2, href="Other Part 3", label="Part 3", source=origin + "/1/enacted" + suffix)]


class Fidelity(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory(dir=HERE)
        self.addCleanup(directory.cleanup)
        self.site = Path(directory.name)
        (self.site / "local.gif").write_bytes(RESOURCE)

    def check_reading(self, html=READING, row=ROW, key=KEY):
        return compare(key, SOURCE.encode(), [row], ARCHIVE, reading=html.encode(), site=self.site,
                       survey=outward_rows(key))

    def reject(self, before, after, why):
        self.assertIn(before, READING)
        with self.assertRaisesRegex(ValueError, why):
            self.check_reading(READING.replace(before, after, 1))

    def test_wrappers_layout_and_mixed_links(self):
        stats, images = self.check_reading()
        self.assertEqual((stats["internal"], stats["external"], stats["targets"]), (2, 2, 2))
        self.assertEqual((stats["restored"], stats["retained_ids"], stats["duplicate_occurrences"]), (1, 2, 2))
        self.assertEqual((stats["header_cells"], stats["data_cells"], stats["added_spaces"]), (4, 3, 2))
        self.assertEqual(images, [FIGURE])

    def test_outward_positions_and_sources(self):
        self.reject('id="out-1"', "", "outward")
        self.reject('data-from="section 2"', 'data-from="section 1"', "outward")
        self.reject('href="local.gif"', 'id="out-3" href="local.gif"', "outward")
        self.reject('id="ref-1"', 'id="ref-1" data-reading="outward"', "outward")
        for attribute in ("data-reading", "data-study", "aria-describedby", "data-address", "data-positions", "title"):
            with self.subTest(attribute=attribute):
                self.reject('id="out-1"', f'id="out-1" {attribute}="outward"', "outward")
        swapped = READING.replace("out-1", "out-temp").replace("out-2", "out-1").replace("out-temp", "out-2")
        with self.assertRaisesRegex(ValueError, "outward"):
            self.check_reading(swapped)
        for change in [dict(index=2), dict(label="Part 3"), dict(shown="Part 2.”"), dict(href="/other#s1"),
                       dict(source=PUBLISHER + "ukpga/2025/1/section/2/enacted"), dict(warning="other")]:
            rows = outward_rows()
            rows[0].update(change)
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "outward"):
                compare(KEY, SOURCE.encode(), [ROW], ARCHIVE, reading=READING.encode(), site=self.site, survey=rows)

    def test_outward_warnings_are_attached_to_this_occurrence_only(self):
        props = ('data-study="annotations.html#example" data-reading="outward" '
                 'aria-describedby="note-out-2" title="Read Part 3." ')
        note = ('<div id="note-out-2"><a href="#out-2">Part 3</a><p>Read Part 3.</p>'
                '<a href="https://example.org/part3">Compare</a>'
                '<a href="annotations.html#example">More</a></div>')
        original = f'href="{PUBLISHER}ukpga/2025/8/Other%20Part%203"'
        html = READING.replace(original, props + original).replace("</body>", note + "</body>")
        survey = outward_rows()
        survey[1]["warning"] = "example"
        row = dict(key=KEY, code="example", index=2, label="Part 3", href="Other Part 3",
                   provision=survey[1]["source"], reason="Read Part 3.", suggested="https://example.org/part3")

        def verify(text, warnings):
            return compare(KEY, SOURCE.encode(), [ROW], ARCHIVE, reading=text.encode(),
                           site=self.site, warnings=warnings, survey=survey)

        self.assertEqual(verify(html, [row])[0]["outward_warnings"], 1)
        for before, after in ((props, ""), ("note-out-2", "note-out-1"), (note, ""),
                              ("example.org/part3", "example.org/part2"), ("#out-2", "#out-1"),
                              ("data-reading=\"outward\"", "data-reading=\"recorded\"")):
            with self.subTest(before=before), self.assertRaisesRegex(ValueError, "outward"):
                verify(html.replace(before, after, 1), [row])
        for errors in ([], [dict(row, index=1)], [row, row], [dict(row, key="ukpga/2025/1/enacted")]):
            with self.subTest(errors=errors), self.assertRaisesRegex(ValueError, "outward"):
                verify(html, errors)

    def test_edition_and_language(self):
        key = "asc/2025/2/enacted/welsh"
        self.assertEqual(page_name(key), "act-asc-2-cy.html")
        self.assertEqual(page_name(KEY), "act-ukpga-8.html")
        with self.assertRaisesRegex(ValueError, "language"):
            self.check_reading(key=key)
        self.reject('<em>', '<em lang="cy">', "Language override")
        welsh = READING.replace('id="statute"', 'id="statute" lang="cy"')
        self.check_reading(welsh.replace("ukpga/2025/8/Other", "asc/2025/2/enacted/Other"), key=key)

    def test_words_punctuation_order_and_diacritics(self):
        for before, after in [("20%", "20"), ("not ", ""), ("Dŵr", "Dwr"), ("2A.", "2A"),
                              ("Cats", "cats"), ("Dogs</li><li>Cats", "Cats</li><li>Dogs"),
                              ("</article>", "extra</article>")]:
            with self.subTest(before=before):
                self.reject(before, after, "Text at")

    def test_word_boundaries_even_across_inline_elements(self):
        self.reject("may  not", "maynot", "Removed space")
        self.reject("</em> may", "</em>may", "Removed space")
        self.reject("exceed", "ex<span> ceed</span>", "Added space")
        source = SOURCE.replace('</span><span class="LegPartTitle">', '</span> <span class="LegPartTitle">')
        joined = READING.replace('</span> <span class="LegPartTitle">', '</span><span class="LegPartTitle">')
        with self.assertRaisesRegex(ValueError, "Removed space"):
            compare(KEY, source.encode(), [ROW], ARCHIVE, reading=joined.encode(), site=self.site, survey=outward_rows())

    def test_equal_counts_but_swapped_destinations(self):
        swapped = READING.replace('href="#one"', 'href="#temp"').replace('href="#missing"', 'href="#one"')
        with self.assertRaisesRegex(ValueError, "Link item"):
            self.check_reading(swapped.replace('href="#temp"', 'href="#missing"'))

    def test_moved_link_extent_and_wrong_source_id(self):
        self.reject('it</a> and', 'it and</a>', "Link item")
        self.reject('id="ref-2"', 'id="ref-3"', "reference source")
        self.reject('href="#one"', '', "reference source|Link item")

    def test_external_href_and_fragment(self):
        self.reject(PUBLISHER + "other#s2", "/other#s2", "absolute HTTPS")
        self.reject("other#s2", "other#s3", "Link item")
        self.reject("Other%20Part%203", "Other%20Part%202", "Link item")

    def test_destination_missing_or_in_wrong_place(self):
        self.reject(' id="missing"', '', "Unresolved")
        self.reject(' id="missing">“2A.</span>', '>“2A.</span><span id="missing"></span>', "ID missing")
        with self.assertRaisesRegex(ValueError, "Wrong printed number"):
            self.check_reading(row={**ROW, "number_text": "2A"})

    def test_labels_and_notes_for_missing_and_repeated_addresses(self):
        self.reject('data-restored="2A"', 'data-restored="3A"', "restored number")
        self.reject('data-positions="1"', 'data-positions="2"', "address notice")
        self.reject('data-address="restored"', '', "address notice")
        self.reject('aria-describedby="restored-note"', '', "Missing description")
        self.reject("Repeated destination.", "", "Missing description")
        self.reject('data-origin="one"', 'data-origin="other"', "Unresolved origin")

    def test_first_occurrence_even_when_nested_numbers_cover_the_same_text(self):
        self.reject(' id="one"><span class="LegP1No"', '><span id="one" class="LegP1No"', "ID one")
        moved = READING.replace('<a id="start"></a>', '').replace('</ul>', '</ul><a id="start"></a>')
        with self.assertRaisesRegex(ValueError, "ID start"):
            self.check_reading(moved)

    def test_repeated_spans_with_identical_label_classes(self):
        source = SOURCE.replace("LegSN1No", "LegP1No")
        reading = READING.replace("LegSN1No", "LegP1No")
        compare(KEY, source.encode(), [ROW], ARCHIVE, reading=reading.encode(), site=self.site, survey=outward_rows())
        moved = reading.replace(' id="one"><span class="LegP1No"', '><span id="one" class="LegP1No"')
        with self.assertRaisesRegex(ValueError, "ID one"):
            compare(KEY, source.encode(), [ROW], ARCHIVE, reading=moved.encode(), site=self.site, survey=outward_rows())

    def test_paragraph_boundaries_and_outline_anchors(self):
        self.reject("may  not", "may </p><p>not", "Paragraph or heading")
        numbered = READING.replace("<section>", "").replace("</section>", "")
        numbered = numbered.replace("<h3>", '<h3 id="heading-1">', 1).replace("#search", "#heading-1")
        self.check_reading(numbered)
        with self.assertRaisesRegex(ValueError, "Unexpected reading IDs"):
            self.check_reading(numbered.replace("heading-1", "heading-2"))
        with self.assertRaisesRegex(ValueError, "No heading"):
            self.check_reading(numbered.replace("#heading-1", "#heading-3"))

    def test_table_spans_scopes_empty_cells_and_column_groups(self):
        for before, after in [('rowspan="2"', ''), ('colspan="2"', 'colspan="3"'), ('scope="col"', 'scope="row"'),
                              ('<col/>', ''), ('<th></th>', ''), ('<th>2</th>', '<td>2</td>'),
                              ('<td>25</td><td>30', '<td>253</td><td>0')]:
            with self.subTest(before=before):
                self.reject(before, after, "Table item")

    def test_table_label_and_subscript(self):
        self.reject("LegTableTitle", "Plain", "Number, title")
        self.reject("<sub>1</sub>", "1", "List or inline emphasis")

    def test_formula_swap_transcription_remote_and_changed_file(self):
        self.reject("A divided by B", "B divided by A", "description")
        self.reject('href="local.gif"', 'href="else.gif"', "preview and resource")
        self.reject('src="local.gif"', 'src="local.gif" srcset="else.gif"', "preview and resource")
        self.reject('data-source="' + FIGURE, 'data-source="' + FIGURE + '2', "Unknown formula")
        with self.assertRaisesRegex(ValueError, "Non-local formula"):
            self.check_reading(READING.replace("local.gif", FIGURE + ".gif"))
        (self.site / "local.gif").write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "Wrong formula bytes"):
            self.check_reading()

    def test_hidden_or_ambiguous_markup(self):
        self.reject('<nav>', '<nav id="one">', "duplicate id")
        self.reject('<body>', '<body hidden>', "Hidden")
        self.reject('<em>', '<em style="display: none">', "Hidden")
        self.reject('<body>', '<body><base href="https://example.org/">', "Base URL")
        self.reject('id="ref-2"', 'id="ref-2" id="other"', "Duplicate attribute")
        self.reject('<a id="start"></a>', '<a id="start"/>', "Self-closing")
        self.reject('</article>', '', "Mismatched end tag")


if __name__ == "__main__":
    unittest.main()
