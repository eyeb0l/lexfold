"""Reconstruct the legal references, the two date controls and the link comparison offline."""

from collections import Counter
from io import BytesIO
import re
import unittest
import sys

from links import (
    ACT, CHANGES, DATE, DC, HERE, LEG, LINK, SOURCES, UKM, document, measure, number, page, paths,
    read, words,
)
from compare import targets


def node(root, anchor):
    entry, = root.iterfind(".//*[@id='" + anchor + "']")
    return entry


def texts(element):
    return [words(t) for t in element.iter(LEG + "Text")]


def section(chapter, number, date=DATE):
    path = f"ukpga/1992/{chapter}/section/{number}"
    branch, = targets(document(f"{path}/{date}"), path, date).values()
    return branch


def quoted(parent, label):
    value, = [n for b in parent.iter(LEG + "BlockAmendment")
              for n in b.iter(LEG + "P1") if number(n) == label]
    return value


def limbs(section):
    return {number(p): texts(p) for p in section.findall(LEG + "P1para/" + LEG + "P2")}


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = document(ACT + "enacted")
        cls.revised = document(ACT + DATE)
        cls.results = measure()
        cls.terms = document("uksi/2024/377/made")

    def test_notices_at_both_dates(self):
        rows = read(CHANGES / "audit.json")["target_notices"][2:4]
        self.assertEqual([n["ordinals"] for n in read(HERE / "readings.json")], [[3, 4]])
        self.assertEqual([r["provision"] for r in rows], ["Sch. 1 para. 3", "Sch. 1 para. 12"])
        date = self.original.find(".//" + UKM + "EnactmentDate").get("Date")
        self.assertEqual(date, "2015-02-12")
        path = "ukpga/1970/9/section/59A"
        editions = []
        for day in ("2025-01-01", DATE):
            doc = document(f"{path}/{day}", CHANGES / "evidence")
            s59a, = targets(doc, path, day).values()
            editions.append(texts(s59a))
            notices = [n for n in doc.iter(UKM + "UnappliedEffect") if n.get("AffectedProvisions") == "s. 59A"]
            self.assertEqual([n.get("EffectId") for n in notices], [r["id"] for r in rows])
            for item, receipt in zip(notices, rows, strict=True):
                self.assertEqual(item.get("AffectingURI"), "http://www.legislation.gov.uk/id/ukpga/2015/5")
                self.assertEqual(item.get("AffectingProvisions"), receipt["provision"])
                self.assertEqual(item.get("Type"), receipt["type"])
                self.assertEqual([e.attrib for e in item.iter(UKM + "InForce")], [
                    {"Date": date, "Qualification": "with effect in accordance with",
                     "OtherQualification": "Sch. 1 para. 35"}
                ])
        self.assertEqual(*editions)
        self.assertNotIn("Class 2", " ".join(editions[0]))

    def test_old_sections_before_omission(self):
        self.assertIn("tax year 2015-16 and subsequent tax years", words(node(self.original, "schedule-1-paragraph-35")))
        exceptions = node(self.original, "schedule-1-paragraph-36")
        self.assertEqual([words(n) for n in exceptions.iter(LINK)], ["4", "9(2)", "13", "18(2)", "27", "31"])
        for chapter, source in ((4, 3), (7, 12)):
            insertion = quoted(node(self.original, f"schedule-1-paragraph-{source}"), "11A")
            old = limbs(section(chapter, "11A", "2024-04-05"))
            self.assertEqual(list(old), ["1", "2", "3"])
            self.assertIn("Part 5A (payment of tax)", " ".join(old["1"]))
            self.assertIn("does not apply in relation to Class 2 contributions under section 11(2)", old["2"][0])
            self.assertIn("subject to any contrary provision in regulations made under Schedule 1", old["3"][0])
            for sub in ("2", "3"):
                self.assertEqual(limbs(insertion)[sub], old[sub])

    def test_omission_then_replacement(self):
        liability = document("ukpga/2023/57/section/3/enacted")
        schedule = document("ukpga/2023/57/schedule/enacted")
        for p in (1, 2):
            self.assertIn("omit subsection (2)", words(node(liability, f"section-3-{p}-a")))
            self.assertIn("omit subsection (5)", words(node(liability, f"section-3-{p}-c")))
            self.assertIn("omit section 11A", words(node(schedule, f"schedule-paragraph-4-{p}")))
        for source, anchor in [(liability, "section-3-3"), (schedule, "schedule-paragraph-4-7")]:
            self.assertIn("come into force on 6 April 2024", words(node(source, anchor)))
        self.assertIn("immediately after the coming into force of paragraph 4(1) and (2)",
                      words(node(self.terms, "regulation-1-2")))
        self.assertIn("Parts 3 and 4 have effect for the tax year 2024-25", words(node(self.terms, "regulation-1-4")))
        for regulation, chapter, segment in [(9,4,"11An1"), (10,7,"11A")]:
            ins = quoted(node(self.terms, f"regulation-{regulation}"), "11A")
            current = section(chapter, segment)
            self.assertEqual(number(current), "11A")
            self.assertEqual(limbs(ins), limbs(current))
            self.assertEqual(list(limbs(current)), ["1","2"])
            self.assertIn("Part 2 (returns)", words(current))
            self.assertIn("has the meaning it has in section 11", limbs(current)["2"][0])
            self.assertNotIn("59A", words(current))

    def test_the_reference_changed_shape(self):
        manifest = read(SOURCES / "manifest.json")
        whole = document(f"ukpga/1992/4/part/I/{DATE}")
        for day in ("2024-04-06", DATE):
            missing = manifest["ukpga/1992/4/section/11A/" + day]
            self.assertEqual((missing.get("failure"), missing.get("http")), ("HTTP 404",404))
            self.assertEqual(limbs(section(4, "11An1", day)), limbs(node(whole, "section-11An1")))
        self.assertIn("treated, for relevant purposes", words(node(whole, "section-11-5B")))
        self.assertIn("may pay a Class 2 contribution", words(node(whole, "section-11-6")))
        ni = document("ukpga/1992/7/section/11A/" + DATE)
        self.assertIn("(Northern Ireland) Act 1992", ni.find(UKM+"Metadata").findtext(DC+"title"))
        insertion = node(self.terms, "regulation-10")
        self.assertIn("Act (Northern Ireland) 1992", texts(insertion)[0])
        footnote = insertion.find(".//" + LEG + "FootnoteRef")
        self.assertIn("paragraph 4(2) of the Schedule", words(node(self.terms, footnote.get("Ref"))))

    def test_directions_with_only_a_number(self):
        self.assertIn("SSCB(NI)A 1992 is amended as follows", words(node(self.original,"schedule-1-paragraph-10")))
        self.assertIn("SSCBA 1992 is amended as follows", words(node(self.original,"schedule-1-paragraph-1")))
        ni18 = node(section(7,18,"2023-04-06"), "section-18-1-b")
        ni172 = node(section(7,172,"2023-04-06"), "section-172-11A")
        self.assertIn("subsection (8) of section 11 above", words(ni18))
        self.assertIn("11(8) or (9)", words(ni172))
        secs = [limbs(quoted(node(self.original, f"schedule-1-paragraph-{n}"), "11")) for n in (3,12)]
        self.assertEqual([q for q in secs[0] if secs[0][q] != secs[1][q]], ["11"])
        self.assertIn("concurrence of the Secretary of State", " ".join(secs[0]["11"]))
        self.assertIn("concurrence of the Department", " ".join(secs[1]["11"]))

    def test_labels_and_destinations(self):
        data = self.results
        self.assertEqual(data, read(HERE/"links.json"))
        annual = data["annual_checks"]
        self.assertEqual([annual[k] for k in ["links","unique","quoted","outside","literal","flagged"]],
                         [49,49,21,28,43,0])
        self.assertEqual(data["agreed_html_links"], 49)
        records = data["links"]
        self.assertEqual([r["ordinal"] for r in records if not r["literal"]], [5,6,21,22,45,47])
        self.assertTrue({r["anchor"] for r in records}.isdisjoint(data["duplicate_html_ids"]))
        crossed = [r for r in records if "counterpart" in r]
        self.assertEqual([r["ordinal"] for r in crossed], list(range(17,32)))
        self.assertEqual(Counter(r["origin"].split("/")[0] for r in crossed), {"12":9,"13":3,"14":1,"17":2})
        self.assertTrue(all(r["matching_words"] for r in crossed))
        self.assertEqual([r["ordinal"] for r in crossed if r["counterpart_id"]], [17,18,23,25])
        self.assertEqual([(r["origin"], r["anchor"]) for r in records[39:41]],
                         [("25/1A","p00061"), ("29/1A","p00075")])

    def test_unlinked_edition(self):
        self.assertEqual((self.results["revised_xml_links"], self.results["revised_html_fragment_links"]), (0,0))
        for paragraph in [3,12,13,14,17]:
            versions = [node(source, f"schedule-1-paragraph-{paragraph}") for source in (self.original,self.revised)]
            self.assertEqual(*["".join(words(v).split()) for v in versions])

    def test_number_check_cannot_choose_a_statute(self):
        root = document(ACT + "enacted")
        entry = list(root.iter(LINK))[22]
        self.assertEqual(entry.get("Ref"), "p00061")
        entry.set("Ref","p00075")
        changed, counts = paths(root)
        self.assertEqual(counts,self.results["annual_checks"])
        self.assertEqual(changed[22]["destination"],"12/11/2")
        self.assertEqual(sum("counterpart" in r for r in changed),14)
        entry.set("Ref","p00062")
        with self.assertRaisesRegex(ValueError,"Number mismatch"):
            paths(root)

    def test_printed_file_and_browser_record(self):
        self.assertTrue(page("printed.pdf").startswith(b"%PDF-"))
        browser = read(HERE/"clicks.json")["results"]
        self.assertEqual([b["engine"] for b in browser], ["chrome","firefox","webkit"])
        for entry in browser:
            self.assertEqual([entry[k] for k in ("enacted","december","externalRequests")],[49,0,0])
            self.assertEqual(entry["crossed"], list(range(17,32)))


