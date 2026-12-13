"""Checks on frozen observations and deliberately changed copies in memory."""
from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
from unittest import TestCase
from unittest.mock import Mock, patch
from xml.etree import ElementTree as ET

spec = spec_from_file_location("annual_partials", Path(__file__).with_name("check.py"))
v = module_from_spec(spec)
spec.loader.exec_module(v)


def fixture(mark="p10001", target="p10001", wrap=False):
    primary = ET.Element(v.L + "Primary")
    body = ET.SubElement(primary, v.L + "Body")
    parent = ET.SubElement(body, v.L + "P1", id="section-1")
    ET.SubElement(parent, v.L + "Text").text = "insert"
    block = ET.SubElement(parent, v.L + "BlockAmendment", PartialRefs=mark)
    owner = ET.SubElement(block, v.L + "P2para") if wrap else block
    ET.SubElement(owner, v.L + "Text", id=target).text = "or"
    root = ET.Element(v.L + "Legislation")
    root.append(primary)
    return root, block


class PartialTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = v.inputs()
        cls.report = v.rebuild()
        cls.rows = [r for d in cls.report["documents"] for r in d["rows"]]

    def html(self, name):
        return v.article(self.files[name + ".html"], v.address(name))

    def test_published_result_and_perimeter(self):
        self.assertEqual(self.report, json.loads((v.HERE / "results.json").read_bytes()))
        self.assertEqual(self.report["totals"], dict(texts=73, with_marks=31, blocks=3109, partial_marks=208))
        counts = Counter((doc["key"].split("/")[0], doc["key"].endswith("/welsh"))
                         for doc in self.report["documents"] for _ in doc["rows"])
        self.assertEqual(counts, {("ukpga", False): 116, ("asp", False): 52,
                                  ("asc", False): 20, ("asc", True): 20})
        self.assertEqual(sum(r["local_matches"] == 1 for r in self.rows), 206)
        self.assertEqual(sum(r["document_matches"] == 1 for r in self.rows), 204)

    def test_two_repeated_keys_across_four_observations(self):
        observations = Counter((r["partial"], r["document_matches"], r["local_matches"])
                               for r in self.rows if r["document_matches"] != 1)
        self.assertEqual(observations, {("p10002", 2, 1): 2, ("p10007", 0, 0): 2})
        self.assertEqual([r["source"] for r in self.rows if not r["first_child_text"]], ["section-26-2-e"])

    def test_scope_of_identifier_comparison(self):
        root, block = fixture()
        ET.SubElement(root, v.L + "Text", id="p10001")
        row, = v.inspect(root)[1]
        self.assertEqual((row["document_matches"], row["local_matches"]), (2, 1))
        ET.SubElement(block, v.L + "Text", id="p10001")
        row, = v.inspect(root)[1]
        self.assertEqual((row["document_matches"], row["local_matches"]), (3, 2))

    def test_suffix_is_not_an_exact_match(self):
        root, _ = fixture(target="p10001n1")
        row, = v.inspect(root)[1]
        self.assertEqual((row["document_matches"], row["local_matches"]), (0, 0))
        self.assertTrue(row["first_child_text"])

    def test_distinguish_first_child_from_first_descendant(self):
        root, block = fixture(wrap=True)
        row, = v.inspect(root)[1]
        self.assertEqual(row["document_matches"], 1)
        self.assertFalse(row["first_child_text"])
        block[0].tag = v.L + "Other"
        with self.assertRaisesRegex(ValueError, "wrapper"):
            v.inspect(root)

    def test_new_forms_require_review(self):
        root, block = fixture(mark="p10001 p10002")
        with self.assertRaisesRegex(ValueError, "partial group"):
            v.inspect(root)
        del block.attrib["PartialRefs"]
        with self.assertRaisesRegex(ValueError, "Unmarked"):
            v.inspect(root)

    def test_wrong_receipt_or_content(self):
        name = "asp-s26.xml"
        receipt = v.manifest("evidence")[name]
        with self.assertRaisesRegex(ValueError, "receipt"):
            v.read("evidence", receipt, name, v.address("asp-s9") + "/data.xml")
        with patch.object(Path, "read_bytes", return_value=v.gzip.compress(b"changed")):
            with self.assertRaisesRegex(ValueError, "Changed bytes"):
                v.read("evidence", receipt, name, receipt["url"])
            with self.assertRaisesRegex(ValueError, "manifest"):
                v.manifest("styles")

    def test_identity_of_counterpart(self):
        with self.assertRaisesRegex(ValueError, "counterpart"):
            v.article(self.files["asp-s8.html"], v.address("asp-s9"))
        original = ET.fromstring(self.files["asp-s8.xml"])
        changed = self.files["asp-s8.xml"].replace(b'PartialRefs="p10002"', b'PartialRefs="p10003"')
        with self.assertRaisesRegex(ValueError, "differs"):
            v.fragment(changed, v.address("asp-s8"), original, "8")

    def test_same_id_wrong_xml_words(self):
        section = ET.fromstring(self.files["asp-s26.xml"])
        section.find(f".//{v.L}Text[@id='p10012']").text = "or"
        case, = [c for c in v.CASES if c.section == "asp-s26"]
        with self.assertRaisesRegex(ValueError, "Different XML opening"):
            v.check_opening(section, case)

    def test_opening_moved_to_another_paragraph(self):
        body = self.html("asp-s9")
        paras = list(body.iter(v.H + "p"))
        parent, = [el for el in body.iter() if el.find(f"{v.H}span[@class='LegRunOnAmendment']") is not None]
        run = parent.find(f"{v.H}span[@class='LegRunOnAmendment']")
        parent.remove(run)
        paras[2].append(run)
        with self.assertRaises(ValueError):
            v.inspect_html(body, "asp-s9")

    def test_paragraph_preserved_but_punctuation_lost(self):
        body = self.html("asp-s26")
        opening = body.find(f".//{v.H}p[@id='p10012']")
        next(opening.iter(v.H + "span"))[0].tail = " and"
        with self.assertRaisesRegex(ValueError, "separate paragraph"):
            v.inspect_html(body, "asp-s26")

    def test_same_words_with_a_hyperlink(self):
        body = self.html("asp-s26")
        opening = body.find(f".//{v.H}p[@id='p10012']")
        opening[0].tag = v.H + "a"
        opening[0].set("href", "#p10012")
        with self.assertRaisesRegex(ValueError, "hyperlink"):
            v.inspect_html(body, "asp-s26")

    def test_pdf_line_requires_order_and_an_unbroken_opening(self):
        def reading(quote, last, gap=" "):
            text = Mock()
            first, next_part = Mock(), Mock()
            first.get_next.side_effect = [(0, 6), None]
            next_part.get_next.return_value = (7, 2)
            text.search.side_effect = [first, next_part]
            text.get_text_range.return_value = gap
            text.get_charbox.side_effect = [(40, 20, 45, 28), quote, last]
            return v.printed_line(text, "insert", ",", "example")

        self.assertEqual(reading((47, 20, 50, 28), (50, 20, 53, 28)), "same line")
        self.assertEqual(reading((12, 10, 15, 18), (15, 10, 18, 18), "\n"), "later line")
        with self.assertRaisesRegex(ValueError, "Indeterminate"):
            reading((30, 20, 33, 28), (33, 20, 36, 28))
        with self.assertRaisesRegex(ValueError, "splits"):
            reading((47, 20, 50, 28), (15, 10, 18, 18))
        with self.assertRaisesRegex(ValueError, "gap"):
            reading((47, 20, 50, 28), (50, 20, 53, 28), "X")

    def test_inert_extracts_and_order_of_styles(self):
        sections = v.fragments()["pages"]
        self.assertEqual(len(sections), 6)
        for name, info in sections.items():
            self.assertNotIn("href=", info["html"])
            self.assertNotIn("<script", info["html"])
            self.assertEqual(info["styles"], v.STYLES if name.startswith("asp") else v.STYLES[1:])
        files = dict(self.files)
        files["asp-s26.html"] = files["asp-s26.html"].replace(b"/styles/SPOlegislation.css", b"/styles/Other.css")
        with patch.object(v, "inputs", return_value=files):
            with self.assertRaisesRegex(ValueError, "stylesheet order"):
                v.fragments()

    def test_archived_browser_readings(self):
        runs = json.loads((v.HERE / "layout.json").read_bytes())["observed"]
        self.assertEqual([r["engine"] for r in runs], ["chrome", "firefox", "webkit"])
        expected = {case.source for case in v.CASES} | {"syntheticJoin"}
        for run in runs:
            self.assertEqual(run["pageRequests"], 0)
            self.assertEqual(set(run["sameLine"]), expected)
            for key, points in run["sameLine"].items():
                self.assertEqual(points, {w: key != "section-26-2-e" for w in ("390", "820", "1280")})
