"""A literal scanner independent of the production expression and bounded parser tests."""
from collections import Counter, defaultdict
from copy import deepcopy
import json
import lzma
from pathlib import Path
import unittest
from unittest.mock import patch

import capture
import masks
import paper
import screen
import verify as audit

HERE = Path(__file__).resolve().parent
FIXED = {
    "overrule": ("overrule", "overrules", "overruled", "overruling"),
    "disapprove": ("disapprove", "disapproves", "disapproved", "disapproving"),
    "wrong": ("wrongly decided",),
    "follow": ("should no longer be followed", "should not be followed"),
}
DEPART = ("depart", "departs", "departed", "departing")
WORDS = {w for values in FIXED.values() for phrase in values for w in phrase.split()} | set(DEPART) | {"from"}


def word(c):
    return c.isalnum() or c == "_"


def independent(text):
    """Try literal alternatives left to right. Test up to four positions for 'from'."""
    result = []
    text = text.lower()
    used = 0
    for start, char in enumerate(text):
        if start < used or char not in "odws" or (start and word(text[start - 1])):
            continue
        for family, phrases in FIXED.items():
            for phrase in phrases:
                end = start + len(phrase)
                if text.startswith(phrase,start) and (end == len(text) or not word(text[end])):
                    result.append((family,phrase))
                    used = end
        for verb in DEPART:
            if not text.startswith(verb + " ", start):
                continue
            pos = start + len(verb) + 1
            last = None
            for _ in range(4):
                if text.startswith("from",pos) and (pos+4 == len(text) or not word(text[pos+4])):
                    last = pos + 4
                boundary = pos
                while pos < len(text) and (word(text[pos]) or text[pos] in "'’-"):
                    pos += 1
                if boundary == pos or pos == len(text) or text[pos] != " ":
                    break
                pos += 1
            if last is not None:
                used = last
                result.append(("depart",text[start:last]))
    return result


def expressed(row):
    """Independently reduce the intervening words in the observed expressions."""
    return [(m["family"], " ".join(w if w in WORDS else "x" for w in m["expression"].split()))
            for m in row["matches"]]


def compact_index(html,pdf):
    """Stand-in strings for isolated metadata mutations. The full archive is tested separately."""
    result = {}
    for row in [*html["pages"], *(p["reading"] for p in pdf["documents"].values())]:
        result[row["sha256"]] = ". ".join(value for _,value in expressed(row)) or "x"
    return result


def sample_html():
    return b"""<html><nav>Overrules</nav><article>
      <p id="case-id">UKSC/2022/0001</p><p id="neutral-citation-number">[2025] UKSC 1</p>
      <p id="judgment-date">8 January 2025</p><p>Overruled</p>
      <h3 id="judgment-details">Judgment details</h3>
      <h4>Should not be followed?</h4><p>Wrongly</p><p>decided</p>
      <script>overruled</script><blockquote>Depart from</blockquote>
      <p>The word is over<em>ruled</em>.</p></article><footer>Disapproved</footer></html>"""


