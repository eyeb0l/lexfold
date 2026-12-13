"""Offline controls for the title screens. All writable evidence lives in temporary copies."""
from collections import Counter, defaultdict
from copy import deepcopy
from functools import partial
import gzip
from hashlib import sha256
import importlib.util
from itertools import combinations
import json
from pathlib import Path
import re
import shutil
import sys
from tempfile import TemporaryDirectory
import unicodedata
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
# Other annual studies also have verify.py. Keep their imports separate.
SPEC = importlib.util.spec_from_file_location("annual_title_audit", HERE / "verify.py")
audit = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = audit
with patch.object(sys, "path", sys.path.copy()):
    SPEC.loader.exec_module(audit)
    import register

L = audit.LEG
BORDER = "ukpga/2025/31"
RENTERS = "ukpga/2025/26"
HEALTH = "asc/2025/1"
EDUCATION = "asc/2025/2"
PROCEDURE = "asc/2025/3"


def element(node, address):
    item, = node.findall(f".//*[@id='{address}']")
    return item


def texts(root):
    return [t for part in root.find(L + "Primary") if part.tag in (L + "Body", L + "Schedules")
            for t in part.iter(L + "Text")]


def words(node):
    return " ".join(unicodedata.normalize("NFKC", "".join(node.itertext())).split())


def replace(node, before, after):
    # Change one literal at a known locus, preserving all of its inline markup.
    (child, field), = [(e, field) for e in node.iter() for field in ("text", "tail")
                       if before in (getattr(e, field) or "")]
    text = getattr(child, field)
    if text.count(before) != 1:
        raise ValueError("Ambiguous mutation")
    setattr(child, field, text.replace(before, after))


def distance(a, b):
    """Independent Levenshtein distance for checking the one-character filter."""
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        previous, row = row, [i]
        for j, y in enumerate(b, 1):
            row.append(min(previous[j] + 1, row[-1] + 1, previous[j-1] + (x != y)))
    return row[-1]


class TitleAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.base = Path(folder.name)
        for name in ("registers", "evidence", "titles/slips"):
            shutil.copytree(HERE.parent / name, cls.base / name)
        shutil.copyfile(HERE / "results.json", cls.base / "titles/results.json")
        feeds = partial(register.registers, cls.base / "registers")
        cls.feeds = feeds()
        cls.manifest = json.loads((cls.base / "evidence/manifest.json").read_bytes())
        with patch.object(audit, "HERE", cls.base / "titles"), patch.object(audit, "registers", feeds):
            cls.report = audit.check()

    def document(self, act, cy=False):
        key = act + "/enacted" + ("/welsh" if cy else "")
        path = self.base / "evidence" / self.manifest[key]["file"]
        return ET.fromstring(gzip.decompress(path.read_bytes()))

    def test_frame_endings_and_character_pairs(self):
        self.assertEqual([len(self.feeds[k]) for k in register.FRAME], [36, 15, 6, 5])
        self.assertEqual([len(self.feeds[k]) for k in register.COMPARISONS], [41, 18, 54])
        # Count endings directly in the selected elements, independently of title recovery.
        suffix = re.compile(r"(?<!\w)Act (?:\(Northern Ireland\) )?(?:1\d{3}|20\d{2})(?!\w)")
        occurrences = defaultdict(list)
        total = 0
        for key in register.FRAME:
            for entry in self.feeds[key]:
                act = entry["id"]
                doc = self.document(act)
                lines = [words(t) for t in texts(doc)]
                total += len(lines)
                reading = audit.read(doc, act)
                self.assertEqual(Counter(i for i, t in enumerate(lines, 1) for _ in suffix.finditer(t)),
                                 Counter(r.ordinal for r in reading.mentions), act)
                for r in reading.mentions:
                    self.assertIn(r.name + " " + r.year, lines[r.ordinal-1])
                    occurrences[r.year, r.name].append(r.pin())
        self.assertEqual((total, len(occurrences), sum(map(len, occurrences.values()))),
                         (62326, 686, 3758))
        pairs, near = 0, []
        for (year, a), (other, b) in combinations(sorted(occurrences), 2):
            if year == other:
                pairs += 1
                if abs(len(a) - len(b)) <= 1 and distance(a, b) == 1:
                    near.append({"year": year, "names": {n: occurrences[year, n] for n in (a, b)}})
        self.assertEqual((pairs, len(near)), (5287, 3))
        self.assertEqual(near, self.report["one_edit"])

    def test_four_section_groups_against_the_words_at_every_pin(self):
        expected = {
            ("Housing Act", "1"): {"1996": 3, "2004": 6},
            ("Education (Scotland) Act", "2"): {"1996": 2, "2025": 2},
            ("Land Reform (Scotland) Act", "10"): {"2003": 1, "2016": 2},
            ("Criminal Procedure (Scotland) Act", "210A"): {"1995": 2, "2010": 1},
        }
        groups = self.report["same_section"]
        self.assertEqual({(g["name"], g["section"]): {y: len(rr) for y, rr in g["years"].items()}
                          for g in groups}, expected)
        pins = [tuple(pin) for group in groups for year in group["years"].values() for pin in year]
        self.assertEqual((len(pins), len(set(pins))), (19, 17))
        by_act = {}
        for g in groups:
            for year, pins in g["years"].items():
                for act, unit, ordinal, block in pins:
                    if act not in by_act:
                        doc = self.document(act)
                        by_act[act] = (doc, texts(doc))
                    doc, lines = by_act[act]
                    passage = lines[ordinal - 1]
                    self.assertIn(passage, element(doc, unit).iter(L + "Text"))
                    self.assertRegex(words(passage), r"section " + g["section"] +
                                     r"(?:\(\w+\))* of the " + re.escape(g["name"]) + " " + year)
                    self.assertEqual(block, any(passage in b.iter(L + "Text") for b in element(doc, unit).iter()
                                                if b.tag in (L + "BlockAmendment", L + "BlockExtract")))

    def test_nested_title_has_two_endings_in_one_text(self):
        act = "ukpga/2025/1"
        rows = audit.read(self.document(act), act).mentions
        self.assertEqual([(r.name, r.year) for r in rows if r.ordinal == 4],
                         [("Lords Spiritual (Women) Act", "2015"),
                          ("Lords Spiritual (Women) Act 2015 (Extension) Act", "2025")])

    def test_scope_normalisation_and_section_grammar(self):
        doc = ET.fromstring(f"""
        <Legislation xmlns="{L[1:-1]}"><Primary>
          <PrimaryPrelims><Text>Prelim Act 2025</Text></PrimaryPrelims>
          <Body><Title>Heading Act 2025</Title>
            <Text>Section 7A(1)(b) of the <Emphasis>Harbours</Emphasis>　Act (Northern Ireland) 2099.</Text>
            <Text>sections 1 and 2 of the Harbours Act 1000. Local Act 2100. First Act 0999.</Text>
            <Text>Split Act</Text><Text>2025</Text><Text>Act 2025</Text>
            <BlockExtract><Text>section 3 of Housing Act 2004.</Text></BlockExtract>
          </Body><Schedules><Schedule id="schedule"><Text>Housing Act 1996</Text></Schedule></Schedules>
        </Primary></Legislation>""")
        r = audit.read(doc, "sample")
        self.assertEqual((r.texts, r.endings), (7, 5))
        self.assertEqual([(m.name, m.year, m.section, m.block) for m in r.mentions], [
            ("Harbours Act (Northern Ireland)", "2099", "7A", False),
            ("Harbours Act", "1000", "", False), ("Housing Act", "2004", "3", True),
            ("Housing Act", "1996", "", False)])
        self.assertEqual(r.mentions[-1].unit, "schedule")
        ET.SubElement(next(doc.iter(L + "Text")), L + "Text")  # Prelims remain outside.
        self.assertEqual(r.mentions, audit.read(doc, "sample").mentions)
        ET.SubElement(texts(doc)[0], L + "Text")
        with self.assertRaisesRegex(ValueError, "Nested Text"):
            audit.read(doc, "sample")

    def test_housing_subsections_collapse_to_one_section(self):
        doc = self.document(RENTERS)
        rows = [m for m in audit.read(doc, RENTERS).mentions if (m.name, m.section) == ("Housing Act", "1")]
        self.assertEqual(Counter(r.year for r in rows), {"1996": 3, "2004": 6})
        lines = texts(doc)
        self.assertEqual(sum("section 1(4) of the Housing Act 2004" in words(lines[m.ordinal-1])
                             for m in rows), 2)
        self.assertEqual({m.year for m in rows if not m.block}, {"2004"})
        self.assertEqual(audit.screens([m for m in rows if not m.block])["same_section"], [])

    def test_inline_replacements_survive_removing_blocks_and_link_attributes(self):
        act = "asp/2025/11"
        doc = self.document(act)
        original = audit.read(doc, act)
        for link in doc.iter(L + "InternalLink"):
            link.attrib.clear()
        self.assertEqual(original.mentions, audit.read(doc, act).mentions)
        rows = [m for m in original.mentions if m.name == "Education (Scotland) Act" and m.section == "2"]
        self.assertEqual([(m.ordinal, m.year, m.block) for m in rows],
                         [(n, y, False) for n in (1047, 1048) for y in ("1996", "2025")])
        self.assertEqual(audit.screens(rows)["same_section"], self.report["without_blocks"]["same_section"])

    def test_changing_only_section_or_year_separates_the_filters(self):
        old = "Criminal Procedure (Scotland) Act 2010"
        for before, after, unmatched in [("210A(10)", "210B(10)", True), ("2010", "1995", False)]:
            with self.subTest(change=after):
                doc = self.document(BORDER)
                replace(texts(doc)[810], before, after)
                rows = audit.read(doc, BORDER).mentions
                result = audit.screens(rows)
                self.assertEqual(result["same_section"], [])
                self.assertEqual(old in audit.annual_names(self.feeds, rows)["2010"]["unmatched"], unmatched)
                self.assertEqual(old[:-5] in result["different_years"], unmatched)

    def test_different_acts_can_supply_different_years(self):
        rows = [audit.Mention(act, "section-1", 1, False, "Housing Act", year, "1")
                for act, year in [("A", "1996"), ("B", "2004"), ("B", "2004")]]
        report = audit.screens(rows)
        self.assertEqual(report["different_years"]["Housing Act"]["together"], [])
        self.assertEqual(report["counts"]["multiple_year_section_act_groups"], 0)
        self.assertEqual(len(report["same_section"][0]["years"]["2004"]), 2)

    def test_register_match_is_distinct_from_an_acts_own_title(self):
        # Swap two valid names without removing either from the register.
        entries = self.feeds["ukpga/2025"]
        first, second = (r["id"] for r in entries[:2])
        rows = [r for act in (first, second) for r in audit.read(self.document(act), act).mentions]
        changed = deepcopy(self.feeds)
        a, b = changed["ukpga/2025"][:2]
        a["titles"], b["titles"] = b["titles"], a["titles"]
        result = audit.annual_names(changed, rows)
        self.assertFalse(result["2025"]["unmatched"])
        self.assertEqual(result["self_title_misses"][:2], [first, second])

    def test_single_character_boundary(self):
        for other, expected in (("Act", False), ("act", True), ("Acts", True),
                                ("Ac", True), ("Atc", False), ("ACT", False)):
            with self.subTest(other=other):
                self.assertEqual(audit.one_edit("Act", other), expected)

    def test_restoring_act_moves_one_passage_between_screens(self):
        root = self.document(EDUCATION)
        initial = audit.read(root, EDUCATION)
        replace(element(root, "section-51-3"), "Education 1996", "Education Act 1996")
        revised = audit.read(root, EDUCATION)
        self.assertEqual([m for m in initial.wider if m.name != "Education"], revised.wider)
        self.assertEqual((len(initial.wider) - len(revised.wider), revised.endings - initial.endings), (1, 1))
        self.assertEqual([(m.name, m.year, m.section) for m in revised.mentions if m.ordinal == 597],
                         [("Education Act", "1996", "579")])

    def test_three_links_to_845e_and_redirect_to_existing_provision(self):
        act = "ukpga/2025/8"
        root = self.document(act)
        rows = audit.read(root, act).finance
        self.assertEqual([r[2] for r in rows], ["section 845E of ITTIOA 2005"] * 2 +
                         ["section 845E of ITTOIA 2005"])
        self.assertEqual({r[1] for r in rows}, {"p03264"})
        link = next(e for e in element(root, "section-37").iter(L + "InternalLink")
                    if words(e) == "section 845E")
        link.set("Ref", element(root, "section-37").get("id"))
        with self.assertRaisesRegex(ValueError, "destination"):
            audit.read(root, act)

    def test_bilingual_denominators(self):
        rows = self.report["bilingual"].values()
        self.assertTrue(all(not r["unpaired"] and not r["unpaired_blocks"] for r in rows))
        self.assertEqual((sum(r["units"] for r in rows), sum(r["with_years"] for r in rows)), (475, 209))
        self.assertEqual(sum((Counter(r["blocks"]) for r in rows), Counter()),
                         {"pairs": 172, "both": 10, "english_only": 26})
        self.assertEqual([r["outside_units"] for r in rows if any(r["outside_units"])],
                         [[{"schedule-1": ["2001", "2020"]}] * 2])

    def test_equal_years_and_equal_multisets_can_hide_a_different_order(self):
        en = audit.read(self.document(HEALTH), HEALTH)
        cy = self.document(HEALTH, cy=True)
        address = "schedule-2-paragraph-4"
        block, = element(cy, address).iter(L + "BlockAmendment")
        first, second = block.iter(L + "Text")
        for i, target in enumerate((first, second)):
            if i:
                replace(first, "Services (Wales)", "Service (Wales)")
            replace(target, "Service (Wales)", "Services (Wales)")
            result = audit.bilingual(en, audit.read(cy, HEALTH))
            self.assertFalse(result["different_years"])
            if not i:
                mismatch, = result["different_titles"]
                self.assertEqual(mismatch["unit"], address)
                self.assertEqual(mismatch["english"], mismatch["welsh"][::-1])
            else:
                self.assertFalse(result["different_titles"])

    def test_unpaired_blocks_do_not_enter_the_order_comparison(self):
        en = audit.read(self.document(HEALTH), HEALTH)
        cy = self.document(HEALTH, cy=True)
        address = "schedule-2-paragraph-4"
        block, = element(cy, address).iter(L + "BlockAmendment")
        block.tag = L + "BlockExtract"
        result = audit.bilingual(en, audit.read(cy, HEALTH))
        self.assertEqual(result["unpaired_blocks"], {address: [1, 0]})
        self.assertEqual(result["blocks"]["pairs"], 94)
        self.assertFalse(result["different_titles"])

    def test_years_and_opening_are_separate_checks(self):
        en = audit.read(self.document(PROCEDURE), PROCEDURE)
        cy = self.document(PROCEDURE, cy=True)
        address = "schedule-1-paragraph-5"
        body = element(cy, address).find(L + "P1para")
        original = audit.bilingual(en, audit.read(cy, PROCEDURE))
        self.assertEqual(original["different_years"], {address: [["1980", "1994"], []]})
        self.assertEqual(original["different_openings"], {address: ["Text", "P3"]})
        blank = ET.Element(L + "Text")
        body.insert(0, blank)
        empty = audit.bilingual(en, audit.read(cy, PROCEDURE))
        self.assertFalse(empty["different_openings"])
        self.assertEqual(empty["different_years"], original["different_years"])
        blank.text = "1994 1994 1980"
        self.assertFalse(audit.bilingual(en, audit.read(cy, PROCEDURE))["different_years"])

    def test_missing_and_duplicate_provisions(self):
        en = audit.read(self.document(PROCEDURE), PROCEDURE)
        cy = self.document(PROCEDURE, cy=True)
        address = "schedule-1-paragraph-5"
        item = element(cy, address)
        parent = next(e for e in cy.iter() if item in e)
        parent.remove(item)
        result = audit.bilingual(en, audit.read(cy, PROCEDURE))
        self.assertEqual(result["unpaired"], [address])
        self.assertFalse(result["different_years"])
        parent.extend([item, deepcopy(item)])
        with self.assertRaisesRegex(ValueError, "Duplicate provision"):
            audit.read(cy, PROCEDURE)

    def test_feed_completeness_and_language_order(self):
        raw = gzip.decompress((self.base / "registers/asc-2025.atom.gz").read_bytes())
        feed = ET.fromstring(raw)
        entry = feed.find(register.ATOM + "entry")
        feed.remove(entry)
        with self.assertRaisesRegex(ValueError, "missing numbers"):
            register.parse(ET.tostring(feed), "asc/2025")
        feed.append(entry)
        span = entry.find(register.ATOM + "title/{*}div/{*}span")
        span.set("{http://www.w3.org/XML/1998/namespace}lang", "cy")
        with self.assertRaisesRegex(ValueError, "parallel title"):
            register.parse(ET.tostring(feed), "asc/2025")

    def test_capture_integrity_then_edition_identity(self):
        key = HEALTH + "/enacted/welsh"
        item = self.manifest[key].copy()
        other = ET.tostring(self.document(HEALTH))
        with TemporaryDirectory() as tmp, patch.object(audit, "HERE", Path(tmp) / "titles"):
            folder = Path(tmp) / "evidence"
            folder.mkdir()
            (folder / item["file"]).write_bytes(gzip.compress(other))
            with self.assertRaisesRegex(ValueError, "Changed bytes"):
                audit.source(key, {key: item})
            item["sha256"] = sha256(other).hexdigest()
            with self.assertRaisesRegex(ValueError, "Wrong text"):
                audit.source(key, {key: item})

    def test_slip_uri_and_altered_pdf(self):
        with TemporaryDirectory() as tmp, patch.object(audit, "HERE", Path(tmp)):
            folder = Path(tmp) / "slips"
            shutil.copytree(self.base / "titles/slips", folder)
            root = self.document(HEALTH)
            slip = root.find(".//{*}CorrectionSlip")
            slip.set("URI", self.document(PROCEDURE).find(".//{*}CorrectionSlip").get("URI"))
            with self.assertRaisesRegex(ValueError, "Wrong correction slip"):
                audit.check_slip(HEALTH + "/enacted", root)
            file = folder / "asc-1.pdf.gz"
            data = bytearray(gzip.decompress(file.read_bytes()))
            data[100] ^= 1
            file.write_bytes(gzip.compress(data))
            with self.assertRaisesRegex(ValueError, "Changed correction slip"):
                audit.check_slip(HEALTH + "/enacted", self.document(HEALTH))

    def test_changed_pin_even_with_all_counts_intact(self):
        report = deepcopy(self.report)
        report["feed_checks"]["2010"]["unmatched"]["Criminal Procedure (Scotland) Act 2010"][0][2] -= 1
        with patch.object(audit, "HERE", self.base / "titles"), patch.object(audit, "results", return_value=report):
            with self.assertRaisesRegex(ValueError, "Short title results changed"):
                audit.check()


if __name__ == "__main__":
    unittest.main()
