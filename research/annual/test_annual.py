"""Offline controls for the four-series study. No network or evidence writes."""

import gzip
import json
import sys
import unittest
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from importlib.util import find_spec
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
# Several other studies have scripts called verify.py and editions.py.
with patch.object(sys, "path", [str(HERE), *sys.path]), patch.dict(sys.modules):
    for name in ("audit", "bills", "editions", "elections", "pages", "register", "rendered", "verify"):
        sys.modules.pop(name, None)
    import audit
    import elections
    import pages
    import register
    import verify

L = "{http://www.legislation.gov.uk/namespaces/legislation}"
A = "{http://www.w3.org/2005/Atom}"
OPEN = "{http://a9.com/-/spec/opensearch/1.1/}"
XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"
REPORT = json.loads((HERE / "results.json").read_bytes())
ELECTIONS = "asp/2025/4/enacted"


def unpack(name):
    return gzip.decompress((HERE / name).read_bytes())


def enacted(key):
    return unpack("evidence/" + key.replace("/", "-") + ".xml.gz")


class Registers(unittest.TestCase):
    def test_years_and_number_sequences(self):
        specs = {"ukpga/2025": 36, "asp/2025": 15, "nia/2025": 6, "asc/2025": 5,
                 "ukpga/1995": 54, "ukpga/2010": 41, "asp/2010": 18}
        feeds = register.registers()
        self.assertEqual(feeds.keys(), specs.keys())
        for series, size in specs.items():
            self.assertEqual([e["id"] for e in feeds[series]], [f"{series}/{n}" for n in range(1, size + 1)])
        self.assertTrue(all(len(entry["titles"]) == 2 for entry in feeds["asc/2025"]))

    def test_same_count_can_hide_a_changed_member(self):
        raw = unpack("registers/nia-2025.atom.gz")
        for problem in ("repeated", "gap", "other year", "query", "wrong type", "blank title"):
            root = ET.fromstring(raw)
            first, second, *_ = root.findall(A + "entry")
            key = first.find(A + "id")
            if problem == "repeated":
                key.text = second.findtext(A + "id")
            if problem == "gap":
                key.text = key.text.rsplit("/", 1)[0] + "/7"
            if problem == "other year":
                key.text = key.text.replace("2025", "2024")
            if problem == "query":
                key.text += "?version=old"
            if problem == "wrong type":
                root.find(OPEN + "Query").set(L + "type", "asp")
            if problem == "blank title":
                first.find(A + "title").text = " "
            with self.subTest(problem=problem), self.assertRaises(ValueError):
                register.parse(ET.tostring(root), "nia/2025")

    def test_missing_pages_and_contradictory_totals(self):
        raw = unpack("registers/asp-2025.atom.gz")
        for problem in ("page", "next", "duplicate facet", "total", "two totals", "short"):
            root = ET.fromstring(raw)
            if problem == "page":
                root.find(L + "morePages").text = "2"
            if problem == "next":
                ET.SubElement(root, A + "link", rel="next", href="?page=2")
            if problem == "duplicate facet":
                root.append(deepcopy(root.find(".//" + L + "facetType")))
            if problem == "total":
                root.find(OPEN + "totalResults").text = "16"
            if problem == "two totals":
                ET.SubElement(root, OPEN + "totalResults").text = "16"
            if problem == "short":
                root.remove(root.find(A + "entry"))
            with self.subTest(problem=problem), self.assertRaises(ValueError):
                register.parse(ET.tostring(root), "asp/2025")

    def test_senedd_titles_and_xml_must_keep_their_languages(self):
        feed = ET.fromstring(unpack("registers/asc-2025.atom.gz"))
        names = feed.find(A + "entry/" + A + "title").findall("{*}div/{*}span")
        self.assertEqual([x.get(XML_LANG) for x in names], ["en", "cy"])
        names[1].set(XML_LANG, "en")
        with self.assertRaises(ValueError):
            register.parse(ET.tostring(feed), "asc/2025")
        key = "asc/2025/1/enacted/welsh"
        root = ET.fromstring(enacted(key))
        title = root.findtext(".//" + audit.DC + "title")
        root.find(".//" + audit.DC + "language").text = "en"
        with self.assertRaises(ValueError):
            audit.identify(ET.tostring(root), key, title)

    def test_identity_and_body_independent_of_capture_hash(self):
        for problem in ("uri", "identifier", "title", "body"):
            key = "ukpga/2025/1/enacted"
            doc = ET.fromstring(enacted(key))
            title = doc.findtext(".//" + audit.DC + "title")
            if problem == "uri":
                doc.set("DocumentURI", doc.get("DocumentURI").replace("enacted", "2026-12-01"))
            if problem in ("identifier", "title"):
                doc.find(".//" + audit.DC + problem).text += "a"
            if problem == "body":
                primary = doc.find(L + "Primary")
                primary.remove(primary.find(L + "Body"))
            with self.subTest(problem=problem), self.assertRaises(ValueError):
                audit.identify(ET.tostring(doc), key, title)

    def test_receipts_bind_address_filename_date_and_raw_bytes(self):
        receipt = json.loads((HERE / "evidence/manifest.json").read_bytes())[ELECTIONS]
        url, name = receipt["url"], receipt["file"]
        with TemporaryDirectory() as location:
            directory = Path(location)
            target = directory / name
            data = enacted(ELECTIONS)
            target.write_bytes(gzip.compress(data))
            self.assertEqual(audit.read_bytes(directory, receipt, url, name), data)
            for field, value in {"url": url.replace("enacted", "2026-12-01"), "file": "../other.xml.gz",
                                 "observed": "2026-12-13", "http": 503, "failure": "interrupted"}.items():
                with self.subTest(field=field), self.assertRaises(ValueError):
                    audit.read_bytes(directory, {**receipt, field: value}, url, name)
            target.write_bytes(gzip.compress(data + b" "))
            with self.assertRaises(ValueError):
                audit.read_bytes(directory, receipt, url, name)


