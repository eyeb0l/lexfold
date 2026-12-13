"""Check the numbered passages behind notices 5–10 offline, without deciding commencement."""

import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHANGES = HERE.parents[1]
sys.path.insert(0, str(CHANGES))
try:
    from audit import find, one, passage
    from compare import DC, LEG, UKM, read_evidence, same_url, targets
finally:
    sys.path.pop(0)

DAY = "2026-12-01"
CONTROLS = HERE.parent / "evidence"
PAIRS = CHANGES / "evidence"
WALES = CHANGES.parent / "reassessment" / "institutions" / "evidence"


class Notices(unittest.TestCase):
    def load(self, key, folder=CONTROLS, *, inspect_flags=False):
        manifest = json.loads((folder / "manifest.json").read_bytes())
        root = read_evidence(folder, key, manifest[key])
        meta = root.find(UKM + "Metadata")
        self.assertTrue(same_url(meta.findtext(DC + "identifier", ""), key), key)
        self.assertEqual(meta.findtext(DC + "language", "en"), "en")
        path, version = key.rsplit("/", 1)
        if version not in {"made", "enacted"} and not inspect_flags:
            return one(targets(root, path, version).values(), path)
        return root

    def test_six_notices(self):
        rows = json.loads((CHANGES / "audit.json").read_bytes())["target_notices"][4:10]
        self.assertEqual([row["provision"] for row in rows], [
            "s. 26(7)", "Sch. 1 para. 191(4)", "Sch. 13 para. 155(f)",
            "Sch. 17 para. 18(3)", "Sch. 10 para. 23(2)", "Sch. 10 para. 23(3)",
        ])
        self.assertEqual(rows[3]["in_force"][0]["Prospective"], "true")
        self.assertEqual(rows[3]["in_force"][1]["Date"], "2014-04-06")
        self.assertEqual(rows[3]["in_force"][1]["Qualification"], "wholly in force")
        authorities = ["section-68-1", "section-5-2", "section-212-2",
                       "section-103-3", "section-241-8", "section-241-8"]
        for ordinal, (row, authority) in enumerate(zip(rows, authorities), start=5):
            root = self.load(row["locator"] + "/" + DAY, PAIRS, inspect_flags=True)
            effect = one((n for n in root.iter(UKM + "UnappliedEffect")
                          if n.get("EffectId") == row["id"]), row["id"])
            self.assertEqual([n.attrib for n in effect.iter(UKM + "InForce")], row["in_force"])
            self.assertEqual(effect.get("RequiresApplied"), "false" if ordinal in (7, 8) else "true")
            section = effect.find(UKM + "CommencementAuthority/" + UKM + "Section")
            self.assertEqual(section.get("Ref"), authority)
            if ordinal in (8, 10):
                target = effect.find(UKM + "AffectedProvisions/" + UKM + "Section")
                self.assertEqual((target.get("Ref"), target.get("FoundRef")),
                                 ("section-93-5A", "section-93"))
            if ordinal == 8:
                self.assertIn("insertion of s. 93(5A)", effect.get("Comments"))
                self.assertIn("has not come into force yet", effect.get("Comments"))
        groups = json.loads((HERE / "readings.json").read_bytes())
        self.assertEqual([i for g in groups for i in g["ordinals"]], list(range(5, 11)))

    def test_suspension_and_repeal(self):
        target = self.load(f"ukpga/1978/30/section/16/{DAY}", PAIRS)
        self.assertIn("unless the contrary intention appears", passage(find(target, "section-16-1")))
        original = self.load("ukpga/2023/37/section/26/enacted")
        application = passage(find(original, "section-26-7"))
        self.assertIn("Section 16(1) of the Interpretation Act 1978 applies", application)
        self.assertIn("as if the provision had been repealed", application)
        self.assertIn("section 24(9)", passage(find(original, "section-26-2")))
        start = self.load("ukpga/2023/37/section/68/enacted")
        self.assertIn("section 24", passage(find(start, "section-68-4-h")))
        self.assertNotIn("section 26", passage(find(start, "section-68")))
        first = self.load("uksi/2023/989/made")
        self.assertIn("28th September 2023", passage(find(first, "regulation-2")))
        self.assertNotIn("section 26", passage(find(first, "regulation-2")))
        second = self.load("uksi/2024/586/made")
        self.assertEqual(second.find(".//" + UKM + "Made").get("Date"), "2024-04-30")
        self.assertIn("Section 50 of the Illegal Migration Act 2023 comes into force on the day after",
                      passage(find(second, "regulation-2")))
        saving = self.load("ukpga/2023/37/section/55/enacted")
        self.assertIn("effect the removal of a person", passage(find(saving, "section-55-9")))
        repeals = self.load("ukpga/2025/31/section/41/enacted")
        self.assertIn("sections 16 to 28", passage(find(repeals, "section-41-1-d")))
        self.assertIn("sections 53 to 58", passage(find(repeals, "section-41-1-f")))
        start = self.load("ukpga/2025/31/section/65/enacted")
        self.assertEqual(start.find(".//" + UKM + "EnactmentDate").get("Date"), "2025-12-02")
        self.assertIn("sections 40 to 42", passage(find(start, "section-65-3-a")))
        returned = self.load(f"ukpga/2023/37/section/26/{DAY}", inspect_flags=True)
        self.assertEqual(one(returned.iter(LEG + "P1group"), "s 26").get("Status"), "Prospective")
        self.assertRegex(passage(find(returned, "section-26")), r"^[. ]+$")

    def test_planning_geography(self):
        target = self.load(f"ukpga/1990/8/schedule/7A/paragraph/13/{DAY}", PAIRS)
        self.assertIn("land in England", passage(find(target, "schedule-7A-paragraph-13-1")))
        requirement = self.load(f"ukpga/1990/8/section/57/{DAY}")
        self.assertTrue(passage(find(requirement, "section-57-1")).endswith("development of land."))
        changes = self.load("asc/2026/7/enacted", WALES)
        self.assertIn("omit “in England”", passage(find(changes, "schedule-1-paragraph-191-4")))
        self.assertIn("insert “in England”", passage(find(changes, "schedule-1-paragraph-9-a")))
        self.assertNotIn("Schedule 1", passage(find(changes, "section-5-1")))
        self.assertIn("Schedules 1 to 5 come into force on a day appointed", passage(find(changes, "section-5-2")))
        self.assertIn("any permission, consent, agreement or approval", passage(find(changes, "schedule-5-paragraph-8")))
        self.assertIn("section 62D or 62F", passage(find(changes, "schedule-5-paragraph-13")))
        principal = self.load("asc/2026/6/enacted", WALES)
        for act in [changes, principal]:
            self.assertEqual(act.find(".//" + UKM + "EnactmentDate").get("Date"), "2026-04-27")
        self.assertIn("development of land in Wales", passage(find(principal, "section-43-1")))
        self.assertNotIn("section 43", passage(find(principal, "section-409-1")))
        self.assertIn("on a day appointed by the Welsh Ministers", passage(find(principal, "section-409-2")))

    def test_superseded_words(self):
        old = self.load("ukpga/1990/9/section/93/2023-12-25")
        new = self.load(f"ukpga/1990/9/section/93/{DAY}", PAIRS)
        previous = "or (as the case may be) the Welsh Ministers"
        self.assertIn(previous, passage(find(old, "section-93-6")))
        self.assertNotIn(previous, passage(find(new, "section-93-6")))
        substitution = find(self.load("ukpga/2023/55/section/130/enacted"), "section-130-4")
        block = one(substitution.iter(LEG + "BlockAmendment"), "replacement subsection")
        self.assertEqual(passage(block), passage(find(new, "section-93-6")))
        timing = self.load("ukpga/2023/55/section/255/enacted")
        self.assertEqual(timing.find(".//" + UKM + "EnactmentDate").get("Date"), "2023-10-26")
        self.assertIn("130 to 133 and 136 come into force at the end of the period of two months",
                      passage(find(timing, "section-255-3-a")))
        original = self.load("asc/2023/3/schedule/13/paragraph/155/enacted")
        self.assertIn(f"omit “{previous}”", passage(find(original, "schedule-13-paragraph-155-f")))
        removal = self.load("wsi/2024/1061/made")
        self.assertIn("3 November 2024", passage(find(removal, "regulation-1-2")))
        self.assertIn("Schedule 13", passage(find(removal, "regulation-2")))
        self.assertEqual("Omit paragraph 155(f).", passage(find(removal, "regulation-18")))
        revised = self.load(f"asc/2023/3/schedule/13/paragraph/155/{DAY}")
        self.assertRegex(passage(find(revised, "schedule-13-paragraph-155-f")), r"^[. ]+$")
        self.assertIn("88E", passage(find(revised, "schedule-13-paragraph-155-d-ii")))
        self.assertIn("88E", passage(find(old, "section-93-4")))
        self.assertNotIn("88E", passage(find(new, "section-93-4")))
        commencement = self.load("wsi/2024/860/made")
        self.assertIn("4 November 2024", passage(find(commencement, "article-3")))
        self.assertIn("Schedules 1 to 14", passage(find(commencement, "article-3-d")))

    def test_linked_insertions(self):
        revised = self.load(f"ukpga/1990/9/section/93/{DAY}", PAIRS)
        self.assertIn("8(5), 26C,", passage(find(revised, "section-93-4")))
        self.assertNotIn("88D(8)", passage(find(revised, "section-93-4")))
        self.assertNotIn("26C", passage(find(revised, "section-93-5")))
        numbers = ["".join(node.find(LEG + "Pnumber").itertext()) for node in revised.iter(LEG + "P2")]
        self.assertEqual(numbers[numbers.index("5"):numbers.index("6") + 1], ["5", "6"])
        later = self.load(f"ukpga/2013/24/schedule/17/paragraph/18/{DAY}")
        instruction = passage(find(later, "schedule-17-paragraph-18-3"))
        self.assertIn("In subsection (5A) after “section”", instruction)
        self.assertIn("26C or", instruction)
        earlier = self.load("ukpga/2008/29/schedule/10/paragraph/23/enacted")
        self.assertIn("after “75(7)” insert “, 88D(8)”", passage(find(earlier, "schedule-10-paragraph-23-2")))
        insertion = find(earlier, "schedule-10-paragraph-23-3")
        block = one(insertion.iter(LEG + "BlockAmendment"), "new subsection")
        self.assertEqual(one(block.iter(LEG + "P2"), "inserted text").findtext(LEG + "Pnumber"), "5A")
        self.assertEqual(passage(block).count("section"), 1)
        combined = passage(block).replace("section", "section 26C or")
        self.assertIn("No order may be made under section 26C or 88D(8) unless a draft", combined)
        self.assertIn("approved by resolution of, each House of Parliament", combined)
        enabling = self.load("ukpga/2013/24/section/103/enacted")
        self.assertEqual(enabling.find(".//" + UKM + "EnactmentDate").get("Date"), "2013-04-25")
        self.assertIn("so far as is necessary for enabling the exercise", passage(find(enabling, "section-103-1-i")))
        order = self.load("uksi/2014/416/made")
        self.assertIn("6th April 2014", passage(find(order, "article-3")))
        self.assertIn("14 to 19 of Schedule 17", passage(find(order, "article-3-e")))
        flagged = self.load(f"ukpga/2008/29/schedule/10/paragraph/23/{DAY}", inspect_flags=True)
        for node in [one(flagged.iter(LEG + "Pblock"), "cross-heading"), find(flagged, "schedule-10-paragraph-23")]:
            self.assertEqual((node.get("Match"), node.get("Status")), ("false", "Prospective"))
        start = self.load("ukpga/2008/29/section/241/enacted")
        self.assertEqual(start.find(".//" + UKM + "EnactmentDate").get("Date"), "2008-11-26")
        self.assertIn("paragraph 7 of Schedule 7", passage(find(start, "section-241-1-a")))
        self.assertIn("what is required to be done", passage(find(start, "section-241-1-a-ii")))
        self.assertIn("other provisions of this Act", passage(find(start, "section-241-8")))
        crown = self.load("ukpga/2008/29/section/226/enacted")
        self.assertIn("bind the Crown only to the extent", passage(find(crown, "section-226-3")))
        parent = self.load("ukpga/2008/29/section/196/enacted")
        self.assertIn("Schedule 10", passage(find(parent, "section-196-4")))
        power = one((n for n in find(parent, "section-196-2").iter(LEG + "P2")
                     if n.findtext(LEG + "Pnumber") == "8"), "order power")
        shown = self.load(f"ukpga/1990/9/section/88D/{DAY}")
        self.assertIn("may by order amend subsection (7)", passage(find(shown, "section-88D-8")))
        self.assertEqual(passage(power), passage(find(shown, "section-88D-8")))
        parallel = self.load(f"ukpga/2008/29/schedule/10/paragraph/13/{DAY}")
        self.assertIn("No order may be made under section 319A(9)", passage(parallel))
        first = self.load("uksi/2009/400/made")
        self.assertIn("Town and Country Planning Act 1990", passage(find(first, "article-1")))
        self.assertIn("1, 3 to 6, and 10 to 14 of Schedule 10", passage(find(first, "article-3-j")))
        second = self.load("uksi/2024/452/made")
        self.assertIn("Town and Country Planning Act 1990", passage(find(second, "regulation-1")))
        self.assertIn("1, 7, 8 and 10 to 14 of Schedule 10", passage(find(second, "regulation-2-b")))


if __name__ == "__main__":
    unittest.main()
