"""A changed destination, instruction, date or receiving text must be visible."""
from copy import deepcopy
import json
from pathlib import Path
import sys
from unittest import TestCase
from unittest.mock import patch
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare as c


class Comparison(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = json.loads(c.OUTPUT.read_bytes())
        cls.provisions = c.instructions(c.act("../evidence",c.ACT))
        cls.roots = {k:c.act("evidence",k+".xml",v) for k,v in cls.report["urls"].items()}
        cls.parts = {k:c.projection(r)[0] for k,r in cls.roots.items()}

    def test_whole(self):
        self.assertEqual(c.results(),self.report)
        self.assertEqual(len(self.parts["later"]),76)

    def test_legal_text(self):
        for n,old,new in [
                (1,"or video game","or film"),(2,"1179DJ","1179FC"),
                (3,"interim","final"),(4,"or programme","or game"),
                (5,"after","before"),(6,"1179DM","1179FF"),
                (7,"to (11)","to (12)"),(8,"production","development"),
                (9,"production activities","development activities"),
                (10,"revoked","withdrawn"),(11,"1179FF","1179DM"),
                (12,"on that day","on the day")]:
            with self.subTest(subsection=n):
                changed = dict(self.provisions)
                self.assertIn(old,changed[n])
                changed[n] = changed[n].replace(old, new, 1)
                with self.assertRaises(ValueError):
                    c.reconstruct(self.parts,changed)

    def test_omission(self):
        changed = self.provisions.copy()
        changed[13] = changed[13].replace("(8)","(7)")
        with self.assertRaisesRegex(ValueError,"Omission instruction"):
            c.omit_clause(changed)

    def test_different_saving(self):
        for n,old,new in [(14,"on or after","after"),(15,"or (b)","and (b)")]:
            with self.subTest(subsection=n):
                changed = self.provisions.copy()
                self.assertIn(old, changed[n])
                changed[n] = changed[n].replace(old,new)
                with self.assertRaisesRegex(ValueError,f"clause 27\\({n}\\)"):
                    c.bill_reading(changed)
                with self.assertRaisesRegex(ValueError,"Print and XML"):
                    c.printed(changed,False)

    def test_missing_instruction(self):
        root = deepcopy(c.act("../evidence",c.ACT))
        section = next(n for n in root.iter(c.L+"P1") if n.get("id")=="section-27")
        block = section.find(c.L+"P1para")
        block.remove(block.find(c.L+"P2"))
        with self.assertRaisesRegex(ValueError,"section structure"):
            c.instructions(root)

    def test_later_only(self):
        links = deepcopy(self.parts)
        paragraph = next(p for p in links["later"]["1179FC"].iter(c.L+"P2") if c.num(p)=="4")
        paragraph.find(".//"+c.L+"Text").text = "New condition. "
        with self.assertRaisesRegex(ValueError,"Unexpected certification rule"):
            c.reconstruct(links,self.provisions)

    def test_amendment_ambiguous(self):
        prior = c.received(self.parts["prior"]["1179FC"])
        prior["6"] += " Until the end of that period, wait."
        with self.assertRaisesRegex(ValueError,"ending"):
            c.apply(prior,self.provisions,"1179FC")

    def test_duplicate_insertion(self):
        root = deepcopy(self.roots["insert"])
        main = root.find(c.L+"Primary")
        main.append(deepcopy(next(main.iter(c.L+"Part"))))
        with self.assertRaisesRegex(ValueError,"Expected one Part"):
            c.projection(root)

    def test_unexpected_plural(self):
        root = deepcopy(self.roots["later"])
        sec = c.projection(root)[0]["1179F"]
        sec.find(".//"+c.L+"Text").text = "Production companies. "
        with self.assertRaisesRegex(ValueError,"singular or plural"):
            c.projection(root)

    def test_outside_inspected_tags(self):
        root = deepcopy(self.roots["prior"])
        sec = c.projection(root)[0]["1179FC"]
        ET.SubElement(sec,c.L+"Formula").text = "production company"
        with self.assertRaisesRegex(ValueError,"split expression"):
            c.projection(root)
        with self.assertRaisesRegex(ValueError,"outside numbered"):
            c.received(sec)

    def test_outside_numbered_subsections(self):
        sec = deepcopy(self.parts["assent"]["1179FC"])
        ET.SubElement(sec,c.L+"Text").text = "Except where ordered otherwise."
        with self.assertRaisesRegex(ValueError,"outside subsections"):
            c.received(sec)

    def test_silent_pdf_change(self):
        with patch.object(c,"source",return_value=b"changed"):
            with self.assertRaisesRegex(ValueError,"Changed PDF"):
                c.printed(self.provisions,False)

    def test_bill_status_is_separate(self):
        links = self.report["bill"]["refs"]
        for k in range(3,7):
            self.assertEqual(links[str(k)],links[str(k+5)])
        self.assertEqual(links["12"][1]["status"],"ignore")
        self.assertEqual(links["14"][0]["href"],"#sec_80")

    def test_keep_the_odd_word(self):
        parts = deepcopy(self.parts["insert"])
        for elem in parts["1179FE"].iter():
            for slot in ("text","tail"):
                value = getattr(elem,slot)
                if value:
                    setattr(elem,slot,value.replace("the programme.","the video game."))
        with self.assertRaisesRegex(ValueError,"programme reference"):
            c.neighbours(parts)

    def test_parallels_are_local(self):
        changes = self.report["applications"]["neighbours"]
        self.assertEqual(sum(x["same"] for x in changes),5)
        self.assertEqual([(x["target"],x["number"]) for x in changes if not x["matches"]],
                         [("1179FE",1)])
        self.assertFalse(any(x["target"]=="1179FC" for x in changes))

    def test_no_smoothing(self):
        parts = deepcopy(self.parts["assent"])
        s = next(p for p in parts["1179FQ"].iter(c.L+"P2") if c.num(p)=="5")
        s.find(".//"+c.L+"Text").text = "In this Part, "
        with self.assertRaisesRegex(ValueError,"Different wording"):
            c.neighbours(parts)

    def test_heading_is_not_body_text(self):
        root = deepcopy(self.roots["later"])
        before = c.projection(root)[1]
        item = next(x for x in root.iter(c.L+"Title") if c.text(x)=="Development companies")
        item.clear()
        item.text = "Production companies"
        after = c.projection(root)[1]
        self.assertEqual(before["chapters"],after["chapters"])
        self.assertEqual(after["headings"]["production companies"],2)
        self.assertNotIn("development companies",after["headings"])
