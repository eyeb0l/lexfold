"""Adverse XML, projection and comparison examples. Run --lean for proof controls."""
from copy import deepcopy
import gzip
import json
import re
import unittest

import generate
import projection as p
import verify


def xml(contents, extra="", key="toy"):
    return (f'<Legislation xmlns="{p.LEG[:-1]}" DocumentURI="http://www.legislation.gov.uk/{key}">'
            f'{extra}<Primary><Body><P1 id="a"><P2 id="b"><P3 id="c">{contents}</P3></P2>'
            f'</P1><P1 id="d"/></Body></Primary></Legislation>').encode()


def link(ref, label):
    return f'<InternalLink Ref="{ref}">{label}</InternalLink>'


def observations(content):
    return list(p.readings(p.project(xml(content), "toy")[0]))


class Events(unittest.TestCase):
    def test_run_of_three_and_nested_inline_label(self):
        groups = observations(link("a", "This <Emphasis>section</Emphasis>") +
                              "  \t\n" + link("b", "(2)") + link("c", "(b)"))
        self.assertEqual([item[1:] for item in groups], [(None, True), (True, None), (True, None)])

    def test_gaps_change_adjacency(self):
        for gap, expected in (("", True), (" \n\t", True), ("&#160;", True), ("<!---->", True),
                              (",", None), (" and ", None), ("<Emphasis/>", None), ("&#x200b;", None)):
            with self.subTest(gap=gap):
                found = observations(link("a", "section 1") + gap + link("b", "(2)"))
                self.assertEqual(found[1][1], expected)

    def test_wrapper_breaks_sibling_relation(self):
        self.assertIsNone(observations("<Text>" + link("a", "1") + "</Text><Text>" +
                                       link("b", "(2)") + "</Text>")[1][1])

    def test_disjoint_equal_and_reversed_targets(self):
        for left, right in (("a", "d"), ("b", "b"), ("b", "a")):
            self.assertIs(observations(link(left, "(5)") + link(right, "(a)"))[1][1], False)

    def test_full_phrase_only(self):
        for phrase in p.THIS:
            self.assertIs(observations(link("d", " " + phrase.upper() + "  "))[0][2], False)
        for phrase in ("that section", "this", "this paragraph (2)", "these sections", "this subparagraph"):
            self.assertIsNone(observations(link("d", phrase))[0][2])

    def test_seven_lean_constants_are_exact(self):
        code = (p.HERE / "Check.lean").read_text()
        words = [bytes.fromhex(x).decode() for x in re.findall(r"s == 0x([a-f0-9]+)", code)]
        self.assertEqual(tuple(words), p.THIS)

    def test_unrelated_ids_can_repeat_but_referenced_id_must_be_unique(self):
        old = '<Other id="repeat"/><Other id="repeat"/>'
        rows, _ = p.project(xml(link("b", "this paragraph"), old), "toy")
        self.assertEqual(rows[0].target.id, "b")
        for ref in ("repeat", "missing", ""):
            with self.assertRaisesRegex(ValueError, "targets"):
                p.project(xml(link(ref, "(1)"), old), "toy")

    def test_resolve_outside_scope_but_exclude_outside_link(self):
        extra = '<Metadata id="meta">' + link("absent", "unused") + "</Metadata>"
        rows, report = p.project(xml(link("meta", "this Part"), extra), "toy")
        self.assertEqual(report["outside_scope"], 1)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].target.id, "meta")

    def test_quoted_by_xml_parent_not_typography(self):
        content = ("“" + link("b", "this section") + "”<BlockExtract>" + link("d", "this Part") +
                   "</BlockExtract><BlockAmendment>" + link("b", "this subsection") + "</BlockAmendment>")
        self.assertEqual([r.quoted for r, _, _ in observations(content)], [False, True, True])

    def test_document_identity_and_nested_links_fail_closed(self):
        with self.assertRaisesRegex(ValueError, "wrong document"):
            p.project(xml(""), "other")
        with self.assertRaisesRegex(ValueError, "nested links"):
            observations(link("b", link("a", "(1)")))

    def test_repeated_id_in_different_documents(self):
        docs = {key: p.project(xml(link("a", "(a)"), key=key), key) for key in ("x", "y")}
        self.assertEqual(verify.tally(docs)["totals"].get("pair", 0), 0)
        self.assertEqual(generate.body(docs).count(".document "), 2)