def fixture(content, outside=""):
    return ET.fromstring(f'<Legislation xmlns="{L[1:-1]}"><Primary>{outside}<Body>'
                         f'<P1 id="s1"><Pnumber>1</Pnumber><P2 id="s1-2"><Pnumber>2</Pnumber>'
                         f'<P3 id="s1-2-a"><Pnumber>a</Pnumber><Text>{content}</Text></P3></P2></P1>'
                         '<P1 id="s2"><Pnumber>2</Pnumber><P2 id="s2-2"><Pnumber>2</Pnumber></P2></P1>'
                         '</Body></Primary></Legislation>')


def link(ref, text):
    return f'<InternalLink Ref="{ref}">{text}</InternalLink>'


class Diagnostics(unittest.TestCase):
    def test_number_agreement_has_a_defined_perimeter(self):
        for tag, printed, label, kind, agrees in [
            ("P4", "iv", "(iii)", "bracketed", False),
            ("P4", "iii", "(iii)", "bracketed", True),
            ("P2", "6", "Subsection (6)", "prefixed", True),
            ("P3", "a", "paragraphs (b)", "prefixed", False),
            ("P1", "41", "41", "decimal", True),
            ("P1", "41", "041", "decimal", False),
            ("P1", "2ZA", "2Za", "mixed", False),
            ("Schedule", "Schedule 1A", "Schedules 1A", "division", True),
            ("Part", "Part 8", "6", "division", False),
            ("Chapter", "Chapter 2", "section 2", None, None),
            ("P4", "iv", "iv", None, None),
            ("P4", "iv", "(i) to (iv)", None, None),
            ("P1", "", "section 1", None, None),
            ("ListItem", "2", "(2)", None, None),
        ]:
            target = ET.Element(L + tag)
            number = "Pnumber" if tag in {"P1", "P2", "P3", "P4"} else "Number"
            ET.SubElement(target, L + number).text = printed
            with self.subTest(printing=printed, label=label):
                found = audit.label_test(label, target) or {}
                self.assertEqual((found.get("kind"), found.get("agrees")), (kind, agrees))

    def test_equal_labels_and_identifier_success_can_hide_a_split(self):
        stream = link("s1", "section 1") + link("s2-2", "(2)") + link("s1-2-a", "(a)")
        rows = audit.observations(fixture(stream))
        self.assertEqual([r["literal"]["agrees"] for r in rows], [True, True, True])
        self.assertEqual([r["pair"] for r in rows[1:]], [{"previous": 1, "nested": False},
                                                       {"previous": 2, "nested": False}])
        fixed = audit.observations(fixture(stream.replace("s2-2", "s1-2")))
        self.assertEqual([list(audit.issues(r)) for r in fixed], [[], [], []])
        self.assertEqual(audit.statistics(fixed)["pair"], 2)

    def test_ambiguity_unresolved_targets_and_out_of_scope_data(self):
        outside = ('<PrimaryPrelims><Text id="front">' + link("absent", "0") + '</Text>'
                   '<Text id="s2"/><Text id="repeat"/><Text id="repeat"/></PrimaryPrelims>')
        stream = link("front", "(a)") + link("s2", "2") + link("absent", "3") + link("s1", "1")
        rows = audit.observations(fixture(stream, outside))
        self.assertEqual([r["matches"] for r in rows], [1, 2, 0, 1])
        self.assertEqual([list(audit.issues(r)) for r in rows], [[], ["ambiguous"], ["missing"], []])
        self.assertFalse(any("pair" in r for r in rows))

    def test_disagreement_of_supplied_addresses_is_a_separate_diagnostic(self):
        root = fixture(link("s2", "section 3"))
        item = root.find(".//" + L + "InternalLink")
        destination = root.find(".//*[@id='s2']")
        item.set("IdURI", "one")
        destination.set("IdURI", "one")
        item.set("DocumentURI", "other")
        destination.set("DocumentURI", "actual")
        row, = audit.observations(root)
        self.assertCountEqual(audit.issues(row), ["address", "label"])
        self.assertEqual(audit.statistics([row])["flagged"], 1)

    def test_nested_quote_and_outer_section_are_distinct(self):
        stream = link("s1", "this section") + ", " + link("s2", "This <Emphasis>section</Emphasis>")
        doc = fixture('<BlockAmendment><P1 id="inserted"><BlockExtract>' + stream +
                      '</BlockExtract></P1></BlockAmendment>')
        outer, other = audit.observations(doc)
        self.assertEqual(outer["self"], {"encloses": True, "nearest": False, "local": "inserted"})
        self.assertEqual(other["self"], {"encloses": False, "nearest": False, "local": "inserted"})
        self.assertEqual(list(audit.issues(outer)), [])
        self.assertEqual(list(audit.issues(other)), ["self"])
        self.assertEqual(audit.statistics([outer, other])["quoted"], 2)

    def test_repeated_label_snippets_keep_the_selected_occurrence(self):
        token = link("s1-2", "(2)")
        first, second = audit.observations(fixture(f"left {token} and {token} right"))
        self.assertEqual((first["left"], first["right"]), ("left ", " and (2) right"))
        self.assertEqual((second["left"], second["right"]), ("left (2) and ", " right"))
        self.assertNotIn("pair", second)


