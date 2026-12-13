"""Synthetic mutations. No external access or archived inputs required."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parent))
from recover import H, L, M, analyse, tokens


KEY = "ukpga/2025/999/enacted"
REF = "opaque-reference"
SOURCE = f"""<Legislation xmlns="{L[1:-1]}"><Primary><Body>
<P1 id="section-1"><Pnumber>1</Pnumber><P1para>
<Text>After <InternalLink Ref="{REF}">the provision</InternalLink> insert—</Text>
<BlockAmendment Context="main"><P1group><Title>Duty of <Emphasis>care</Emphasis></Title>
<P1 id="{REF}"><Pnumber PuncAfter=".">7A</Pnumber><P1para>
<P2><Pnumber>1</Pnumber><P2para><Text>The duty does not extend to dogs.</Text></P2para></P2>
</P1para></P1></P1group></BlockAmendment></P1para></P1>
<P1 id="section-2"><Pnumber>2</Pnumber></P1>
</Body></Primary></Legislation>"""
PAGE = f"""<html xmlns="{H[1:-1]}"><body>
<a href="https://example.org/elsewhere#{REF}">Different page</a>
<div id="viewLegSnippet">
<a id="section-1"></a>
<h4 class="LegP1Container"><span class="LegDS LegP1No">7A.</span><span class="LegP1GroupTitle">Duty of care</span></h4>
<p class="LegRHS">After <a href="#{REF}" title="an unrelated tooltip">the provision</a> insert—</p>
<h4 class="LegP1ContainerFirst"><span class="LegDS LegP1NoC1Amend"><span class="LegAmendQuote">“</span>7A.</span><span class="LegP1GroupTitleFirstC1Amend">Duty of care</span></h4>
<p><span>(1)</span>The duty does not extend to dogs.<span class="LegAmendQuote">”</span>.</p>
<a id="section-2"></a>
</div></body></html>"""


class Recovery(unittest.TestCase):
    def setUp(self):
        self.source = ET.fromstring(SOURCE)
        self.page = ET.fromstring(PAGE)
        self.snippet = self.page.find(".//"+H+"div")
        self.head = self.snippet[3]
        self.body = self.snippet[4]
        self.group = self.source.find(".//"+L+"P1group")

    def row(self):
        result = analyse(KEY, self.source, self.page)
        self.assertEqual(len(result), 1)
        return result[0]

    def unresolved(self):
        row = self.row()
        self.assertEqual(row["status"], "open")
        self.assertEqual(row["confidence"], "unresolved")
        self.assertIsNone(row["number_css"])
        return row

    def test_opaque_ref_and_same_public_title(self):
        row = self.row()
        self.assertEqual(row["status"], "located")
        self.assertEqual(row["ref"], REF)
        self.assertEqual(row["number"], "7A")
        self.assertEqual(row["number_text"], "“7A.")
        self.assertEqual(row["candidates"]["number_title"], 2)
        self.assertEqual(row["candidates"]["quoted_pair"], 1)
        self.assertEqual(row["number_css"],
                         "#viewLegSnippet > h4:nth-of-type(2) > span.LegP1NoC1Amend:nth-child(1)")

    def test_missing_heading_cannot_fall_back_to_public_section(self):
        self.snippet.remove(self.head)
        self.assertEqual(self.unresolved()["candidates"]["number_title"], 1)

    def test_missing_number_element(self):
        self.head.remove(self.head[0])
        self.unresolved()

    def test_number_without_expected_punctuation(self):
        self.head[0][0].tail = "7A"
        self.unresolved()

    def test_different_number(self):
        self.head[0][0].tail = "7B."
        self.unresolved()

    def test_different_title(self):
        self.head[1].text = "Duty to care"
        self.unresolved()

    def test_different_introductory_words(self):
        self.snippet[2].text = "Before "
        self.assertEqual(self.unresolved()["candidates"]["neighbours"], 1)

    def test_lost_public_neighbour(self):
        self.snippet.remove(self.snippet[5])
        self.unresolved()

    def test_separate_copies_of_public_neighbour(self):
        self.snippet.append(deepcopy(self.snippet[0]))
        self.unresolved()

    def test_nested_copies_of_public_neighbour(self):
        self.snippet[0].append(deepcopy(self.snippet[0]))
        self.assertEqual(self.row()["public_id_occurrences"], [2, 1])

    def test_missing_body_words_in_attribute_are_not_text(self):
        self.body.set("title", "The duty does not extend to dogs.")
        self.body[0].tail = "The duty does extend to dogs."
        self.assertEqual(self.unresolved()["candidates"]["instruction"], 1)

    def test_changed_body_punctuation(self):
        self.body[0].tail = "The duty does not extend to dogs?"
        self.unresolved()

    def test_case_and_word_boundaries(self):
        self.assertNotEqual(tokens("has no effect"), tokens("hasno effect"))
        self.assertNotEqual(tokens("not"), tokens("NOT"))
        self.assertEqual(tokens("no\n effect"), tokens("no effect"))

    def test_extra_body_words_before_closing_quote(self):
        self.body[0].tail += " A further proviso."
        self.unresolved()

    def test_unwrapped_words_between_heading_and_body(self):
        self.head.tail = "Except in Scotland."
        self.unresolved()

    def test_unclosed_quote_without_next_heading(self):
        self.body.remove(self.body[-1])
        self.unresolved()

    def test_indistinguishable_repetitions_are_not_broken_by_order(self):
        # Two identical P1s in the same quotation. The last one closes it.
        head2, body2 = deepcopy(self.head), deepcopy(self.body)
        self.body.remove(self.body[-1])
        head2[0].remove(head2[0][0])
        head2[0].text = "7A."
        self.snippet.insert(5, head2)
        self.snippet.insert(6, body2)
        row = self.row()
        self.assertEqual(row["status"], "ambiguous")
        self.assertIsNone(row["number_css"])
        self.assertEqual(len(set(row["alternatives"])), 2)

    def test_repeated_xml_target_id(self):
        self.group.append(deepcopy(self.group[1]))
        self.unresolved()

    def test_distinct_references_cannot_share_a_number_element(self):
        group2 = deepcopy(self.group)
        group2[1].set("id", "other")
        self.source.find(".//"+L+"BlockAmendment").append(group2)
        ET.SubElement(self.source.find(L+"Primary"), L+"InternalLink", Ref="other")
        ET.SubElement(self.snippet, H+"a", href="#other")
        rows = analyse(KEY, self.source, self.page)
        self.assertEqual(len(rows), 2)
        for row in rows:
            self.assertEqual(row["status"], "ambiguous")
            self.assertIsNone(row["number_css"])
            self.assertNotIn("class_ordinal", row)

    def test_real_id_removes_case_from_frame(self):
        self.head[0].set("id", REF)
        self.assertEqual(analyse(KEY, self.source, self.page), [])

    def test_legacy_anchor_changes_address_evidence(self):
        ET.SubElement(self.snippet, H+"a", name=REF)
        self.unresolved()

    def test_no_extra_unpaired_pointers(self):
        ET.SubElement(self.snippet, H+"a", href="#"+REF)
        self.unresolved()

    def test_graphic_alternative_checks_resource_not_alt_string(self):
        xml = f"""<Formula xmlns="{L[1:-1]}" AltVersionRefs="v1"><math xmlns="{M[1:-1]}"/></Formula>"""
        self.group[1].find(L+"P1para").append(ET.fromstring(xml))
        version = ET.SubElement(self.source, L+"Version", id="v1", Class="graphic")
        ET.SubElement(version, L+"Image", ResourceRef="r1")
        resource = ET.SubElement(self.source, L+"Resource", id="r1")
        ET.SubElement(resource, L+"ExternalVersion", URI="http://www.legislation.gov.uk/images/right")
        image = ET.Element(H+"img", {"class": "LegInlineImage", "alt": "Formula", "src": "/images/right"})
        self.body.insert(1, image)
        self.assertEqual(self.row()["graphic_paths"], ["/images/right"])
        image.set("src", "/images/wrong")
        self.assertEqual(self.unresolved()["reason"], "Graphic resource differs")

    def test_rendered_list_labels_are_checked(self):
        paragraph = self.group[1].find(L+"P1para")
        ordered = ET.SubElement(paragraph, L+"OrderedList", Type="alpha", Decoration="parens")
        ET.SubElement(ET.SubElement(ordered, L+"ListItem"), L+"Text").text = "First."
        self.body[0].tail += "(a)First."
        self.assertEqual(self.row()["status"], "located")
        self.body[0].tail = self.body[0].tail.replace("(a)", "(b)")
        self.unresolved()


if __name__ == "__main__":
    unittest.main()