def print_check():
    """Require each complete linked XML Text on its own file page with both PDF readers."""
    from pypdf import PdfReader
    from pypdfium2 import PdfDocument

    def compact(t):
        return re.sub(r"[\s\xad]", "", t)

    raw = page("printed.pdf")
    reader = PdfReader(BytesIO(raw))
    with PdfDocument(raw) as other:
        case = unittest.TestCase()
        case.assertEqual((len(reader.pages),len(other)), (32,32))
        pages = {}
        for p in range(15,24):
            pages[p] = compact(reader.pages[p-1].extract_text())
            sheet = other[p-1]
            try:
                layout = compact(sheet.get_textpage().get_text_bounded())
            finally:
                sheet.close()
            case.assertEqual(pages[p], layout)
            case.assertFalse(reader.pages[p-1].get("/Annots"))
        root = document(ACT+"enacted")
        parent = {child: tag for tag in root.iter() for child in tag}
        # File pages, counting the covers. Duplicate wording elsewhere is allowed.
        expected = [15]*3+[16]*7+[17]*6+[18]*3+[19]*6+[20]*6+[21]*8+[22]*2+[23]*8
        for link, p in zip(root.iter(LINK), expected, strict=True):
            text = parent[link]
            while text.tag != LEG+"Text":
                text = parent[text]
            case.assertIn(compact(words(text)), pages[p])
        for p, phrase in [(15, "1 SSCBA 1992 is amended as follows"),
                          (18, "10 SSCB(NI)A 1992 is amended as follows"),
                          (16, "concurrence of the Secretary of State"),
                          (19, "concurrence of the Department")]:
            case.assertIn(compact(phrase), pages[p])
    print("Printed Schedule 1 checked. 49 link contexts across file pages 15–23, agreement in both PDF readers.")


if __name__ == "__main__":
    if "--pdf" in sys.argv:
        sys.argv.remove("--pdf")
        print_check()
    unittest.main()
