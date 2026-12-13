"""Independent census controls and mutations of private copies of the retained sources."""
from copy import deepcopy
import gzip
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent


def load(name):
    spec = importlib.util.spec_from_file_location("references_" + name, HERE / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# The CLI imports sibling modules by short names. Avoid leaking them into other studies.
o, bills = load("ordinals"), load("parliament")
with patch.dict(sys.modules, collect=load("collect"), ordinals=o, parliament=bills):
    v = load("verify")


class ListBoundaries(unittest.TestCase):
    def test_roman_boundaries(self):
        for bad in (0, -1, True, 1.5, 4000):
            with self.subTest(value=bad), self.assertRaises(ValueError):
                o.roman(bad)
        for n, text in ((4, "iv"), (28, "xxviii"), (49, "xlix"), (944, "cmxliv"), (3999, "mmmcmxcix")):
            self.assertEqual(o.roman(n), text)
            self.assertEqual(o.NUMERALS[text], n)
        for text in ("iiii", "iia", "(ii)", "IV"):
            self.assertNotIn(text, o.NUMERALS)

    def test_start_missing_label_and_off_end(self):
        node = ET.fromstring(f'''<OrderedList xmlns="{o.NS[1:-1]}" Type="roman" Start="2">
            <ListItem NumberOverride="ii"/><ListItem/><ListItem NumberOverride="x"/>
            <ListItem NumberOverride="ia"/><ListItem NumberOverride="(v)"/></OrderedList>''')
        row = o.one_list(node, "x", 1, False, "", "")
        first, missing, suffix, brackets = row["labels"]
        self.assertEqual((row["size"], first["from_one"], first["from_start"]), (5, "i", "ii"))
        self.assertEqual((first["status"], first["there"]), ("different", None))
        self.assertEqual((missing["position"], missing["status"]), (3, "absent"))
        self.assertEqual([s["status"] for s in (suffix, brackets)], ["not_numeral"] * 2)
        self.assertEqual(v.classify([row])["matches_after_removing_parentheses"], 1)

    def test_origin_direct_children_and_block_exclusions(self):
        sample = '<OrderedList Type="roman"><ListItem NumberOverride="i"/></OrderedList>'
        root = ET.fromstring(f'''<Legislation xmlns="{o.NS[1:-1]}">
           <Primary><PrimaryPrelims>{sample}</PrimaryPrelims>
             <Body><P1 id="section-2" IdURI="http://www.legislation.gov.uk/id/x/section/2">
               <OrderedList Type="roman"><ListItem>{sample}</ListItem></OrderedList>
               <OrderedList Type="Roman"><ListItem/></OrderedList>
               <BlockAmendment><P1 id="other">{sample}</P1></BlockAmendment>
               <BlockExtract>{sample}</BlockExtract>
             </P1></Body>
             <Schedules><Schedule id="schedule-1">{sample}</Schedule></Schedules>
           </Primary><Versions>{sample}</Versions></Legislation>''')
        rows = list(o.locate(root, "x"))
        self.assertEqual([r["quoted"] for r in rows], [False, False, True, True, False])
        self.assertEqual([r["size"] for r in rows], [1] * 5)
        self.assertEqual(rows[0]["labels"], [])
        self.assertEqual((rows[2]["owner"], rows[2]["anchor"]), ("x/section/2", "section-2"))
        self.assertEqual((rows[4]["owner"], rows[4]["anchor"]), ("", "schedule-1"))


class Corpus(unittest.TestCase):
    def test_full_replay_and_independent_selection(self):
        # Select by XPath and ancestors on the same trees, independently of the recursive walker.
        seen, tables = set(), []
        locate = o.locate

        def checked(root, code):
            seen.add(code)
            actual = list(locate(root, code))
            expected = []
            candidates = root.findall(".//{*}OrderedList[@Type='roman']")
            if candidates:
                parents = {c: p for p in root.iter() for c in p}
                for item in candidates:
                    ancestry = set()
                    parent = parents.get(item)
                    while parent is not None:
                        ancestry.add(parent.tag)
                        parent = parents.get(parent)
                    if not ancestry.intersection({o.NS + "Body", o.NS + "Schedules"}):
                        continue
                    quoted = bool(ancestry.intersection({o.NS + "BlockExtract", o.NS + "BlockAmendment"}))
                    if o.NS + "Tabular" in ancestry:
                        tables.append(code)
                    children = item.findall("./{*}ListItem")
                    labels = [(n, c.get("NumberOverride")) for n, c in enumerate(children, 1)
                              if "NumberOverride" in c.attrib]
                    expected.append((quoted, len(children), labels))
            self.assertEqual([(r["quoted"], r["size"], [(a["position"], a["label"]) for a in r["labels"]])
                              for r in actual], expected, code)
            return actual

        with patch.object(o, "locate", checked):
            report = v.report()
        self.assertEqual(len(seen), 61)
        self.assertEqual(len(tables), 7)
        self.assertEqual(json.dumps(report, indent=2, ensure_ascii=False) + "\n", (HERE / "results.json").read_text())
        counts = report["main"]
        self.assertEqual((counts["lists"], counts["children"], counts["labels"]), (117, 310, 242))
        self.assertEqual(counts["destinations"], {"same": 228, "different": 4, "not_numeral": 10})
        self.assertEqual((counts["wrong_lists"], counts["affected_lists"], len(report["controls"])), (1, 6, 6))
        self.assertEqual((report["quotes"]["lists"], report["quotes"]["matches"]), (13, 18))
        self.assertEqual(report["sensitivity"]["irregular"], ["a", "b", "ia", "iiia"])

    def test_two_instruments_without_roman_lists_cannot_be_interchanged(self):
        frame = json.loads((o.DATA / "analysis.json").read_text())["summary"]
        foia = next(r for r in frame if r["id"] == "ukpga/2000/36")
        other = gzip.decompress((o.DATA / "raw/uksi-2004-3391.xml.gz").read_bytes())
        self.assertFalse(ET.fromstring(other).findall(".//{*}OrderedList[@Type='roman']"))
        with self.assertRaisesRegex(ValueError, "Changed capture"):
            o.instrument(foia, other)
        foia["sha256"] = sha256(other).hexdigest()
        with self.assertRaisesRegex(ValueError, "instrument inventory"):
            o.check_frame(frame)
        with self.assertRaisesRegex(ValueError, "Wrong instrument"):
            o.instrument(foia, other)

    def test_same_instrument_wrong_day(self):
        row = json.loads((o.DATA / "analysis.json").read_text())["summary"][0]
        raw = gzip.decompress((o.DATA / "raw" / (row["id"].replace("/", "-") + ".xml.gz")).read_bytes())
        altered = raw.replace(b"/2025-01-01", b"/2025-01-02", 1)
        with self.assertRaisesRegex(ValueError, "Wrong instrument or version"):
            o.instrument(dict(row, sha256=sha256(altered).hexdigest()), altered)

    def test_exact_2010_rival_would_change_result(self):
        feeds = v.FEEDS.registers()
        feeds["ukpga/2010"][0]["titles"][0] = "Criminal Procedure (Scotland) Act 2010"
        with patch.object(v.FEEDS, "registers", return_value=feeds), self.assertRaisesRegex(ValueError, "2010 match"):
            v.title_check()


class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources = v.material()
        cls.rows = json.loads((HERE / "results.json").read_text())["lists"]

    def copy_of(self, key):
        return {**self.sources, key: deepcopy(self.sources[key])}

    def altered(self, key, address, old, new):
        src = self.copy_of(key)
        section = v.part(src[key], address)
        changes = [(n, field) for n in section.iter() for field in ("text", "tail")
                   if old in (getattr(n, field) or "")]
        self.assertEqual(len(changes), 1, (address, old))
        node, field = changes[0]
        setattr(node, field, getattr(node, field).replace(old, new))
        return src

    def test_fragment_address_even_with_new_digest(self):
        key = v.EARLY + "2026-01-05"
        receipt = json.loads((HERE / "evidence/manifest.json").read_text())[key]
        with TemporaryDirectory() as folder:
            raw = gzip.decompress((HERE / "evidence" / receipt["file"]).read_bytes())
            raw = raw.replace(b"/section/3/2026-01-05", b"/section/4/2026-01-05")
            receipt["sha256"] = sha256(raw).hexdigest()
            (Path(folder) / receipt["file"]).write_bytes(gzip.compress(raw))
            with self.assertRaisesRegex(ValueError, "Wrong locator"):
                v.read_capture(Path(folder), key, receipt)

    def test_later_year_cannot_be_silently_corrected(self):
        for date in ("2026-01-05", "2026-12-01"):
            src = self.altered(v.EARLY + date, "section-3-1A-e-ii", "Act 2010", "Act 1995")
            with self.subTest(date=date), self.assertRaisesRegex(ValueError, "Inserted subsection changed"):
                v.reference(src)

    def test_foreign_conduct_qualification_is_also_compared(self):
        src = self.altered(v.FROM_CASES[1], "section-46-2-b", "an act punishable", "an act unpunishable")
        with self.assertRaisesRegex(ValueError, "Inserted subsection changed"):
            v.reference(src)

    def test_commencement_cannot_be_assumed_from_the_next_capture(self):
        src = self.altered(v.FROM_CASES[2], "regulation-2-f", "section 46", "section 45")
        with self.assertRaisesRegex(ValueError, "Commencement of section 46"):
            v.reference(src)

    def test_scottish_insertion_and_label_are_independent(self):
        src = self.altered("asp/2010/13/section/23/enacted", "section-23-a", "xxviii", "xxvi")
        with self.assertRaisesRegex(ValueError, "Wrong incoming label"):
            v.candidate(src)
        for date in v.DATES:
            key = v.CANDIDATE + date
            src = self.copy_of(key)
            node = v.part(src[key], "section-210A-10")
            suffix = v.single(node.findall(".//{*}ListItem[@NumberOverride='iiia']"), "inserted label")
            suffix.set("NumberOverride", "iiib")
            with self.subTest(date=date), self.assertRaisesRegex(ValueError, "Scottish reference sequence"):
                v.candidate(src)

    def test_sentencing_qualification_is_separate(self):
        src = self.altered(v.CANDIDATE + "2026-01-05", "section-210A-12", "only if", "even if")
        with self.assertRaisesRegex(ValueError, "Sentence and definition"):
            v.candidate(src)

    def test_scottish_commencement_date_scope_and_multiple_days(self):
        for address, old, new in (("article-1-3", "first of those days", "last of those days"),
                                  ("article-2-2", "only comes", "never comes")):
            src = self.altered("ssi/2010/413/made", address, old, new)
            with self.subTest(address=address), self.assertRaisesRegex(ValueError, "Scottish commencement"):
                v.candidate(src)
        key = "ssi/2010/413/made"
        src = self.copy_of(key)
        row, = [r for r in src[key].findall(".//{*}tr") if v.content(r[0]) == "Section 23"]
        row[3].find(".//{*}Text").text = "For all purposes"
        with self.assertRaisesRegex(ValueError, "Scottish commencement"):
            v.candidate(src)

    def test_cma_link_between_the_instructions(self):
        key = "ukpga/2024/13/schedule/9/paragraph/10/enacted"
        for n, old, new in ((1, "section 169 ", "section 168 "), (2, "(iii)", "(i)"),
                            (3, "after that sub-paragraph", "before that sub-paragraph")):
            src = self.altered(key, "schedule-9-paragraph-10-" + str(n), old, new)
            with self.subTest(paragraph=n), self.assertRaisesRegex(ValueError, "Schedule 9 target"):
                v.enterprise(src)
        src = self.altered("ukpga/2024/13/section/139/enacted", "section-139-6", "paragraph (a)", "paragraph (b)")
        with self.assertRaisesRegex(ValueError, "Section 139 target"):
            v.enterprise(src)

    def test_cma_position_stays_while_undertakings_change(self):
        src = self.altered(v.DECISIONS + "2025-01-01", "section-169-6", "section 154A", "section 154")
        with self.assertRaisesRegex(ValueError, "CMA text at"):
            v.enterprise(src)

    def test_new_cma_paragraphs_cannot_be_swapped(self):
        key = v.DECISIONS + "2025-01-01"
        src = self.copy_of(key)
        definition = v.definitions(v.part(src[key], "section-169-6"), "“relevant decision”")
        self.assertEqual(len(definition.findall(".//{*}ListItem[@NumberOverride='iv']")), 2)
        branch = definition.find("./{*}OrderedList/{*}ListItem[@NumberOverride='a']")
        left, right = [v.single(branch.findall(f".//{{*}}ListItem[@NumberOverride='{label}']"), label)
                       for label in ("iv", "v")]
        left[:], right[:] = right[:], left[:]
        with self.assertRaisesRegex(ValueError, "Two instructions in order"):
            v.enterprise(src)

    def test_the_other_iv_has_a_different_introduction(self):
        key = v.DECISIONS + "2025-01-01"
        src = self.altered(key, "section-169-6", "in the case of the Secretary of State,",
                           "in the case of the CMA,")
        with self.assertRaisesRegex(ValueError, "Attribution of the second"):
            v.compare_minister(src, v.minister_sources())

    def test_incoming_ba_is_an_explicit_label(self):
        files = v.minister_sources()
        parent = v.part(files["para29.xml"], "schedule-10-paragraph-29-c")
        parent.find(".//{*}BlockAmendment/{*}P3/{*}Pnumber").text = "b"
        with self.assertRaisesRegex(ValueError, "Incoming"):
            v.compare_minister(self.sources, files)

    def test_separate_ba_in_revised_copy_would_change_the_finding(self):
        files = v.minister_sources()
        rule = v.part(files["section169dec.xml"], "section-169-6")
        branches = v.definitions(rule, "“relevant decision”").find(o.ORDERED)
        branches.insert(2, ET.Element(o.ITEM, NumberOverride="ba"))
        with self.assertRaisesRegex(ValueError, "outer decision labels"):
            v.compare_minister(self.sources, files)

    def test_html_alone_could_show_the_missing_label(self):
        files = v.minister_sources()
        alpha = files["section169.html"].find(".//*[@class='LegAlphaList']")
        marker = deepcopy(alpha[1])
        marker[0].text = "(ba)"
        alpha.insert(2, marker)
        with self.assertRaisesRegex(ValueError, "HTML outer labels"):
            v.compare_minister(self.sources, files)

    def test_undated_canonical_link_does_not_prove_the_requested_day(self):
        files = v.minister_sources()
        alternate = files["section169.html"].find(".//{*}link[@rel='alternate'][@type='application/xml']")
        alternate.set("href", alternate.get("href").replace("2025-01-01", "2024-12-31"))
        with self.assertRaisesRegex(ValueError, "Wrong section 169 page"):
            v.compare_minister(self.sources, files)

    def test_changed_third_wording_inside_the_nested_list(self):
        files = v.minister_sources()
        rule = v.part(files["section169dec.xml"], "section-169-6")
        item, = [n for n in rule.iter(o.NS+"Addition") if "is required to make a reference" in (n.text or "")]
        item.text = item.text.replace("section 140A", "section 140B")
        with self.assertRaisesRegex(ValueError, "revised minister passages"):
            v.compare_minister(self.sources, files)

    def test_failed_route_cannot_claim_a_retained_document(self):
        with TemporaryDirectory() as tmp:
            folder = shutil.copytree(v.MINISTER, Path(tmp) / "copies")
            path = folder / "manifest.json"
            receipts = json.loads(path.read_text())
            receipts["s169ba.xml"]["file"] = "s169ba.xml.gz"
            path.write_text(json.dumps(receipts))
            with self.assertRaisesRegex(ValueError, "Unsupported route receipt"):
                v.minister_sources(folder)

    def test_saving_for_earlier_orders(self):
        src = self.altered("uksi/2024/1226/made", "schedule-paragraph-11-1-a", "before", "after")
        with self.assertRaisesRegex(ValueError, "schedule-paragraph-11-1-a"):
            v.enterprise(src)

    def test_control_fragment_drift_and_duplicate_owner(self):
        key = "ukpga/1992/4/section/171/2025-01-01"
        src = self.copy_of(key)
        node = v.part(src[key], "section-171-1")
        node.find(".//{*}ListItem[@NumberOverride='(i)']").set("NumberOverride", "i")
        with self.assertRaisesRegex(ValueError, "control ukpga/1992/4/section/171/1"):
            v.controls(src, self.rows)
        flagged = next(r for r in self.rows if r["owner"] == "ukpga/1992/4/section/171/1"
                       and any(e["label"] == "(i)" for e in r["labels"]))
        with self.assertRaisesRegex(ValueError, "Unexpected set of controls"):
            v.controls(self.sources, self.rows + [deepcopy(flagged)])

    def test_missing_commons_observations_remain_distinct_from_zero(self):
        publications = bills.documents()
        self.assertEqual([(p["id"], p["target"]) for p in publications],
                         [(58202, None), (59863, None), (60806, 0), (62877, 0), (63460, 1), (63525, None)])
        with TemporaryDirectory() as tmp:
            folder = shutil.copytree(HERE / "parliament", Path(tmp) / "copies")
            manifest = json.loads((folder / "manifest.json").read_text())
            manifest["58202.xml"]["file"] = "58202.xml.gz"
            (folder / "manifest.json").write_text(json.dumps(manifest))
            with self.assertRaisesRegex(ValueError, "Contradictory receipt"):
                bills.documents(folder)

    def test_parliamentary_totals_cannot_mask_swapped_paragraphs(self):
        with TemporaryDirectory() as tmp:
            folder = shutil.copytree(HERE / "parliament", Path(tmp) / "copies")
            path = folder / "amendment.json.gz"
            amendment = json.loads(gzip.decompress(path.read_bytes()))
            left, right = [s for s in amendment["amendmentLines"] if "210A" in s["text"]]
            left["text"], right["text"] = right["text"], left["text"]
            raw = json.dumps(amendment).encode()
            path.write_bytes(gzip.compress(raw))
            with self.assertRaisesRegex(ValueError, "Digest mismatch"):
                bills.documents(folder)
            manifest = json.loads((folder / "manifest.json").read_text())
            manifest["amendment.json"]["sha256"] = sha256(raw).hexdigest()
            (folder / "manifest.json").write_text(json.dumps(manifest))
            self.assertEqual(bills.documents(folder), bills.documents())
            with self.assertRaisesRegex(ValueError, "Amendment, Bill or inserted wording differs"):
                v.bill_paragraphs(self.sources, folder)


if __name__ == "__main__":
    unittest.main()