class Annual(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.docs, cls.program, cls.report = verify.material()

    def test_records_and_archive(self):
        self.assertEqual(verify.ARCHIVE.read_bytes()[:2], b"\x1f\x8b")
        self.assertEqual(gzip.decompress(verify.ARCHIVE.read_bytes()), self.program)
        self.assertEqual(self.report, json.loads(verify.RESULT.read_bytes()))
        self.assertEqual((len(self.docs), self.report["nonempty"]), (67, 44))
        self.assertEqual(len(self.report["flags"]), 51)
        self.assertEqual(sum(n["outside_scope"] for _, n in self.docs.values()), 0)

    def test_document_ordinal_and_cross_chunk_pair(self):
        rows, info = self.docs[verify.RENT]
        snippets = list(generate.blocks({verify.RENT: (rows[1761:1763], info)}, 1))
        self.assertTrue(snippets[0][0].startswith(".document 1 "))
        self.assertEqual(len(snippets), 3)
        self.assertIn("⟨1,2,2,0,1,1,0,0,0,0,0,0,true⟩", snippets[-1][1])

    def test_example_event_numbers_and_original_label(self):
        flags = [f for f in self.report["flags"] if f["key"] == verify.RENT and f["test"] == "pair"]
        self.assertEqual(len(flags), 1)
        pair = flags[0]["links"]
        self.assertEqual([(f["index"], f["label"], f["span"], f["destination"]) for f in pair],
                         [(1762, "(5)", [454345, 454349], [9348, 9702]),
                          (1763, "(a)", [454350, 454354], [453823, 454093])])
        self.assertIsNone(self.report["example"]["original_a_id"])

    def test_new_original_id_disproves_example(self):
        original = gzip.decompress((p.ANNUAL / "evidence/ukpga-2025-26-enacted.xml.gz").read_bytes())
        index = original.index(b"<P3>", original.index(b'id="p00779"'))
        changed = original[:index] + b'<P3 id="added">' + original[index+4:]
        with self.assertRaisesRegex(ValueError, "original"):
            verify.tenancy(changed)

    def test_modified_original_audit_disagrees_without_affecting_generation(self):
        original = json.loads(gzip.decompress((p.ANNUAL / "links.json.gz").read_bytes()))
        altered = {verify.RENT: original[verify.RENT]}
        altered[verify.RENT][1762]["pair"]["nested"] = True
        before = self.docs[verify.RENT]
        with self.assertRaisesRegex(ValueError, "link 1763"):
            verify.compare({verify.RENT: before}, altered)
        self.assertEqual(generate.standalone(self.docs), self.program)

    def test_anchors_are_separately_encoded(self):
        row = deepcopy(self.docs[verify.RENT][0][1762])
        row.target.id = "alternative"
        line = generate.row_text(1, row)
        self.assertIn(generate.token(row.ref) + "," + generate.token(row.target.id), line)
        self.assertNotEqual(row.target.id, row.ref)

    def test_lean_controls_keep_the_proposed_end_state(self):
        original, mutants = verify.controls(self.docs)
        self.assertEqual(set(mutants), {"anchor", "parent", "gap"})
        for altered in mutants.values():
            self.assertNotEqual(original, altered)
            self.assertEqual(original.split("def s1")[1], altered.split("def s1")[1])

    def test_claim_and_independent_statement_require_every_count(self):
        t = self.report["totals"]
        counts = {
            "nonempty": self.report["nonempty"], "links": t["links"], "schedules": t["schedules"],
            "quoted": t["quoted"], "pairs": t["pair"], "split": t["flag_pair"],
            "selves": t["self"], "outside": t["flag_self"], "quotedPairs": t["quoted_pair"],
            "quotedSplit": t["quoted_flag_pair"], "quotedSelves": t["quoted_self"],
            "quotedOutside": t["quoted_flag_self"], "valid": "true",
        }
        expected, _ = verify.statements()
        for text in ((p.HERE / "Claim.lean").read_text(), expected.decode()):
            self.assertIn(f"(scan captures start).doc = {self.report['files']} ∧", text)
            self.assertIn("(scan captures start).counts =", text)
            fields = re.findall(r"(\w+) := (\d+|true|false)\b", text)
            self.assertCountEqual(fields, [(k, str(v)) for k, v in counts.items()])

    def test_weaker_proof_leaves_the_expected_types_intact(self):
        expected, challenge = verify.statements()
        self.assertEqual(expected.count(b"example :"), 3)
        self.assertIn(b"theorem docOnly : (scan captures start).doc = 67 :=", verify.DOC_ONLY)
        self.assertIn(b" := docOnly", challenge)
        restored = challenge.replace(b"import Weaker", b"import Certificate").replace(
            b" := docOnly", b" := Lexfold.Annual.annual")
        self.assertEqual(restored, expected)


if __name__ == "__main__":
    unittest.main()