class LanguageTests(unittest.TestCase):
    def test_independent_scan_of_all_html_and_pdf_versions(self):
        archive = json.loads(lzma.decompress((HERE / "masks.json.xz").read_bytes()))
        records = json.loads((HERE / "readings.json").read_bytes())["pages"]
        books = json.loads((HERE / "papers.json").read_bytes())["documents"]
        self.assertEqual((len(records),len(books),len(archive)),(166,133,270))
        observed = {digest: independent(text) for digest,text in archive.items()}
        expected = defaultdict(list)
        for record in [*records, *(b["reading"] for b in books.values())]:
            expected[record["sha256"]].append(expressed(record))
        self.assertEqual(observed.keys(),expected.keys())
        for digest,versions in expected.items():
            for signature in versions:
                self.assertEqual(observed[digest],signature,digest)

    def test_fixed_forms_boundaries_and_exclusions(self):
        self.assertEqual(set(masks.VOCAB), WORDS)
        for family, forms in FIXED.items():
            for form in forms:
                with self.subTest(form=form):
                    sample = "“" + form.upper() + "?”"
                    self.assertEqual(independent(sample),[(family,form)])
                    self.assertEqual(masks.sequence(sample),[(family,form)])
                    for near in ("x"+form, form+"s", form+"_2"):
                        if near not in forms:
                            self.assertEqual(masks.sequence(near),[],near)
        for miss in ("overrulement", "disapproval", "was wrong", "should not try to follow",
                     "ought not to be followed", "should no longer be applied", "wrongly, decided"):
            self.assertEqual(masks.sequence(miss),[],miss)
            self.assertEqual(independent(miss),[],miss)

    def test_departure_window_punctuation_and_greed(self):
        for verb in DEPART:
            for count in range(5):
                text = " ".join([verb,*["very"]*count,"from"])
                expected = [("depart",text)] if count<=3 else []
                self.assertEqual(masks.sequence(text),expected)
                self.assertEqual(independent(text),expected)
        for text in ("depart a-b from", "departs O’Brien from", "departed one two x_2 from",
                     "depart from one from", "depart wrongly decided from"):
            self.assertEqual(independent(text),[("depart", text.lower())])
            self.assertEqual(masks.sequence(text),independent(text))
            masks.safe(text)
        for text in ("depart, from", "departure from", "depart a / b from", "depart fromage"):
            self.assertEqual(masks.sequence(text),[])
            self.assertEqual(independent(text),[])

    def test_mask_preserves_order_but_not_speaker_identity(self):
        a = screen.norm("Counsel said OVER\u00adRULED.\tDepart  further\nfrom")
        b = screen.norm("Judge said overruled. Depart wholly from")
        self.assertEqual(masks.safe(a),masks.safe(b))
        self.assertNotEqual(masks.sequence(a),masks.sequence(b))
        self.assertEqual(masks.sequence(masks.mask(a)),
                         [("overrule","overruled"),("depart","depart x from")])
        self.assertEqual(screen.norm("wrongly\u00a0decided"),"wrongly decided")

    def test_html_scope_inline_words_and_first_block_of_a_split_expression(self):
        row, blocks = screen.projection(sample_html())
        self.assertEqual((row["case"],row["citation"],row["handed"]),
                         ("UKSC/2022/0001","[2025] UKSC 1","2025-01-08"))
        self.assertEqual(blocks, ["Should not be followed?","Wrongly","decided","Depart from",
                                  "The word is overruled."])
        self.assertEqual([(m["block"],m["family"]) for m in row["matches"]],
                         [(1,"follow"),(2,"wrong"),(4,"depart"),(5,"overrule")])
        for m in row["matches"]:
            self.assertEqual(m["sha256"],screen.digest(blocks[m["block"]-1]))
            self.assertEqual(" ".join(blocks)[m["start"]:m["start"]+len(m["expression"])].lower(),
                             m["expression"])
        with self.assertRaises(ValueError):
            screen.projection(sample_html().replace(b"judgment-details",b"summary"))

    def test_pdf_page_with_start_and_cover_only_citation(self):
        pages = ["[2025] UKSC 7", "wrongly", "decided [2024] UKSC 6", "disapproves"]
        with patch.object(paper, "pdf_text", return_value=pages):
            result = paper.scan("unused")
        self.assertEqual(result["citations"], ["[2025] UKSC 7"])
        self.assertEqual(result["matches"],[
            {"family":"wrong","expression":"wrongly decided","page":2},
            {"family":"disapprove","expression":"disapproves","page":4}])

    def test_sitemap_includes_suffix_and_separates_exclusion(self):
        base = "https://supremecourt.uk/cases/judgments/"
        def xml(*slugs):
            return ("<urlset>" + "".join("<url><loc>"+base+x+"</loc></url>" for x in slugs) +
                    "</urlset>").encode()
        result = capture.listing(xml("uksc-2022-0001", "uksc-2023-0002-a","mock-case-id2"))
        self.assertEqual(result,(["uksc-2022-0001","uksc-2023-0002-a"],[base+"mock-case-id2"]))
        with self.assertRaises(ValueError):
            capture.listing(xml("uksc-2022-0001","uksc-2022-0001"))


class ReceiptControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = audit.read("readings.json")
        cls.pdf = audit.read("papers.json")
        cls.index = compact_index(cls.html,cls.pdf)
        cls.original = audit.groups(cls.html,cls.pdf,cls.index)

    def test_grouping_by_neutral_citation_and_cutoff(self):
        self.assertEqual(len(self.original),133)
        late = [v for v in self.original.values() if v["handed"]>"2026-12-01"]
        self.assertEqual([(v["citation"],v["handed"]) for v in late],
                         [(f"[2026] UKSC {n}","2026-12-02") for n in (39,40,41)])
        self.assertEqual(sum(len(v["html"]) for v in late),5)
        self.assertEqual({k for k,v in self.original.items() if v["variant"]},
                         {"2025-17","2025-29","2026-32","2026-39"})
        self.assertEqual(Counter(len(r["html"]) for r in self.original.values()
                                 if r["handed"]<="2026-12-01"),Counter({1:107,2:18,3:4,6:1}))
        self.assertTrue(any("uksc-2023-" in link for link in self.original["2025-12"]["html"]))

    def test_changed_page_set_missing_projection_or_duplicate(self):
        with self.assertRaisesRegex(ValueError,"Missing search projection"):
            audit.groups(self.html,self.pdf,{})
        changed = deepcopy(self.html)
        changed["pages"][1] = changed["pages"][0]
        with self.assertRaisesRegex(ValueError,"Case page missing or duplicated"):
            audit.groups(changed,self.pdf,self.index)
        with self.assertRaisesRegex(ValueError,"Unmatched search index"):
            audit.groups(self.html,self.pdf,{**self.index,"a"*64:"x"})

    def test_altered_boundary_and_competing_dates(self):
        changed = deepcopy(self.html)
        next(p for p in changed["pages"] if p["citation"]=="[2026] UKSC 39")["handed"]="2026-12-01"
        with self.assertRaisesRegex(ValueError,"Outside date"):
            audit.groups(changed,self.pdf,self.index)
        changed = deepcopy(self.html)
        next(p for p in changed["pages"] if p["citation"]=="[2025] UKSC 17")["handed"]="2025-05-01"
        with self.assertRaisesRegex(ValueError,"Conflicting dates"):
            audit.groups(changed,self.pdf,self.index)

    def test_changed_copy_with_same_family_and_expression(self):
        changed = deepcopy(self.html)
        page = next(p for p in changed["pages"] if p["citation"]=="[2025] UKSC 29")
        page["matches"][0]["sha256"] = "b"*64
        with self.assertRaisesRegex(ValueError,"Conflicting dates or matching passages"):
            audit.groups(changed,self.pdf,self.index)

    def test_false_cover_and_changed_pdf_hit(self):
        example = "[2025] UKSC 12"
        wrong = deepcopy(self.pdf)
        wrong["documents"][example]["reading"]["citations"] = ["[2025] UKSC 21"]
        with self.assertRaisesRegex(ValueError,"PDF cover mismatch"):
            audit.groups(self.html,wrong,self.index)
        changed = deepcopy(self.pdf)
        reading = changed["documents"][example]["reading"]
        reading["matches"][0]["expression"] = "overruled"
        index = {**self.index, reading["sha256"]:"overruled"}
        with self.assertRaisesRegex(ValueError,"Searches differ"):
            audit.groups(self.html,changed,index)

    def test_empty_non_vocabulary_and_unrecorded_hit(self):
        page = next(p for p in self.html["pages"] if not p["matches"])
        for altered, error in (("", "vocabulary"), ("A real name", "vocabulary"),
                               ("x overruled x", "does not replay")):
            with self.assertRaisesRegex(ValueError,error):
                audit.validate_matches(page,{page["sha256"]:altered},True)

    def test_overlapping_and_out_of_range_positions(self):
        page = next(p for p in self.html["pages"] if len(p["matches"])>1)
        for change in ({"start":page["matches"][0]["start"]+1}, {"block":0},
                       {"start":page["characters"]}, {"block":page["blocks"]+1}, {"sha256":"bad"}):
            changed = deepcopy(page)
            changed["matches"][1].update(change)
            with self.assertRaises(ValueError):
                audit.validate_matches(changed,self.index,True)
        reading = deepcopy(self.pdf["documents"]["[2025] UKSC 12"]["reading"])
        reading["matches"][0]["page"]=reading["pages"]+1
        with self.assertRaisesRegex(ValueError,"outside text"):
            audit.validate_matches(reading,self.index,False)


if __name__ == "__main__":
    unittest.main()
