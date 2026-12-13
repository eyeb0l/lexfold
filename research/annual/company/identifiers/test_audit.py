"""Negative controls, including meaningful substitutions which retain link totals."""
from copy import deepcopy
import csv
from pathlib import Path
import sys
from unittest import TestCase
from unittest.mock import patch
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit as a


class Index(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sch = a.official("7.xml",a.locator(a.CTA,a.DAY,"schedule/4"))
        cls.entries = a.linked_rows(cls.sch)
        cls.page = a.web(1,a.locator(a.CTA,a.DAY,"schedule/4"))

    def test_inclusive(self):
        self.assertEqual(len(a.empty_anchors(self.page,self.entries)),31)
        self.assertEqual(sum(len(t["links"]) for t in self.entries.values()),84)

    def test_rename_entry_only(self):
        page = deepcopy(self.page)
        row = next(r for r in page.rows if "development activities" in r["cells"])
        row["cells"][0] = "production activities"
        with self.assertRaisesRegex(ValueError,"HTML row"):
            a.empty_anchors(page,self.entries)

    def test_anchor_no_longer_empty(self):
        page = deepcopy(self.page)
        link = next(t for t in page.anchors if t["label"]=="1179FI")
        link.update(url="#p08812")
        with self.assertRaisesRegex(ValueError,"HTML words"):
            a.empty_anchors(page,self.entries)

    def test_empty_link_outside_table(self):
        page = deepcopy(self.page)
        page.anchors.append(dict(url="",label="unrelated"))
        with self.assertRaisesRegex(ValueError,"href"):
            a.empty_anchors(page,self.entries)

    def test_name_and_id_on_one_target(self):
        p = a.Page(b'<a id="s" name="s">One</a><a href="#s">Two</a>')
        self.assertEqual(p.ids["s"],1)
        self.assertEqual(p.anchors[0]["label"],"Two")

    def test_duplicate_row(self):
        node = deepcopy(self.sch)
        node.append(deepcopy(next(r for r in node.iter(a.H+"tr") if list(r.iter(a.L+"InternalLink")))))
        with self.assertRaisesRegex(ValueError,"Repeated"):
            a.linked_rows(node)

    def test_subsection_inherits_once(self):
        v = self.entries["accounting period (in Part 14A)"]["links"]
        self.assertEqual(list(a.numbered(v)),["part-14A","section-1179DY","section-1179DY-1",
                                             "section-1179FQ","section-1179FQ-1"])
        with self.assertRaisesRegex(ValueError,"Unscoped"):
            list(a.numbered(v+[("p10000","(2)")]))

    def test_subsection_cannot_open_a_row(self):
        with self.assertRaisesRegex(ValueError,"Unscoped"):
            list(a.numbered([("p08812","(1)")]))

    def test_relabel_subsection(self):
        z = a.official("6.xml",a.FA+"/enacted")
        x = a.unique(z,"p08309")
        _,_,parents = a.lookup(z)
        self.assertEqual(a.derive(x,parents),"section-1179DY-1")
        with self.assertRaisesRegex(ValueError,"Disagreement"):
            a.put_back(x,parents,"schedule-2-paragraph-1",[],"section-1179FQ-1")

    def test_reused_id(self):
        root = a.official("6.xml",a.FA+"/enacted")
        _,ids,parents = a.lookup(root)
        with self.assertRaisesRegex(ValueError,"still visible"):
            a.put_back(ids["p08812"][0],parents,"schedule-2-paragraph-1",
                       [a.lookup(root)],"section-1179FI")

    def test_swap_codes_in_source_only(self):
        page = a.web(8,a.FA+"/schedule/2/enacted")
        reg = a.linked_rows(a.unique(a.official("6.xml",a.FA+"/enacted"),a.ORIGINS[1]))
        next(x for x in page.anchors if x["label"]=="1179FI”;")["url"] = "#p08004"
        with self.assertRaisesRegex(ValueError,"Different destination"):
            a.quotations(page,reg)


class Hosts(TestCase):
    @classmethod
    def setUpClass(cls):
        with (a.DATA/"instruments.csv").open(newline="") as f:
            cls.sources = {v["id"]:v for v in csv.DictReader(f)}
        cls.roots = {key:a.archive(cls.sources[key]) for key in (a.FS,a.FS23)}

    def panel(self):
        _, entries = a.inspect(self.roots[a.FS],a.FS)
        selected = [dict(item,candidates=a.FS23,outside=1) for item in entries if item["ref"]=="p00168"]
        return a.foreign_tests(selected, list(self.sources.values()),self.roots)["readings"]

    def test_two_ways_for_false_match(self):
        one,two = self.panel()
        self.assertEqual([r["same_block"] for r in (one,two)],[1,1])
        self.assertEqual([r["same_number"] for r in (one,two)],[1,1])
        self.assertEqual([r["both"] for r in (one,two)],[1,0])
        a.panel_pair(self.roots,[one,two])

    def test_moving_valid_target(self):
        rows = self.panel()
        orig = a.official("14.xml",a.locator(a.FS23,"enacted","section/46"))
        second = a.unique(orig,"section-46-7")
        next(second.iter(a.L+"InternalLink")).set("Ref","p00169")
        with patch.object(a,"official",return_value=orig),self.assertRaisesRegex(ValueError,"exception"):
            a.panel_pair(self.roots,rows)

    def test_different_scope_in_received_text(self):
        rows = self.panel()
        roots = dict(self.roots)
        roots[a.FS] = deepcopy(roots[a.FS])
        n = next(a.unique(roots[a.FS],"section-2LA-1").iter(a.L+"Text"))
        n.text = "A different panel."
        with self.assertRaisesRegex(ValueError,"clauses"):
            a.panel_pair(roots,rows)

    def test_scope_without_resolving_other_file(self):
        raw = b'<Legislation xmlns="http://www.legislation.gov.uk/namespaces/legislation"><Primary>' \
              b'<P1 IdURI="http://example.org/id/act/1"><InternalLink Ref="x">(1)</InternalLink>' \
              b'<BlockAmendment><InternalLink Ref="y">(2)</InternalLink></BlockAmendment></P1>' \
              b'</Primary><Versions><Text id="x"/><Text id="x"/></Versions></Legislation>'
        _,rows = a.inspect(ET.fromstring(raw),"mock")
        self.assertEqual([(x["scope"],x["local"]) for x in rows],[("baseline",2),("BlockAmendment",0)])

    def test_missing_ref(self):
        root = ET.fromstring('<Legislation xmlns="http://www.legislation.gov.uk/namespaces/legislation">'
                             '<Primary><InternalLink>Missing</InternalLink></Primary></Legislation>')
        with self.assertRaisesRegex(ValueError,"Ref"):
            a.inspect(root,"mock")

    def test_wrong_fragment_after_redirect(self):
        with self.assertRaisesRegex(ValueError,"Redirect"):
            a.redirected("23.html",a.locator(a.EA,a.DAY,"section/126/7"),
                         a.locator(a.EA,a.DAY,"section/126"),"section-126-6")


class PanelRules(TestCase):
    def changed(self,name,old,new,reason):
        import panel_rules as p
        original = p.act

        def amended(folder,leaf,url):
            root = original(folder,leaf,url)
            if leaf != name+".xml":
                return root
            node = deepcopy(root)
            hits = 0
            for e in node.iter():
                for attribute in ("text","tail"):
                    term = getattr(e,attribute)
                    if term and old in term:
                        setattr(e,attribute,term.replace(old,new))
                        hits += 1
            self.assertTrue(hits)
            return node

        with patch.object(p,"act",amended), self.assertRaisesRegex(ValueError,reason):
            p.scope()

    def test_treating_power_as_complete_commencement(self):
        self.changed("authority","so far as conferring a power","other than the power","Power only")

    def test_widening_the_saving(self):
        self.changed("appointment","appointments were made before","appointments were made on or before",
                     "Check the saving")

    def test_different_panel_exception(self):
        self.changed("terms","who is not appointed","who is appointed","PRA exclusions")
