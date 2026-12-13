"""Check observable text and markup in the saved files. No rule of law is inferred."""

import json
from pathlib import Path
import sys
import unittest


HERE = Path(__file__).resolve().parent
CHANGES = HERE.parents[1]
NOTICES = json.loads((CHANGES / "audit.json").read_bytes())["target_notices"]
sys.path.insert(0, str(CHANGES))
try:
    from audit import check, find
    from compare import DC, UKM, read_evidence, same_url
finally:
    sys.path.pop(0)


def document(locator, folder=HERE.parent / "evidence", version="2026-12-01"):
    key = f"{locator}/{version}"
    manifest = json.loads((folder / "manifest.json").read_bytes())
    root = read_evidence(folder, key, manifest[key])
    metadata = root.find(UKM + "Metadata")
    check(same_url(metadata.findtext(DC + "identifier", ""), key), key)
    # Newer Acts can omit dc:language. Follow compare.targets for these files.
    check(metadata.findtext(DC + "language", "en") == "en", key)
    for element in root.iter():
        element.tag = element.tag.rsplit("}", 1)[-1]
    return root


def words(element):
    return " ".join(" ".join(element.itertext()).split())


def provision(root, identifier):
    return words(find(root, identifier))


def prospective_group(root, identifier):
    return root.find(f".//P1group[@Status='Prospective']/P1[@id='{identifier}']")


def target(ordinal):
    return document(NOTICES[ordinal - 1]["locator"], CHANGES / "evidence")