class AnnualStudy(unittest.TestCase):
    def test_offline_reconstruction(self):
        # Recomputes all 67 texts, 70 HTML views and the publication ledger.
        checked = verify.check()
        self.assertEqual(checked["scope"], {"acts": 62, "texts": 67, "documents_with_links": 44,
                                            "documents_with_flags": 11, "provisions_with_flags": 34})
        ledger = unpack("links.json.gz")
        self.assertEqual(sha256(ledger).hexdigest(), checked["ledger_sha256"])
        self.assertEqual(set(json.loads(ledger)), {v["key"] for v in checked["documents"]})

    def test_excluding_quotations_changes_three_denominators(self):
        # These are event counts, including both pairs in a run of three.
        rows = [r for doc in json.loads(unpack("links.json.gz")).values() for r in doc]
        for collect, expected in [(rows, (19542, 18777, 659, 4550, 3, 40, 11)),
                                  ([r for r in rows if not r["quoted"]], (10882, 10180, 658, 2303, 2, 39, 7))]:
            values = [len(collect)] + [sum(field in r for r in collect) for field in ("literal", "self", "pair")]
            values.extend(sum(not r[k][test] for r in collect if k in r) for k, test in
                          (("literal", "agrees"), ("self", "encloses"), ("pair", "nested")))
            self.assertEqual(tuple(values), expected)

    def test_annotations_cover_each_flag_once(self):
        found = [(r["key"].split("/")[0], int(r["key"].split("/")[2]), r["index"]) for r in REPORT["flags"]]
        self.assertEqual(len(found), len(set(found)))
        annotated = []
        for entry in json.loads((HERE / "readings.json").read_bytes()):
            series, chapter = entry["act"].split("-")
            self.assertTrue(entry["text"].strip())
            annotated.extend((series, int(chapter), n) for n in entry["links"])
        self.assertCountEqual(found, annotated)

    def test_the_three_number_disagreements_and_rent_control(self):
        clashes = [(f["key"], f["index"], f["label"], f["target"]["number"])
                   for f in REPORT["flags"] if "label" in f["issues"]]
        self.assertCountEqual(clashes, [(ELECTIONS, 10, "(iii)", "iv"), (ELECTIONS, 17, "(ii)", "i"),
                                        ("asp/2025/12/enacted", 141, "Subsection (6)", "9")])
        rent, = [f for f in REPORT["flags"] if f["key"] == "ukpga/2025/26/enacted" and f["index"] == 1763]
        self.assertEqual(rent["issues"], ["pair"])
        self.assertEqual([rent["preceding"]["ref"], rent["ref"]], ["p00779", "p24020"])
        for edition in rent["html"].values():
            self.assertEqual((edition["preceding"]["status"], edition["status"]), ("plain", "same"))
        self.assertIn("the first day of the tenancy", REPORT["rent"]["original"])
        self.assertIn("the day after the last day", REPORT["rent"]["instruction"])


