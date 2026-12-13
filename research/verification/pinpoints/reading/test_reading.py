"""Controls for the dated excerpt comparison."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from xml.etree import ElementTree as ET

from compare import Body, candidate_text, compact, difference, document, graph, history, pair, ranges, timings
from dates import check_attempts, check_outcome, review, selection


def body(markup, parent="section-6"):
    return Body(ET.fromstring("<div>" + markup + "</div>"),parent)


def example(anchor="section-6-1", title="Housing Act", prefix="In the ", suffix=" 1988"):
    return dict(snippet=[prefix,title,suffix],anchor=anchor)


def tag(label):
    return '<span id="' + label + '">(1)</span>'


class VisibleWords(unittest.TestCase):
    def test_notes_cannot_supply_the_words(self):
        for name in ("LegAnnotations","LegCommentaryText","LegFootnotes","LegFootnoteRef","eniw"):
            note=f'<span class="{name}">In the Housing Act 1988</span>'
            if name=="LegCommentaryText":
                note='<div class="LegAnnotations">'+note+'</div>'
            self.assertEqual(body(note).compare(example())["match"],"absent")
            self.assertEqual(body(note+"In the Housing Act 1988").compare(example())["match"],"body")

    def test_split_text_whitespace_footnotes_and_real_brackets(self):
        text=tag("section-6-1")+'In  the Housing <span>Act</span>(<a class="LegFootnoteRef">12</a>) 1988'
        x=body(text).compare(example())
        self.assertEqual((x["match"],x["notes"]),("pin",True))
        for edited in [text.replace("LegFootnoteRef","note"), text.replace("1988","1989"),
                       text.replace("</span>(","</span> (x")]:
            self.assertEqual(body(edited).compare(example())["match"],"title")

    def test_a_parent_and_a_sibling_are_different(self):
        target="In the Housing Act 1988"
        wrong=body(tag("section-6-1")+tag("section-6-2")+target)
        self.assertEqual(wrong.compare(example())["match"],"elsewhere")
        right=body(tag("section-6-1")+tag("section-6-1-b")+target)
        self.assertEqual(right.compare(example())["match"],"pin")
        self.assertEqual(right.compare(example("section-6-4"))["match"],"body")

    def test_same_marker_twice_and_a_former_number(self):
        piece=tag("rule-19.9-1-a")+"In the Housing Act 1988"
        double=body(piece+piece,"rule-19.14").compare(example("rule-19.9-1-a"))
        self.assertEqual((double["markers"],double["within"]),(2,2))

    def test_target_offsets_can_overlap_excerpts(self):
        self.assertEqual(list(ranges("ababa",["…","aba","…"])),[(0,0,3),(2,2,5)])
        self.assertEqual(compact("A\nB C."),"ABC.")
        with self.assertRaisesRegex(ValueError,"Empty title"):
            list(ranges("ABC",["A"," ","C"]))

    def test_matching_uses_a_different_title_occurrence_each_time(self):
        a={1:dict(positions=[40,55]),2:dict(positions=[40]),3:dict(positions=[])}
        self.assertEqual(pair(a,[1,2,3]),{1:55,2:40})
        a[1]["positions"].pop()
        with self.assertRaisesRegex(ValueError,"same printed words"):
            pair(a,[1,2,3])

    def test_later_banner_must_enclose_title(self):
        before='<div class="LegBlockNotYetInForce"><p class="LegBlockNotYetInForceHeading">Prospective</p>'
        section=tag("section-6-1")+"In the Housing Act 1988"
        self.assertEqual(body(before+section+"</div>").compare(example())["warnings"],["Prospective"])
        self.assertEqual(body(before+"</div>"+section).compare(example())["warnings"],[])

    def test_dates_and_status_do_not_coalesce(self):
        both=[dict(versionEnd="2025-01-01",versionStart=None),
              dict(versionEnd="",versionStart="2025-01-02")]
        self.assertEqual(timings(both),(["2025-01-01"],["2025-01-02"]))
        self.assertEqual(timings([dict(versionEnd="2025-01-02",versionStart="2025-01-01")]),([],[]))


class Reproducing(unittest.TestCase):
    def test_identities_are_dated(self):
        base="https://www.legislation.gov.uk/ukpga/1988/50/section/1"
        url=base+"/2025-01-01"
        page=(f'<html><head><link rel="canonical" href="{base}"/>'
              f'<link rel="alternate" href="{url}/data.xml"/></head><body>'
              '<div id="viewLegSnippet"/></body></html>')
        self.assertTrue(document(page,url)[1])
        with self.assertRaisesRegex(ValueError,"Dated XML"):
            document(page,url.replace("2025","2024"))
        with self.assertRaisesRegex(ValueError,"canonical"):
            document(page.replace(base,base+"1",1),url)

    def test_retry_order(self):
        a=dict(observed="2026-12-13T10:00:01+00:00", http=502)
        b=dict(observed="2026-12-13T11:00:01+00:00", http=200)
        self.assertEqual(history(dict(b,attempts=[a,b])),"502 200")
        for attempts in [[b,b],[b,a],[a,dict(b,http=500)]]:
            with self.assertRaisesRegex(ValueError,"Retrieval order"):
                history(dict(b,attempts=attempts))

    def test_foreign_archive_member(self):
        with tempfile.TemporaryDirectory() as folder, self.assertRaisesRegex(ValueError,"outside"):
            candidate_text(dict(file="page.html.gz"),Path(folder))

    def test_tag_keeps_pair_when_a_title_disappears(self):
        edge=dict(source="A",target="B",methods={"SampleTitle":["x"]},inSample=True)
        flags={1:dict(match="absent",warnings=[])}
        src=[dict(source="A",target="B",prospective=False)]
        self.assertEqual(graph(src,set(),flags,[edge])["html"]["direct"],0)
        copy=deepcopy(edge)
        copy["methods"]["Citation"]=["y"]
        self.assertEqual(graph(src,set(),flags,[copy])["html"]["direct"],1)
        self.assertEqual(difference(src,flags,[copy])["direct"]["common"],1)


class Versions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report=review()
        cls.samples={r["outcome"]:r for r in cls.report["records"]}

    def test_all_boundaries_and_distinct_titles(self):
        self.assertEqual(self.report["provisions"],dict(dots=16,heading=15,insertion=1))
        self.assertEqual(self.report["mentions"],dict(dots=16,heading=18,insertion=1))
        urls=[r[when]["url"] for r in self.report["records"] for when in ("before","on")]
        self.assertEqual(len(set(urls)),64)

    def test_no_inference_from_404(self):
        row=deepcopy(self.samples["insertion"])
        row["on"]["insertion"]=False
        with self.assertRaisesRegex(ValueError,"missing edition"):
            check_outcome(row)

    def test_neither_dots_nor_heading_are_inferred_from_a_label(self):
        row=deepcopy(self.samples["dots"])
        row["on"].pop("repeal_notes")
        with self.assertRaisesRegex(ValueError,"repeal note"):
            check_outcome(row)
        row=deepcopy(self.samples["heading"])
        row["before"]["warnings"]=["Valid from 23/02/2025"]
        with self.assertRaisesRegex(ValueError,"heading"):
            check_outcome(row)

    def test_conflicting_bounds_do_not_disappear(self):
        row=dict(n=1,title="Example",anchor="id",past=["1999-01-01"],future=["2026-01-01"])
        with self.assertRaisesRegex(ValueError,"Ambiguous"):
            selection([row],[dict(snippet=["","Example",""],anchor="id")])

    def test_retry_for_another_date_is_not_the_same_page(self):
        first=dict(url="a",http=502,observed="2026-12-13T14:00:02+00:00")
        second=dict(url="b",http=200,observed="2026-12-13T14:03:02+00:00")
        with self.assertRaisesRegex(ValueError,"identity"):
            check_attempts(dict(second,attempts=[first,second]))


if __name__=="__main__":
    unittest.main()
