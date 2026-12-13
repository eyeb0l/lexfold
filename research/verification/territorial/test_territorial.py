"""Positive and adversarial checks for the two s 675 lists. All mutations are local to tests."""
from collections import Counter, defaultdict
from copy import deepcopy
import gzip
from itertools import permutations
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import verify as study


class Territorial(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.docs, cls.pages, _, cls.digests = study.load()
        cls.edits = study.instructions(cls.docs)
        cls.views, cls.directed, cls.result = study.history(cls.docs, cls.edits)

    def test_the_order_is_in_the_bytes(self):
        # A separate check of placement, without the list walker, XML or HTML parsing.
        paths = [study.DATA / "raw" / (study.WHOLE + ".gz"),
                 study.HERE.parent / "sameday/evidence" / (study.WHOLE + ".gz")]
        paths.extend(study.EVIDENCE / (name + ".gz") for name in (
            "next.xml", "frozen.xml", "december.xml", "frozen.html", "december.html"))
        for path in paths:
            with self.subTest(path=path):
                raw = gzip.decompress(path.read_bytes())
                start, divide = b'id="section-675-1"', b'id="section-675-2"'
                self.assertEqual((raw.count(start), raw.count(divide)), (1, 1))
                first, rest = raw.split(start)[1].split(divide)
                second = rest.split(b"</ul>" if ".html" in path.name else b"</UnorderedList>")[0]
                for phrase in (b"Article 4 of the JS(NI)O 1995;", b"Article 5 of the JS(NI)O 1995",
                               b"Article 3(2B) of the JS(NI)O 1995"):
                    self.assertEqual((first.count(phrase), second.count(phrase)), (1, 0))
                self.assertIn(b"have the same meaning as in Article 3(4) of JS(NI)O 1995;", second)
                self.assertNotIn(b"section 2 of JSA 1995", first + second)

    def test_two_archives_are_distinct_but_the_section_agrees(self):
        self.assertNotEqual(self.digests["archive"], self.digests["repeat"])
        for key in ("archive", "repeat", "next"):
            self.assertEqual(self.views[key], self.views["frozen"])

    def test_enacted_and_first_revised_have_identical_words_and_different_nesting(self):
        self.assertEqual(self.views["original"].rows, self.views["first-version"].rows)
        self.assertEqual((self.views["original"].layout, self.views["first-version"].layout),
                         ("nested", "following"))
        self.assertEqual({k: row["definition_items"] for k, row in self.result["narrow"].items()},
                         {"nested": 3, "rest": 0, "ni": 0})

    def test_links_on_the_dots_depend_on_the_request(self):
        frozen, later = self.views["frozen"], self.views["december"]
        self.assertEqual(frozen.rows, later.rows)
        self.assertEqual(frozen.marks["omit"], later.marks["bare_dots"])
        self.assertNotIn("omit", later.notes)
        labels = {k: study.html_section(pg, study.DATES[k], self.views[k])["labels"]
                  for k, pg in self.pages.items()}
        self.assertEqual([labels[k]["insert"] for k in ("frozen", "december")], ["F3", "F2"])

    def test_lost_omission_link_in_2025(self):
        doc = deepcopy(self.docs["frozen"])
        row = study.at(doc, "section-675")[1][2][1][0][0]
        row.clear()
        row.text = "..."
        with self.assertRaisesRegex(ValueError, "Unexplained dots"):
            study.extract(doc, study.DAY)

    def test_real_words_cannot_be_discarded_as_dots(self):
        doc = deepcopy(self.docs["frozen"])
        study.at(doc, "section-675")[1][2][1][0][0][0].tail = "... retained"
        with self.assertRaisesRegex(ValueError, "omission"):
            study.extract(doc, study.DAY)

    def test_same_words_outside_the_marked_span(self):
        doc = deepcopy(self.docs["frozen"])
        node = study.at(doc, "section-675")[1][2][2][0][0][0]
        node.text, node.tail = node.text[:-1], ";" + node.tail
        self.assertEqual(study.words(doc), study.words(self.docs["frozen"]))
        with self.assertRaisesRegex(ValueError, "Partial edit"):
            study.extract(doc, study.DAY)

    def test_identical_flattened_text_after_moving_list_inside_subsection(self):
        doc = deepcopy(self.docs["frozen"])
        body = study.at(doc, "section-675")[1]
        group = body[2]
        body.remove(group)
        body[1][1].append(group)
        self.assertEqual(study.words(doc), study.words(self.docs["frozen"]))
        with self.assertRaisesRegex(ValueError, "Unexpected child"):
            study.extract(doc, study.DAY)

    def test_same_inventory_but_lists_reversed(self):
        doc = deepcopy(self.docs["year"])
        body = study.at(doc, "section-675")[1]
        body[1], body[3] = body[3], body[1]
        moved, _ = study.extract(doc, study.DATES["year"])
        self.assertEqual(Counter(sum(moved.rows.values(), [])), Counter(sum(self.views["year"].rows.values(), [])))
        with self.assertRaisesRegex(ValueError, "section wording at year"):
            study.history({**self.docs, "year": doc}, self.edits)

    def test_repeated_term_identifier_is_not_a_unique_locator(self):
        doc = deepcopy(self.docs["before"])
        matches = [n for n in doc.iter(study.L + "Term") if study.words(n) == study.LABELS[0]]
        self.assertEqual(len(matches), 2)
        self.assertEqual(matches[0].get("id"), matches[1].get("id"))
        with self.assertRaisesRegex(ValueError, "got 2"):
            study.at(doc, matches[0].get("id"))
        matches[0].set("id", "different-id")
        with self.assertRaisesRegex(ValueError, "repeated Term"):
            study.history({**self.docs, "before": doc}, self.edits)

    def test_distinct_territories_and_intervals(self):
        for attr, value in (("RestrictExtent", "N.I."), ("AltVersionRefs", "version-2"),
                            ("RestrictEndDate", "2023-01-01")):
            doc = deepcopy(self.docs["frozen"])
            study.at(doc, "section-675-2").set(attr, value)
            with self.subTest(attribute=attr), self.assertRaisesRegex(ValueError, "variation"):
                study.extract(doc, study.DAY)
        doc = deepcopy(self.docs["first"])
        view, group = study.extract(doc, study.DATES["first"])
        self.assertEqual(view.stems, study.SCOPES)
        group.set("RestrictEndDate", "2017-09-27")
        with self.assertRaisesRegex(ValueError, "interval"):
            study.metadata(doc, group, study.DATES["first"], "first")

    def test_unapplied_range_can_include_a_section_without_naming_it(self):
        doc = deepcopy(self.docs["frozen"])
        _, group = study.extract(doc, study.DAY)
        effect = next(doc.iter(study.M + "UnappliedEffect"))
        effect.set("AffectedProvisions", "ss. 671-676")
        study.ET.SubElement(effect.find(study.M + "AffectedProvisions"), study.M + "SectionRange",
                            Start="section-671", End="section-676")
        with self.assertRaisesRegex(ValueError, "section range"):
            study.metadata(doc, group, study.DAY, "frozen")

    def test_changed_scope_or_misnumbered_stem(self):
        for i, changed in ((0, "2"), (1, study.SCOPES["2"])):
            doc = deepcopy(self.docs["frozen"])
            p = study.at(doc, "section-675-1")
            (p[1][0] if i else p[0]).text = changed
            with self.subTest(index=i), self.assertRaisesRegex(ValueError, "Scope|Number"):
                study.extract(doc, study.DAY)

    def test_untargeted_text_cannot_change(self):
        for identifier in ("section-675-A1-b", "section-675"):
            doc = deepcopy(self.docs["eve"])
            n = study.at(doc, identifier)[1]
            if identifier == "section-675":
                n[4][0][0][0][-1].tail += ","
            else:
                n[0][0].text += ","
            with self.subTest(identifier=identifier), self.assertRaisesRegex(ValueError, "section wording at eve"):
                study.history({**self.docs, "eve": doc}, self.edits)

    def test_wrong_subsection_in_either_instrument(self):
        for key, path, old, new in (("gb", "regulation-16-4", "675(1)", "675(2)"),
                                    ("rule", "regulation-12-3", "675(2)", "675(1)")):
            doc = deepcopy(self.docs[key])
            line = study.at(doc, path)[1][0]
            line.text = line.text.replace(old, new)
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "target"):
                study.instructions({**self.docs, key: doc})

    def test_same_label_different_rhs(self):
        doc = deepcopy(self.docs["rule"])
        q = study.at(doc, "regulation-12-3-b")[1][1]
        value = study.list_texts(q[0])[0]
        value.text = self.edits["replace"][0]
        with self.assertRaisesRegex(ValueError, "formula"):
            study.instructions({**self.docs, "rule": doc})

    def test_instruction_join_is_not_quoted_content(self):
        doc = deepcopy(self.docs["rule"])
        study.at(doc, "regulation-12-3-b")[1][2].text = " or"
        with self.assertRaisesRegex(ValueError, "insertion"):
            study.instructions({**self.docs, "rule": doc})

    def test_wrong_commentary_with_intact_display_text(self):
        doc = deepcopy(self.docs["frozen"])
        note = study.at(doc, self.result["commentary"]["insert"]["id"])
        operative = next(n for n in note.iter(study.L + "CitationSubRef") if n.get("Operative") == "true")
        operative.set("URI", operative.get("URI").removesuffix("b") + "a")
        with self.assertRaisesRegex(ValueError, "operation"):
            study.extract(doc, study.DAY)

    def test_joint_row_and_two_separate_rows_are_different_targets(self):
        before = self.views["eve"].live()
        for key, size in (("1", 2), ("2", 1)):
            self.assertEqual(len(before[key][study.affected(before[key], study.LABELS)]), size)
        for rows in (before["1"][:-2], before["1"] * 2, list(reversed(before["1"]))):
            with self.assertRaisesRegex(ValueError, "labels"):
                study.affected(rows, study.LABELS)
        self.assertEqual(study.defined("“couple” means “contribution-based jobseeker’s allowance”;"), ("couple",))

    def test_all_placements_include_the_alphabetic_example(self):
        survivors = [self.directed["2"][i] for i in (0, 3)]
        inserts = self.edits["insert"]
        actual = {tuple(rows) for _, rows in study.interleave(survivors, inserts)}
        brute = {r for r in permutations(survivors + inserts)
                 if r.index(survivors[0]) < r.index(survivors[1]) and r.index(inserts[0]) < r.index(inserts[1])}
        self.assertEqual(actual, brute)
        self.assertIn(tuple(sorted(self.directed["2"], key=study.defined)), actual)
        self.assertNotIn(tuple(self.views["frozen"].live()["2"]), actual)

    def test_only_one_match_conditional_on_the_prior_state(self):
        trials = self.result["placements"]
        self.assertEqual(sum(t["placements"] for t in trials), 37)
        self.assertEqual([(t["omission_after"], t["insertion_after"], t["matching_positions"])
                          for t in trials if t["matching_positions"]], [("1", "1", [[2, 3]])])
        self.assertEqual(self.result["without_2013_then_redirect"],
                         {"same_final_words": True, "same_prechange_words": False})

    def test_same_html_label_wrong_link_or_span(self):
        for attribute in ("href", "class"):
            page = deepcopy(self.pages["frozen"])
            row = study.at(page, "viewLegSnippet")[7][2]
            if attribute == "href":
                row[0][1].set("href", "#commentary-" + self.result["commentary"]["omit"]["id"])
            else:
                row[0][2].set("class", "LegSubstitution")
            self.assertEqual(study.words(page), study.words(self.pages["frozen"]))
            with self.subTest(attribute=attribute), self.assertRaisesRegex(ValueError, "F number|change span"):
                study.html_section(page, study.DAY, self.views["frozen"])

    def test_changes_export_and_html_must_agree(self):
        original = study.saved
        for suffix, old, new in ((".csv", b'"s. 675(2)"', b'"s. 675(1)"'),
                                 (".html", b"/section/675/2", b"/section/675/1")):
            def altered(folder, name, path):
                raw = original(folder, name, path)
                return raw.replace(old, new) if name == "ni-changes-3" + suffix else raw

            with self.subTest(suffix=suffix), patch.object(study, "saved", altered):
                with self.assertRaisesRegex(ValueError, "Changes"):
                    study.changes("ni", self.result["commentary"])

    def test_duplicate_export_page_with_valid_count(self):
        original = study.saved

        def repeated(folder, name, path):
            if name == "gb-changes-4.csv":
                return original(folder, "gb-changes-3.csv", path.replace("&page=4", "&page=3"))
            return original(folder, name, path)

        with patch.object(study, "saved", repeated), self.assertRaisesRegex(ValueError, "duplicate"):
            study.changes("gb", self.result["commentary"])

    def test_digest_mismatch_and_wrong_version(self):
        name = "before.xml"
        record = study.read(study.EVIDENCE / "manifest.json")[name]
        with TemporaryDirectory() as folder:
            path = Path(folder)
            (path / "manifest.json").write_text(json.dumps({name: record}))
            (path / record["file"]).write_bytes(gzip.compress(b"<other/>"))
            with self.assertRaisesRegex(ValueError, "Digest"):
                study.saved(path, name, record["url"].removeprefix(study.PUBLIC))
        with self.assertRaisesRegex(ValueError, "Wrong XML"):
            study.document(study.ET.tostring(self.docs["first"]), study.SEC + "/" + study.DAY)

    def test_projection_does_not_modify_the_capture(self):
        source = self.docs["frozen"]
        raw = study.ET.tostring(source)
        draft = study.projection(source, self.directed)
        self.assertEqual(raw, study.ET.tostring(source))
        self.assertEqual(study.extract(draft, study.DAY)[0].live(), self.directed)
        altered = deepcopy(self.directed)
        altered["1"][-1] = altered["2"][-1]
        with self.assertRaisesRegex(ValueError, "control item"):
            study.projection(source, altered)

    def test_identical_wording_different_pins_when_lists_are_nested(self):
        # A structural control only. No proposed correction of the words and no change of order.
        base = self.docs["frozen"]
        nested = deepcopy(base)
        body = study.at(nested, "section-675")[1]
        for i in (4, 2):
            entry = body[i]
            body.remove(entry)
            body[i - 1][1].append(entry)
        self.assertEqual(study.words(base), study.words(nested))
        definitions = study.definition_extractor()

        def scan(tree, directory):
            raw = study.ET.tostring(tree, encoding="utf-8")
            path = directory / "raw" / (study.WHOLE + ".gz")
            path.write_bytes(gzip.compress(raw, mtime=0))
            registry = defaultdict(lambda: defaultdict(list))
            row = {"id": study.ACT, "title": study.TITLE, "sha256": study.sha256(raw).hexdigest(),
                   "source": "Section-only test fixture"}
            with patch.object(definitions, "DATA", directory):
                definitions.scan(row, registry)
            return Counter((term, text, pin) for term, variants in registry.items()
                           for text, hits in variants.items() for _, pin, _ in hits)

        with TemporaryDirectory() as folder:
            directory = Path(folder)
            (directory / "raw").mkdir()
            sibling_hits, nested_hits = scan(base, directory), scan(nested, directory)
        prefix = study.PUBLIC + study.SEC + "/"
        self.assertEqual(sibling_hits.total(), 4)
        self.assertEqual({pin for _, _, pin in sibling_hits}, {prefix + study.DAY})
        expected = Counter((term, text, prefix + ("2/" if "Article 2(2)" in text else "1/") + study.DAY)
                           for term, text, _ in sibling_hits.elements())
        self.assertEqual(nested_hits, expected)

    def test_print_punctuation_order_and_multiplicity(self):
        pieces = study.print_passages(self.edits)["rule"]
        paper = "\n".join(pieces)
        study.printed(paper.replace("allowance", "allow ance"), pieces, "test")
        for bad in (paper.replace("675(2)", "675(1)"), paper.replace("; and", ", and"),
                    paper + pieces[1], "\n".join(reversed(pieces))):
            with self.assertRaisesRegex(ValueError, "test"):
                study.printed(bad, pieces, "test")


if __name__ == "__main__":
    unittest.main()