class DecemberFiles(unittest.TestCase):
    def test_notices(self):
        groups = json.loads((HERE / "readings.json").read_bytes())
        self.assertEqual([n for g in groups for n in g["ordinals"]], list(range(11, 16)))
        for n in range(11, 16):
            row = NOTICES[n - 1]
            effect, = target(n).findall(f".//UnappliedEffect[@EffectId='{row['id']}']")
            self.assertEqual(effect.get("AffectedProvisions"), row["target"])
            self.assertEqual(effect.get("AffectingProvisions"), row["provision"])
            dates = [d.attrib for d in effect.findall("./InForceDates/InForce")]
            self.assertEqual(dates, row["in_force"])
            self.assertEqual(dates, [{"Applied": "false", "Prospective": "true", "Qualification": ""}])

    def test_employment(self):
        source = document("ukpga/2017/16/section/32")
        self.assertIsNotNone(prospective_group(source, "section-32"))
        self.assertIn("49B(10) and 49C(12)", provision(source, "section-32-5"))
        self.assertIn("the extended meaning given by section 43K", provision(source, "section-32-4"))
        section = target(11)
        companion, = section.findall(".//UnappliedEffect[@AffectedProvisions='s. 49C'][@AffectingProvisions='s. 32(4)']")
        self.assertNotIn(companion.get("EffectId"), {n["id"] for n in NOTICES})
        text = provision(section, "section-230-6")
        self.assertIn("47B(3) and 49B(10)", text)
        self.assertNotIn("49C(12)", text)

    def test_committee(self):
        source = document("ukpga/2003/39/section/85")
        self.assertIsNotNone(prospective_group(source, "section-85"))
        self.assertIn("Omit section 2(6) to (8)", provision(source, "section-85-1"))
        schedule = document("ukpga/2003/39/schedule/10")
        row, = [words(r) for r in schedule.iter("tr") if "Civil Procedure Act 1997" in words(r)]
        self.assertIn("Section 2(6) to (8). In Schedule 2, paragraph 3.", row)
        first = document("uksi/2005/910/article/3", version="made")
        self.assertIn("with the exception of the following repeals", provision(first, "article-3-aa"))
        self.assertIn("section 2(6) to (8) of, and paragraph 3 of Schedule 2 to, the Civil Procedure Act 1997",
                      provision(first, "article-3-aa-ix"))
        second = document("uksi/2010/2921", version="made")
        self.assertIn("with the exception of the repeal of section 2(6) to (8) of the Civil Procedure Act 1997",
                      provision(second, "article-3-c"))
        rules = document("uksi/2026/817/introduction", version="made")
        self.assertIn("after fulfilling the requirements of section 2(6)", words(rules))
        section = target(12)
        for number, text in [(6, "consult such persons"), (7, "simple and simply expressed"),
                             (8, "at least eight members")]:
            self.assertIn(text, provision(section, f"section-2-{number}"))
        self.assertEqual(len(section.findall(".//P2[@shortId='section-2-9']")), 2)

    def test_commissioners(self):
        source = document("ukpga/2012/5/schedule/3/paragraph/20")
        self.assertEqual(find(source, "schedule-3-paragraph-20").get("Status"), "Prospective")
        self.assertIn("after paragraph (a) there is inserted “and”", provision(source, "schedule-3-paragraph-20"))
        schedule = document("ukpga/2012/5/schedule/14/part/1")
        row, = [words(r) for r in schedule.iter("tr") if "Commissioners for Revenue and Customs Act 2005" in words(r)]
        self.assertIn("Section 5(1)(c) and the preceding “and”", row)
        section = target(13)
        self.assertTrue(provision(section, "section-5-1-a").endswith("section,"))
        self.assertTrue(provision(section, "section-5-1-b").endswith("section, and"))
        self.assertIn("payment and management of tax credits", provision(target(14), "section-5-1-c"))
        order = document("uksi/2019/167")
        self.assertIn("Part 1 of the 2002 Act (but not Schedule 1 or 3)", provision(order, "article-2"))
        self.assertIn("ends before 6th April 2025", provision(order, "article-3-10"))
        council_tax = document("uksi/2013/358", version="made")
        self.assertIn("15 to 18 of Schedule 3", provision(council_tax, "article-8-b"))
        self.assertIn("specified in Schedule 4 to this Order", provision(council_tax, "article-8-c"))
        for version in ("made", "2026-12-01"):
            appointment = document("uksi/2013/983/article/4", version=version)
            self.assertIn("paragraphs 22 to 26 of Schedule 3", provision(appointment, "article-4-1-b"))
            self.assertIn("that are referred to in Schedule 3", provision(appointment, "article-4-1-c"))
        for locator, number, version in (("uksi/2013/358", 4, "made"), ("uksi/2013/983", 3, "2026-12-01")):
            selected = document(f"{locator}/schedule/{number}", version=version)
            rows = [words(r) for r in selected.iter("tr")]
            self.assertIn("Jobseekers Act 1995", " ".join(rows))
            self.assertNotIn("Commissioners for Revenue and Customs Act 2005", " ".join(rows))
        for locator in ("uksi/2014/3094/article/2", "uksi/2015/33/article/2", "uksi/2025/1148"):
            cross_reference = document(locator, version="made")
            self.assertIn("provisions referred to in article 4(1)(a) to (c)", words(cross_reference))

    def test_long_lease(self):
        earlier = document("ukpga/2024/22/schedule/9/paragraph/18")
        later = document("ukpga/2025/26/section/27")
        self.assertIsNotNone(prospective_group(earlier, "schedule-9-paragraph-18"))
        self.assertIn("omit paragraph (b) and the “or” preceding it", provision(earlier, "schedule-9-paragraph-18"))
        self.assertIn("omit the definition of “long lease”", provision(later, "section-27-3-b"))
        section = target(15)
        definitions = find(section, "section-28-1").findall("./P2para/UnorderedList/ListItem")
        item, = [d for d in definitions if d.find("./Para/Text/Term[@id='term-long-lease']") is not None]
        first, second = item.findall("./OrderedList/ListItem")
        self.assertTrue(words(first).endswith("1993, or"))
        self.assertIn("shared ownership lease", words(second))
        self.assertIn("100%", words(second))
        marks = item.findall(".//Repeal")
        self.assertEqual(" ".join(words(mark) for mark in marks), words(item))
        self.assertEqual({mark.get("RetainText") for mark in marks}, {"true"})
        ref, = {mark.get("CommentaryRef") for mark in marks}
        note = words(section.find(f".//Commentary[@id='{ref}']"))
        self.assertIn("1.5.2026 for specified purposes", note)
        self.assertIn("27(3)(b)", note)
        order = document("uksi/2026/421/regulation/2", CHANGES / "controls", "made")
        self.assertIn("not social housing assured tenancies only", provision(order, "regulation-2"))
        transition = document("ukpga/2025/26/schedule/6")
        exception = provision(transition, "schedule-6-paragraph-12")
        self.assertIn("amendments made by section 27 do not apply", exception)
        self.assertIn("assured tenancy other than an assured shorthold tenancy", exception)


if __name__ == "__main__":
    unittest.main()
