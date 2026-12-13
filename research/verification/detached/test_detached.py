"""Boundary cases for selecting neighbouring and nested definitions."""

from collections import Counter, defaultdict
import gzip
import json
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

import verify as v

LIST = ('<UnorderedList Class="Definition" Decoration="none"><ListItem><Para>'
        '<Text>“<Term>ship</Term>” includes a boat.</Text></Para></ListItem></UnorderedList>')
LEAD = "<Text>In this section—</Text>"


def numbered(text=LEAD, k=2, mark="2"):
    return (f'<P{k} id="n-{mark}" DocumentURI="http://test/{mark}/2025-01-01">'
            f'<Pnumber>{mark}</Pnumber><P{k}para>{text}</P{k}para></P{k}>')


def tree(s):
    return ET.fromstring(f'<Legislation xmlns="{v.LEG[1:-1]}">{s}</Legislation>')


def flags(text=LEAD, after=LIST):
    parent = tree(f"<P1para>{numbered(text)}{after}</P1para>")[0]
    return v.matches(parent[0], parent, 0)


def scan(s):
    counts, rows, review = Counter(), [], Counter()
    v.scan(tree(s), "test", counts, defaultdict(Counter), defaultdict(Counter), rows, review)
    return counts, rows, review


class Structure(unittest.TestCase):
    def test_same_words_different_boundaries(self):
        self.assertEqual(flags(), {"eligible", "outside", "intro_outside", "seed_shape"})
        self.assertEqual(flags(LEAD + LIST, ""), {"eligible", "inside", "intro_inside"})
        self.assertEqual(flags(LEAD + LIST), {"eligible", "inside", "outside", "both", "intro_inside"})
        self.assertNotIn("seed_shape", flags(after=LIST + "<Text>and</Text>"))
        self.assertNotIn("seed_shape", flags(after=LIST.replace('Decoration="none"', "")))

    def test_run_and_empty_markers_do_not_multiply_the_anchor(self):
        for marker in ("CommentaryRef", "FootnoteRef", "MarginNoteRef"):
            found = flags(after=f"<{marker}/> \n{LIST}<{marker}/>{LIST}")
            self.assertEqual(found, {"eligible", "outside", "bridged", "multiple_lists", "intro_outside"})
        self.assertNotIn("bridged", flags(after=LIST + "<MarginNoteRef/>"))

    def test_intervening_content_and_non_definition_lists(self):
        for gap in ("and", "<Text/>", "<Title>Scope</Title>", "<CommentaryRef/>but",
                    "<FootnoteRef>text</FootnoteRef>", "<BlockAmendment/>"):
            self.assertNotIn("outside", flags(after=gap + LIST), gap)
        for changed in (LIST.replace("Definition", "definition"), LIST.replace("Unordered", "Ordered"),
                        LIST.replace("<UnorderedList ", '<UnorderedList xmlns="urn:other" ')):
            self.assertEqual(flags(after=changed), {"eligible"})

    def test_nested_terms_and_unmarked_definitions(self):
        for substitute in ("ship", "<Term>…</Term>", LIST, "<InlineAmendment><Term>ship</Term></InlineAmendment>"):
            found = flags(after=LIST.replace("<Term>ship</Term>", substitute))
            self.assertEqual(found, {"eligible", "outside", "no_term"})
        self.assertNotIn("inside", flags(f"<OrderedList><ListItem>{LIST}</ListItem></OrderedList>", ""))

    def test_amendment_text_and_inline_tails(self):
        self.assertIn("seed_shape", flags("<Text><Addition>In</Addition> this <CommentaryRef/>section—</Text>"))
        for tag in ("BlockAmendment", "InlineAmendment", "BlockExtract"):
            quoted = f"<{tag}>{numbered()}{LIST}</{tag}>"
            counts, rows, _ = scan(f"<Primary><P1para>{numbered(LEAD + quoted)}</P1para></Primary>")
            self.assertEqual((counts["embedded"], counts["eligible"], counts["inside"], rows), (1, 1, 0, []))

    def test_last_child_and_parent_not_all_siblings(self):
        a = numbered("<Text>The first test</Text>", 3, "a")
        b = numbered("<Text>or the second,</Text>", 3, "b")
        counts, rows, _ = scan("<Primary><P1para>" + numbered(LEAD + a + b + LIST) + "</P1para></Primary>")
        self.assertEqual((counts["eligible"], counts["inside"], counts["outside"], counts["both"]), (3, 1, 1, 0))
        self.assertEqual([r[2] for r in rows], ["n-b"])

    def test_eligibility_and_physical_versions(self):
        extra = (numbered(mark="…") + numbered("<Text>...</Text>") + numbered().replace('id="n-2"', ""))
        case = f"<P1><P1para>{numbered()}{LIST}</P1para></P1>"
        counts, rows, review = scan(f"<Primary>{extra}{case}</Primary><Versions><Version>{case}</Version></Versions>")
        self.assertEqual((counts["no_visible_number"], counts["no_visible_body"], counts["unanchored"]), (1, 1, 1))
        self.assertEqual((counts["seed_shape"], review["unique_address"]), (2, 0))
        self.assertEqual([(r[1], r[3]) for r in rows], [("5", "Primary"), ("7", "Versions")])

    def test_scope_variants_are_distinct_from_the_seed(self):
        for intro in ("In these Regulations–", "in this paragraph :", "In this Article—"):
            self.assertEqual(flags(f"<Text>{intro}</Text>"), {"eligible", "outside", "intro_outside"})
        self.assertEqual(flags("<Text>In this paragraph,</Text>"), {"eligible", "outside"})