class PublisherPages(unittest.TestCase):
    def test_both_dates_exist_for_every_provision_and_control(self):
        coverage = Counter(page["url"] for page in REPORT["html"]["pages"])
        self.assertEqual(len(coverage), 70)
        enacted_urls = {url.removesuffix("/enacted") for url in coverage if url.endswith("/enacted")}
        self.assertEqual(len(enacted_urls), 35)
        self.assertIn("https://www.legislation.gov.uk/asp/2025/4/section/3", enacted_urls)
        self.assertEqual(coverage, Counter(u + "/" + d for u in enacted_urls for d in ("enacted", "2026-12-01")))
        transitions = Counter()
        for flag in REPORT["flags"]:
            a, b = flag["html"]["enacted"], flag["html"]["2026-12-01"]
            links = [r["source"].split("#")[0] for r in (a, b)]
            self.assertTrue(all(url in coverage for url in links))
            self.assertEqual(links[0].removesuffix("/enacted"), links[1].removesuffix("/2026-12-01"))
            transitions[a["status"], b["status"]] += 1
        self.assertEqual(transitions, {("same", "same"): 42, ("same", "plain"): 10, ("empty", "empty"): 2})

    def test_swapped_dates_cannot_be_hidden_by_identical_local_fragments(self):
        row, = [r for r in REPORT["flags"] if r["key"] == ELECTIONS and r["index"] == 10]
        base = "https://www.legislation.gov.uk/asp/2025/4/section/4/"
        for real, wrong in (("enacted", "2026-12-01"), ("2026-12-01", "enacted")):
            raw = unpack("editions/section-4-" + real + ".html.gz")
            page = pages.PrintedLinks(raw, base + real)
            self.assertEqual(page.compare(row, real)["href"], "#section-4-2-b-iv")
            with self.assertRaises(ValueError):
                pages.PrintedLinks(raw, base + wrong)
            with self.assertRaises(ValueError):
                page.compare(row, wrong)

    def test_an_identical_phrase_in_a_different_paragraph_cannot_satisfy_the_match(self):
        row, = [r for r in REPORT["flags"] if r["key"] == ELECTIONS and r["index"] == 10]
        raw = unpack("editions/section-4-enacted.html.gz")
        url = row["html"]["enacted"]["source"].partition("#")[0]
        earlier, actual = b'id="section-4-2-b-i"', b'id="section-4-2-c-i"'
        self.assertEqual((raw.count(earlier), raw.count(actual)), (1, 1))
        # Swap the source anchors only. The text and href are still where
        # they were, but a reader following the named source lands elsewhere.
        altered = raw.replace(earlier, b'id="temp"').replace(actual, earlier).replace(b'id="temp"', actual)
        with self.assertRaises(ValueError):
            pages.PrintedLinks(altered, url).compare(row, "enacted")

    @staticmethod
    def scan(content, start='<span id="s">', target='<b id="t">(b)</b>'):
        url = "https://www.legislation.gov.uk/asp/2025/4/section/4/enacted"
        html = ('<link rel="alternate" type="application/xml" href="/asp/2025/4/section/4/enacted/data.xml">'
                '<div id="viewLegContents">' + start + content + '</span>' + target + '</div>')
        record = {"source": {"id": "s"}, "target": {"address": url.replace("/4/enacted", "/4/2/b/enacted")},
                  "left": "see ", "right": " here", "label": "(b)", "ref": "t", "index": 1}
        return pages.PrintedLinks(html.encode(), url).compare(record, "enacted")

    def test_plain_text_empty_href_and_matching_anchor_are_different(self):
        variants = {"plain": "(b)", "empty": '<a href="">(b)</a>',
                    "same": '<a href="#t">(<i>b</i>)</a>'}
        for status, label in variants.items():
            self.assertEqual(self.scan("see " + label + " here")["status"], status)
        repeated = self.scan("see (b) here", start='<span id="s"><b id="s"></b>')
        self.assertEqual(repeated["source_ids"], 2)

    def test_external_provision_requires_the_right_path_and_date(self):
        path = "/asp/2025/4/section/4/2/b/enacted"
        self.assertEqual(self.scan(f'see <a href="{path}">(b)</a> here')["status"], "same")
        for wrong in (path.replace("enacted", "2026-12-01"), path.replace("/b/", "/c/")):
            with self.subTest(wrong=wrong), self.assertRaises(ValueError):
                self.scan(f'see <a href="{wrong}">(b)</a> here')

    def test_ambiguous_context_overlaps_and_foreign_anchors_need_review(self):
        for text in ('see (b) here see (b) here', 'see (<a href="#t">b</a>) here',
                     '<a href="#t">see (b)</a> here', 'see <a href="#x">(b)</a> here'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                self.scan(text)
        for extra in ({"target": ""}, {"target": '<b id="t">a</b><i id="t">b</i>'},
                      {"start": '<span id="s">text<i id="s"></i>'}):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                self.scan('see <a href="#t">(b)</a> here', **extra)


class ScottishElections(unittest.TestCase):
    def test_three_adjacent_provisions_and_control_group(self):
        readings = REPORT["elections"]["references"]
        observed = [(r["section"], r["amendment_text"], r["bill_text"], r["print_text"],
                     r["xml_text"], r["xml_points_to"]) for r in readings]
        self.assertEqual(observed, [
            ("3", "(ii)", "(ii)", "(ii)", "(ii)", "(ii)"),
            ("4", "(iii) or (iv)", "(iv) or (iv)", "(iii) or (iv)", "(iii) or (iv)", "(iv) or (iv)"),
            ("5", "(ii)", "(i)", "(ii)", "(ii)", "(i)"),
        ])
        part = REPORT["elections"]["part8"]
        self.assertEqual(len(part), 13)
        self.assertEqual(Counter((ref, local) for _, _, ref, local in part if ref != local), {
            ("section-31", "section-48"): 1, ("section-41", "section-58"): 4, ("part-6", "part-8"): 4})

    def test_one_changed_target_in_one_snapshot(self):
        root = ET.fromstring(enacted(ELECTIONS))
        dated = {name: ET.fromstring(unpack("editions/" + name + ".gz"))
                 for name in elections.URLS if name.endswith(".xml")}
        readings, _ = elections.check(root, dated)
        self.assertEqual(readings, REPORT["elections"]["references"])
        # Repoint to an existing alternative. The visible words remain unchanged.
        later = dated["section-4-2026-12-01.xml"]
        provision = later.find(".//*[@id='section-4-2-c-i']")
        third = list(provision.iter(L + "InternalLink"))[2]
        third.set("Ref", "section-4-2-b-iii")
        self.assertEqual(elections.extract(later, "4"), ("(iii) or (iv)", "(iii) or (iv)"))
        with self.assertRaises(ValueError):
            elections.check(root, dated)

    def test_false_print_history_cannot_be_substituted(self):
        for stage, page in (("passed", 7), ("printed", 11), ("printing", 1)):
            text = " ".join(elections.conditions()[stage][page])
            elections.examine(stage, page, text)
            changed = text.replace("(iv) or (iv)", "(iii) or (iv)") if stage != "printed" else \
                      text.replace("(iii) or (iv)", "(iv) or (iv)")
            self.assertNotEqual(text, changed)
            with self.assertRaises(ValueError):
                elections.examine(stage, page, changed)

    def test_minutes_keep_both_digests_and_the_original_page_number(self):
        root = HERE / "bills"
        item = json.loads((root / "manifest.json").read_bytes())["minutes.pdf"]
        raw = elections.minutes_bytes(root, item)
        self.assertEqual(sha256(raw).hexdigest(), item["extract"]["sha256"])
        self.assertNotEqual(item["source"]["sha256"], item["extract"]["sha256"])
        self.assertFalse((root / item["source"]["file"]).exists())
        self.assertEqual(list(elections.conditions()["minutes"]), [2])
        with self.assertRaisesRegex(ValueError, "Different original"):
            elections.make_minutes_extract(raw)
        for section, field, value in [
            ("source", "sha256", item["extract"]["sha256"]),
            ("source", "url", item["source"]["url"] + "#page=1"),
            ("extract", "sha256", item["source"]["sha256"]),
            ("extract", "label", "Complete minutes"),
            ("extract", "source_page", 1),
            ("extract", "file", item["source"]["file"]),
        ]:
            changed = deepcopy(item)
            changed[section][field] = value
            with self.subTest(section=section, field=field), self.assertRaises(ValueError):
                elections.minutes_bytes(root, changed)
        with TemporaryDirectory() as folder:
            target = Path(folder) / item["extract"]["file"]
            target.write_bytes(gzip.compress(raw + b" "))
            with self.assertRaisesRegex(ValueError, "digest mismatch"):
                elections.minutes_bytes(target.parent, item)

    @unittest.skipUnless(find_spec("pypdf") and find_spec("pypdfium2"), "Two PDF readers are optional")
    def test_recorded_print_history_under_two_readers(self):
        import pypdf
        from pypdf.generic import NameObject, TextStringObject

        docs = elections.documents()
        self.assertEqual(set(docs), {"introduced", "stage2", "stage3", "passed", "printing", "printed", "minutes"})
        self.assertEqual(set(elections.replay(docs)), {"pypdf", "pypdfium2", "pdfium"})
        for change in ("page label", "title", "image"):
            with self.subTest(change=change), pypdf.PdfReader(BytesIO(docs["minutes"][1])) as pdf:
                if change == "page label":
                    labels = pdf.root_object["/PageLabels"]["/Nums"]
                    labels[1][NameObject("/P")] = TextStringObject("Page 1")
                elif change == "title":
                    pdf.trailer["/Info"][NameObject("/Title")] = TextStringObject("Complete minutes")
                else:
                    # The page itself still references only fonts.
                    pdf.trailer["/Info"][NameObject("/Subtype")] = NameObject("/Image")
                with self.assertRaises(ValueError):
                    elections.check_minutes_pdf(pdf)


if __name__ == "__main__":
    unittest.main()
