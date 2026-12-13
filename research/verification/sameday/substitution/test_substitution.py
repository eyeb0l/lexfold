"""Failure checks for section 260. No requests and no edits to published evidence."""
from copy import deepcopy
from datetime import date
import gzip
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest

import verify as study


class Substitution(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.docs, cls.pages, _ = study.load()
        cls.june = study.june_pair(cls.docs)
        cls.refs = study.trace_spans(cls.docs, cls.june)

    def change(self, name):
        return {**self.docs, name:deepcopy(self.docs[name])}

    def test_release_ledger(self):
        self.assertEqual(study.analyse(self.docs, self.pages), study.read(study.HERE/"results.json"))
        self.assertEqual(len(study.read(study.ARCHIVE/"manifest.json")), 34)

    def test_literal_bytes_are_independent_of_both_tree_walks(self):
        paths = [study.ARCHIVE/"after.xml.gz", study.ARCHIVE/"historical.xml.gz",
                 study.HERE.parent/"notes/evidence/s260.xml.gz",
                 study.HERE.parent/"evidence/ukpga-2003-44.xml.gz",
                 study.ROOT/"data/raw/ukpga-2003-44.xml.gz"]
        pattern = (rb"Subsection \(1\) does</Substitution></Addition><Addition [^>]*"
                   rb'CommentaryRef="key-9e9952e7cc4d19b69317b13bc1244526">  do not apply in relation')
        for path in paths:
            with self.subTest(path=path):
                self.assertEqual(len(re.findall(pattern,gzip.decompress(path.read_bytes()))),1)
        for key in ("after","historical","december"):
            raw = gzip.decompress((study.ARCHIVE/(key+".html.gz")).read_bytes())
            self.assertEqual(raw.count(b'Subsection (1) does</span><span class="LegChangeDelimiter">]'
                                       b'</span></span><span class="LegAddition"> do not apply'),1)

    def test_only_one_comparable_block_differs(self):
        self.assertEqual((54,1),(self.june["number_and_text_blocks"],self.june["different_blocks"]))
        self.assertEqual(self.june["expected"],self.june["returned"].replace("does do","does"))

    def test_shortened_instruction(self):
        d = self.change("change")
        instruction = study.at(d["change"],"section-47-4")[1][0]
        instruction.text = instruction.text.replace(" do”","”")
        with self.assertRaisesRegex(ValueError,"Instruction 4"):
            study.june_pair(d)

    def test_multiple_or_missing_occurrences(self):
        for source in ("a b b", "a c"):
            with self.assertRaisesRegex(ValueError,"old words"):
                study.substitute(source,"b","d")

    def test_punctuation_in_flanking_controls(self):
        for key in ("section-260-2-b","section-260-4-b","section-260-4A-a","section-260-6-b"):
            d = self.change("after")
            line = next(study.at(d["after"],key).iter(study.L+"Text"))
            line.text = ","
            with self.subTest(key=key), self.assertRaisesRegex(ValueError,"all differences"):
                study.june_pair(d)

    def test_same_words_shifted_into_adjacent_clause(self):
        d = self.change("after")
        parent = study.at(d["after"],"section-260-4B")[1]
        tail = parent[-1]
        parent.remove(tail)
        parent[-1][1].append(tail)
        self.assertEqual(study.text(study.at(d["after"],"section-260-4B")),
                         study.text(study.at(self.docs["after"],"section-260-4B")))
        with self.assertRaisesRegex(ValueError,"all differences"):
            study.june_pair(d)

    def test_another_untouched_paragraph_changes(self):
        d = self.change("after")
        study.sentence(d["after"],"8").text = "See also "
        with self.assertRaisesRegex(ValueError,"all differences"):
            study.june_pair(d)

    def test_words_outside_a_text_block_cannot_disappear(self):
        d = self.change("after")
        study.at(d["after"],"section-260-6")[1][0].tail = "omitted words"
        with self.assertRaisesRegex(ValueError,"outside numbered blocks"):
            study.june_pair(d)

    def test_real_words_at_the_omission(self):
        d = self.change("after")
        study.sentence(d["after"],"5").text = "remains in force"
        with self.assertRaisesRegex(ValueError,"not just dots"):
            study.june_pair(d)

    def test_omission_requires_a_link_as_well_as_dots(self):
        d = self.change("after")
        ref = next(study.at(d["after"],"section-260-5").iter(study.L+"CommentaryRef"))
        ref.set("Ref",self.refs[0])
        with self.assertRaisesRegex(ValueError,"omitted"):
            study.june_pair(d)

    def test_first_replacement_is_outside_other_block(self):
        d = self.change("before")
        line = study.sentence(d["before"],"2C")
        line[0].text = line[0].text.replace("apply","extend")
        with self.assertRaisesRegex(ValueError,"pre-change clause"):
            study.trace_spans(d,self.june)

    def test_all_unchanged_characters_but_wrong_xml_span(self):
        d = self.change("historical")
        head, tail = study.sentence(d["historical"],"2C")
        head[0].text += "  do"
        tail.text = tail.text.removeprefix("  do")
        self.assertEqual(self.june["returned"],study.text(study.sentence(d["historical"],"2C")))
        with self.assertRaisesRegex(ValueError,"boundary"):
            study.trace_spans(d,self.june)

    def test_single_space_hides_the_raw_difference(self):
        d = self.change("historical")
        tail = study.sentence(d["historical"],"2C")[-1]
        tail.text = tail.text[1:]
        self.assertEqual(self.june["returned"],study.text(study.sentence(d["historical"],"2C")))
        with self.assertRaisesRegex(ValueError,"boundary"):
            study.trace_spans(d,self.june)

    def test_surplus_word_removed_in_one_snapshot(self):
        d = self.change("repeat")
        tail = study.sentence(d["repeat"],"2C")[-1]
        tail.text = tail.text.replace(" do not"," not")
        with self.assertRaisesRegex(ValueError,"repeat"):
            study.trace_spans(d,self.june)

    def test_html_note_identity_survives_renumbering(self):
        readings = [study.html_clause(r,k,self.june,self.refs) for k,r in self.pages.items()]
        self.assertEqual([r["markers"] for r in readings],[["F10"],["F2","F3"],["F3","F4"],["F4","F5"]])

    def test_wrong_date_in_html(self):
        with self.assertRaisesRegex(ValueError,"Undated HTML"):
            study.html_clause(self.pages["before"],"after",self.june,self.refs)

    def test_dropped_delimiter(self):
        page = deepcopy(self.pages["after"])
        marker = study.at(page,"section-260-2C")
        row = next(p for p in page.iter(study.H+"p") if marker in p)
        row[1][0][-1].text = ""
        with self.assertRaisesRegex(ValueError,"HTML boundary"):
            study.html_clause(page,"after",self.june,self.refs)

    def test_marker_number_is_no_substitute_for_commentary_identity(self):
        page = deepcopy(self.pages["historical"])
        study.at(page,"reference-"+self.refs[1]).set("href","#commentary-"+self.refs[0])
        with self.assertRaisesRegex(ValueError,"note identities"):
            study.html_clause(page,"historical",self.june,self.refs)

    def test_duplicate_original_anchor(self):
        page = deepcopy(self.pages["historical"])
        page.append(deepcopy(study.at(page,"section-260-2C")))
        with self.assertRaisesRegex(ValueError,"found 2"):
            study.html_clause(page,"historical",self.june,self.refs)

    def test_returned_identifier_must_include_day(self):
        raw = gzip.decompress((study.ARCHIVE/"before.xml.gz").read_bytes())
        with self.assertRaisesRegex(ValueError,"Wrong XML"):
            study.document(raw,study.SOURCES["after"])

    def test_expired_section_or_wrong_extent(self):
        for field,value in (("RestrictExtent","S"),("RestrictEndDate",study.DATES["before"])):
            d = self.change("before")
            study.section(d["before"],study.DATES["before"]).set(field,value)
            with self.subTest(field=field), self.assertRaisesRegex(ValueError,"date or extent"):
                study.section(d["before"],study.DATES["before"])

    def test_modified_response_bytes(self):
        with TemporaryDirectory() as d:
            path = Path(d)
            row = study.read(study.ARCHIVE/"manifest.json")["change.xml"]
            (path/"manifest.json").write_text(json.dumps({"change.xml":row}))
            (path/row["file"]).write_bytes(gzip.compress(b"different"))
            with self.assertRaisesRegex(ValueError,"Digest mismatch"):
                study.saved(path,"change.xml",study.SOURCES["change"]+"/data.xml")

    def test_unreliable_version_list(self):
        d = self.change("before")
        link = next(n for n in d["before"].iter() if n.get("title") == "2009-03-28" and
                    n.get("rel") == "http://purl.org/dc/terms/hasVersion")
        link.set("title","2009-03-27")
        with self.assertRaisesRegex(ValueError,"intervening"):
            study.previous(d)

    def test_2009_loss_is_a_separate_observation(self):
        d = self.change("2009-03-28")
        study.sentence(d["2009-03-28"],"1").text = "Subject to "
        with self.assertRaisesRegex(ValueError,"Subject to"):
            study.previous(d)

    def test_prison_and_uk_departure_can_fall_on_different_dates(self):
        early, appointed = date(2022,6,27),date(2022,6,28)
        cases = [study.calendar(a,b) for a,b in [(early,early),(early,appointed),(appointed,appointed)]]
        self.assertEqual([(r["schedule_2_para_9_time"],r["new_section_261_a_time"]) for r in cases],
                         [(True,False),(False,False),(False,True)])
        self.assertEqual([c["if_saving_uses_prison_date"] for c in cases], [True,True,False])
        with self.assertRaisesRegex(ValueError,"cannot precede"):
            study.calendar(appointed,early)

    def test_location_of_event(self):
        d = self.change("start")
        block = study.at(d["start"],"schedule-2-paragraph-9")
        for n in block.iter():
            if n.text:
                n.text = n.text.replace("from the United Kingdom under","from prison under")
        with self.assertRaisesRegex(ValueError,"schedule-2-paragraph-9"):
            study.legal_checks(d)

    def test_same_absent_text_can_hide_a_failed_operation(self):
        insert_first, omit_first = study.parallel(self.docs)["operations"]
        self.assertEqual(insert_first["end_text"],omit_first["end_text"])
        self.assertTrue(all(r["target_present"] for r in insert_first["steps"]))
        self.assertEqual(omit_first["steps"][1],{"action":"insert","target_present":False})

    def test_missing_anchor_is_not_a_successful_insertion(self):
        with self.assertRaisesRegex(ValueError,"old words"):
            study.operations("244ZB,",["insert","omit"])

    def test_in_force_and_not_applied(self):
        d = self.change("after")
        effect = next(n for n in d["after"].iter(study.M+"UnappliedEffect")
                      if n.get("AffectingProvisions") == "s. 130(4)" and n.get("AffectedProvisions") == "s. 260(5)")
        effect.set("RequiresApplied","true")
        with self.assertRaisesRegex(ValueError,"two labels"):
            study.parallel(d)

    def test_pdf_normalisation_preserves_punctuation_and_order(self):
        study.printed_page("a b c. d",["abc.","d"],"example")
        for source in ("a b c d","d a b c.","abc. abc. d"):
            with self.assertRaisesRegex(ValueError,"example"):
                study.printed_page(source,["abc.","d"],"example")


if __name__ == "__main__":
    unittest.main()