class Observations(unittest.TestCase):
    def test_scope_on_the_list_instead_of_the_anchor(self):
        raw = gzip.decompress((v.DATA / "raw/ukpga-2010-15.xml.gz").read_bytes())
        root = ET.fromstring(raw)
        uri = v.SITE + "ukpga/2010/15/schedule/3/paragraph/30D/"
        p1 = v.target(root, uri + v.DAY)[0]
        n, i, parent = v.target(p1, uri + "5/" + v.DAY)
        run = v.neighbours(parent, i)[0]
        self.assertEqual((p1.get("RestrictExtent"), v.body(n)), ("E+W+S", "In this paragraph,"))
        edits = [c for c in run[0].iter(v.LEG + "Addition") if c.get("Extent")]
        self.assertEqual([c.get("Extent") for c in edits], ["E+W", "E+W"])
        for change in edits:
            note, = v.linked_notes(root, [change])
            self.assertTrue(note.startswith("Words in Sch. 3 para. 30D(5) inserted (E.W.)"))

    def test_selected_pairs_and_redirect(self):
        observations = v.compare_pairs()
        self.assertEqual(observations, json.loads((v.HERE / "results.json").read_bytes())["requests"])
        pairs = observations["pairs"]
        self.assertEqual((pairs["shelf"]["narrow_lists"], pairs["turnover"]["narrow_lists"]), (0, 1))
        self.assertEqual(pairs["weight"]["following_labels_in_context"][0], "motor cycle")
        self.assertNotEqual(pairs["gb"]["narrow_p1_text"], pairs["ni"]["narrow_p1_text"])

    def test_matching_bytes_do_not_excuse_wrong_dated_locator(self):
        doc = ET.fromstring(gzip.decompress((v.EVIDENCE / "seed.xml.gz").read_bytes()))
        doc.find(".//" + v.DC + "identifier").text += "/other"
        with patch.object(v, "captured", return_value=doc), self.assertRaisesRegex(ValueError, "locator"):
            v.compare_pairs()

    def test_digest_and_ambiguous_target(self):
        record = json.loads((v.EVIDENCE / "manifest.json").read_bytes())["seed.xml"]
        record["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "Digest"):
            v.captured(v.EVIDENCE, record, "seed.xml", record["url"])
        with self.assertRaisesRegex(ValueError, "one numbered entry"):
            v.target(tree(numbered() * 2), "http://test/2/2025-01-01")


if __name__ == "__main__":
    unittest.main()
