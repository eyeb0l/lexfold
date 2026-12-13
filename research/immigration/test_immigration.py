"""Independent HTML and body-order comparison, counterfactuals and offline integrity tests."""
from collections import Counter, defaultdict
from copy import deepcopy
from datetime import date
import gzip
from hashlib import sha256
from html.parser import HTMLParser
from importlib.util import find_spec
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
# Several studies use a module called verify.
with patch.object(sys, "path", [str(HERE), *sys.path]), patch.dict(sys.modules):
    for module in ("applied", "capture", "controls", "editions", "lists", "verify"):
        sys.modules.pop(module, None)
    import applied
    import capture
    import controls
    import lists
    import verify

REPORT = json.loads((HERE / "results.json").read_bytes())
PAPERS = {r["key"]: r for r in REPORT["papers"]}
EXPECTED = {"hc590": ["APPIA2", "APPIA3"], "hc217": [f"APPHMAF{i}" for i in range(2, 8)],
            "hc584": ["APPVDA5"]}


def snapshot(name):
    return json.loads(gzip.decompress((HERE / (name + ".gz")).read_bytes()))


def body(key):
    return snapshot("evidence/" + key + "-text.json")["details"]["body"]


class Blocks(HTMLParser):
    """Use the HTML list and paragraph boundaries, including paragraphs nested in bullets."""
    def __init__(self, markup):
        super().__init__()
        self.rows = []
        self.active = None
        self.feed(markup)
        self.close()
        start, = [i for i, (_, t) in enumerate(self.rows) if t == "Implementation"]
        end, = [i for i, (_, t) in enumerate(self.rows) if t == "Review"]
        self.instructions = self.rows[start + 1:end]
        self.amendments = [t for _, t in self.rows[end + 1:]]

    def handle_starttag(self, tag, attrs):
        if self.active is None and tag in ("li", "p", "h2", "h3", "h4", "h5", "h6"):
            self.active = tag
            self.parts = []

    def handle_data(self, data):
        if self.active:
            self.parts.append(data)

    def handle_endtag(self, tag):
        if tag == self.active:
            self.rows.append((tag, " ".join("".join(self.parts).split())))
            self.active = None


# Work forwards from possible paragraph codes to the wording of the instruction.
# Include headings, codes separated from their verb and several commands in one paragraph.
def scan(paragraphs):
    pattern = re.compile(r"(?<!\S)(APP[ A-Z()\-]+\d+|^[A-Z0-9][A-Z0-9().\-]*\d)(?=\.(?!\d)| |$)")
    for i, row in enumerate(paragraphs):
        for match in pattern.finditer(row):
            following = row[match.end():].lstrip(". ") or paragraphs[i+1]
            if following == "I":  # HC 334 prints the verb in APP CRV3 over two elements.
                following += paragraphs[i+1]
            if re.match(r"(?:In|For|After|Delete|Prior|At|Before|Omit|Renumber|Insert|Below)\b", following):
                yield match[0].replace(" ", ""), following


def normal(code):
    # Resolve three exceptional spellings. The rest can be compared after ignoring
    # APP, hyphens and the stop between a letter and a terminal number.
    code = {"APSW15": "APPSW15", "SU1.1": "SUI.1", "APPINNF1": "APPINFF1"}.get(code, code)
    return re.sub(r"(?<=[A-Z])\.(?=\d+$)", "", code.removeprefix("APP").replace("-", ""))


def material(key):
    rules, after = lists.sections(body(key))
    return rules, lists.labels([(None, t) for t in after])


class Reconstruction(unittest.TestCase):
    def test_collection_and_publication_cutoff(self):
        index = snapshot("evidence/collection.json")
        items = capture.publications(index)
        self.assertEqual([(r["key"], r["year"]) for r in items if r["included"]],
                         [(k, p["year"]) for k, p in PAPERS.items()])
        self.assertEqual([r["key"] for r in items if not r["included"]], ["hc791"])
        self.assertIn("10 December 2026", REPORT["excluded"][0]["title"])
        group, = [g for g in index["details"]["collection_groups"] if g["title"].endswith("2025")]
        group["documents"][0] = group["documents"][1]
        with self.assertRaisesRegex(ValueError, "Collection changed"):
            capture.publications(index)

    def test_all_labels_bullets_and_allocations_by_position(self):
        # Find the two endpoints in the body. A range covers the intervening
        # records in document order, with no arithmetic on their suffixes.
        candidates, gaps, skipped, variants = [], {}, {}, []
        sizes, pairs, forms = Counter(), Counter(), Counter()
        for key, paper in PAPERS.items():
            doc = Blocks(body(key))
            codes = []
            for name, action in scan(doc.amendments):
                if action.startswith("For the purposes of paragraph "):
                    candidates.append((key, name))  # Text inside a substituted provision.
                else:
                    codes.append(name)
            self.assertEqual(codes, [r["code"] for r in paper["records"]], key)
            lookup = {normal(code): i for i, code in enumerate(codes)}
            self.assertEqual(len(lookup), len(codes), key)
            assigned, order, fallback = {}, 0, None
            for kind, text in doc.instructions:
                if kind != "li":
                    if "shall take effect" in text:
                        order += 1
                        if text.startswith(("All other changes", "The changes in this Statement")):
                            fallback = order
                    self.assertIn(text, paper["blocks"][order-1]["heading"])
                    continue
                self.assertNotIn(",", text)
                parts = re.split(" (and|to) ", text, flags=re.I)
                self.assertIn(len(parts), (1, 3))
                keys = [p.replace(" ", "") for p in parts[::2]]
                indexes = [lookup[normal(k)] for k in keys]
                first, last = indexes[0], indexes[-1]
                self.assertLessEqual(first, last)
                size = last - first + 1
                op = "single" if len(parts) == 1 else parts[1].lower()
                sizes[op] += 1
                if op != "single":
                    pairs[op, size == 2] += 1
                if op == "and" and size > 2:
                    skipped[key] = codes[first+1:last]
                if any(codes[i] != k for i, k in zip(indexes, keys)):
                    variants.append(sum(codes[i] != k for i, k in zip(indexes, keys)))
                for i in range(first, last+1) if op == "to" else indexes:
                    self.assertNotIn(i, assigned)
                    assigned[i] = order
                    if i in indexes:
                        mark = keys[indexes.index(i)]
                    else:
                        # Keep the list's spelling of the family, even where
                        # the body omits APP. Take the number from the body.
                        mark = re.sub(r"\d+$", "", keys[0]) + re.search(r"\d+$", codes[i])[0]
                    match = "literal" if mark == codes[i] else "variant"
                    record = paper["records"][i]
                    self.assertEqual((mark, match), (record["listed"], record["match"]))
                    forms["printed" if i in indexes else "interior", match] += 1
            self.assertEqual(order, len(paper["blocks"]))
            expected = [assigned.get(i, fallback) for i in range(len(codes))]
            self.assertEqual(expected, [r["block"] for r in paper["records"]], key)
            if None in expected:
                gaps[key] = [codes[i] for i, group in enumerate(expected) if group is None]
        self.assertEqual(candidates, [("hc1491", "AR(EU)4.2"), ("hc1691", "353AF.1")])
        self.assertEqual(sizes, {"single": 218, "and": 118, "to": 220})
        self.assertEqual((pairs["and", True], pairs["to", True]), (116, 4))
        self.assertEqual((len(variants), sum(variants)), (13, 18))
        self.assertEqual(forms, {("printed", "literal"): 876, ("printed", "variant"): 18,
                                 ("interior", "literal"): 1300, ("interior", "variant"): 8})
        self.assertEqual(gaps, EXPECTED)
        self.assertEqual(skipped, {k: EXPECTED[k] for k in ("hc590", "hc217")})

    def test_recount_from_records_without_paper_summaries(self):
        for year, expected in [(2024, (4, 1029, 1021, 0, 8)), (2025, (7, 831, 749, 82, 0)),
                               (2026, (3, 433, 432, 0, 1))]:
            papers = [p for p in PAPERS.values() if p["year"] == year]
            counts = Counter(r["match"] for p in papers for r in p["records"])
            actual = (len(papers), sum(counts.values()), counts["literal"] + counts["variant"],
                      counts["all"] + counts["other"], counts["unnamed"])
            self.assertEqual(actual, expected)
            self.assertEqual(verify.totals(papers), REPORT["years"][str(year)])
        all_rows = [r for p in PAPERS.values() for r in p["records"]]
        self.assertEqual(Counter(r["match"] for r in all_rows),
                         {"literal": 2176, "variant": 26, "unnamed": 9, "all": 21, "other": 61})
        self.assertEqual(verify.totals(REPORT["papers"]), REPORT["totals"])
        self.assertEqual(sum(len(p["blocks"]) for p in PAPERS.values() if p["year"] == 2025), 29)

    def test_timing_and_protection(self):
        cases = {}
        clocks = Counter()
        combinations = defaultdict(set)
        for key, p in PAPERS.items():
            for g in p["blocks"]:
                heading = g["heading"]
                # Check the second sentence independently of the production
                # search for the words "rules in force".
                saving = "In relation to" in heading or "However, where" in heading
                self.assertEqual(g["saving_language"], saving)
                combinations[key, g["date"]].add(saving)
                trigger = heading.split("shall take effect ")[1].split("on ")[0]
                if trigger:
                    hours = trigger.removeprefix("at ").replace(":", "").replace(" ", "")
                    self.assertEqual((g["clock"], g["zone"]), (hours[:2] + ":" + hours[2:4], hours[4:] or None))
                    clocks[hours] += 1
                else:
                    self.assertEqual((g["clock"], g["zone"]), (None, None))
                if g["date"]:
                    d = date.fromisoformat(g["date"])
                    first_day, month, year = re.search(r"\b(\d{1,2}) ([A-Z][a-z]+) (20\d\d)\b", heading).groups()
                    self.assertEqual((int(first_day), month, int(year)), (d.day, lists.MONTHS[d.month-1], d.year))
                else:
                    self.assertEqual((key, len(g["changes"])), ("cp1373", 2))
                if "certificate of sponsorship" in heading.lower():
                    self.assertNotIn(key, cases)
                    cases[key] = g["linked_family"], g["without_certificate"]
        self.assertEqual(clocks, {"1500GMT": 4, "1500BST": 4, "0900GMT": 2, "0900BST": 1, "1500": 1})
        divided = [(paper, day) for (paper, day), values in combinations.items() if len(values) == 2]
        self.assertEqual((len(divided), len({p for p, day in divided})), (14, 10))
        self.assertEqual(cases, {"hc590": (True, False), "hc217": (True, False), "hc733": (False, True),
                                 "hc997": (False, True), "hc1333": (False, False), "hc1691": (False, True)})
        timed = {k for k, p in PAPERS.items() if p["year"] == 2025 and any(g["clock"] for g in p["blocks"])}
        self.assertEqual(timed, {"hc733", "hc997", "hc1298", "hc1333", "hc1491"})
        july, later = PAPERS["hc997"]["blocks"]
        self.assertEqual((july["clock"], july["zone"], len(july["changes"])), ("15:00", "BST", 6))
        self.assertEqual((later["scope"], len(later["changes"])), ("other", 61))
        self.assertIsNone(PAPERS["hc1491"]["blocks"][0]["zone"])
        first, second = PAPERS["hc836"]["blocks"][-2:]
        self.assertEqual(first["changes"], [f"APPPL{i}" for i in range(1, 5)])
        self.assertEqual(set(second["changes"]), {"APPPL5", "APPCR1", *(f"APPLR{i}" for i in range(1, 5))})
        self.assertEqual([g["date"] for g in (first, second)], ["2025-07-29"] * 2)
        self.assertFalse(first["saving_language"])
        self.assertIn("Immigration Rules in force on 28 July 2025", second["heading"])

    @unittest.skipUnless(find_spec("pypdfium2"), "full statement replay requires pypdfium2")
    def test_complete_replay(self):
        self.assertEqual(verify.rebuild(), REPORT)


class ListMutations(unittest.TestCase):
    def test_full_html_replay_even_without_the_pdf_engine(self):
        for key, paper in PAPERS.items():
            with self.subTest(key=key):
                data = lists.match(key, *material(key))
                self.assertEqual(data["records"], [dict(r, page=None) for r in paper["records"]])
                self.assertEqual(data["blocks"], paper["blocks"])
                self.assertEqual(data["counts"], paper["counts"])

    def test_read_and_as_to_only_for_skipped_numbers(self):
        for key, original in [("hc590", "APP IA1 and APP IA4"), ("hc217", "APP HMAF1 and APP HMAF8")]:
            with self.subTest(key=key):
                rules, actual = material(key)
                rules[rules.index(original)] = original.replace(" and ", " to ")
                result = lists.match(key, rules, actual)
                previous = {r["code"]: r["block"] for r in PAPERS[key]["records"]}
                changed = [r["code"] for r in result["records"] if previous[r["code"]] != r["block"]]
                self.assertEqual(changed, EXPECTED[key])
                self.assertEqual(result["counts"]["listed"], len(actual))
                self.assertEqual(result["counts"]["nonadjacent"], 0)

    def test_same_day_different_protection_for_an_extra_label(self):
        rules, actual = material("hc584")
        for number in (1, 2):
            changed = rules.copy()
            if number == 1:
                changed[changed.index("APP VDA1 to APP VDA4")] = "APP VDA1 to APP VDA5"
            else:
                changed.insert(changed.index("APP PL1"), "APP VDA5")
            result = lists.match("hc584", changed, actual)
            record, = [r for r in result["records"] if r["code"] == "APPVDA5"]
            self.assertEqual(record["block"], number)
            group = result["blocks"][number-1]
            self.assertEqual((group["date"], group["saving_language"]), ("2026-10-08", number == 2))

    def test_bad_or_compound_list_is_not_silently_expanded(self):
        for line in ("APP IA4 to APP IA1", "APP IA1 to APP IA1", "APP IA1 to APP EL4",
                     "APP IA1, APP IA4", "APP IA1 and APP IA2 to APP IA4", "APP IA1–APP IA4"):
            with self.subTest(line=line), self.assertRaises(ValueError):
                lists.expand(line, {})
        self.assertEqual(lists.expand("APP PL1 TO APP PL2", {}), (["APPPL1", "APPPL2"], "to", False))

    def test_spelling_change_requires_a_fresh_variant_decision(self):
        rules, actual = material("hc733")
        self.assertEqual(lists.expand("APP SW11 to AP SW15", lists.VARIANTS["hc733"])[0],
                         ["APPSW11", "APPSW12", "APPSW13", "APPSW14", "APSW15"])
        with self.assertRaisesRegex(ValueError, "Ambiguous variant"):
            lists.match("hc733", rules, actual + [("APSW15", "AP SW15", 1)])
        rules[rules.index("APP SW11 to AP SW15")] = "APP SW11 to APP SW15"
        with self.assertRaisesRegex(ValueError, "variant register"):
            lists.match("hc733", rules, actual)

    def test_two_dates_or_missing_instruction(self):
        rules, actual = material("hc836")
        for changed, rows in [(rules + ["APP PL1"], actual),
                              (rules, [r for r in actual if r[0] != "APPPL3"])]:
            with self.assertRaisesRegex(ValueError, "No unique label"):
                lists.match("hc836", changed, rows)
        with self.assertRaisesRegex(ValueError, "Orphan list"):
            lists.groups("hc836", ["APP PL1", *rules])
        with self.assertRaisesRegex(ValueError, "Empty implementation group"):
            lists.groups("hc836", [*rules, rules[0]])

    def test_group_remainder_must_be_last(self):
        rules, actual = material("hc997")
        with self.assertRaisesRegex(ValueError, "Ambiguous remainder"):
            lists.match("hc997", [*rules, rules[0], "INTRO1"], actual)

    def test_treaty_and_time_require_an_explicit_trigger(self):
        with self.assertRaisesRegex(ValueError, "treaty trigger"):
            lists.instruction("cp1373", "The following paragraphs shall take effect on 5 August 2025.", 1)
        with self.assertRaisesRegex(ValueError, "Read time"):
            lists.instruction("hc217", "These changes shall take effect at noon on 10 September 2024.", 1)
        for clock in ["9900", "24:00", "15:60 BST"]:
            with self.assertRaisesRegex(ValueError, "Invalid clock"):
                lists.instruction("hc217", f"These changes shall take effect at {clock} on 10 September 2024.", 1)
        with self.assertRaisesRegex(ValueError, "No date"):
            lists.instruction("hc217", "These changes shall take effect on publication.", 1)
        with self.assertRaises(ValueError):
            lists.to_date("31 February 2025")
        ukraine = lists.groups("hc556", material("hc556")[0])[0]
        self.assertIn("However, where", ukraine["heading"])
        self.assertIn("Applications submitted", ukraine["heading"])
        self.assertEqual((ukraine["clock"], ukraine["zone"], ukraine["saving_language"]), ("15:00", "GMT", True))

    def test_two_formats_agree_on_order_and_implementation(self):
        article = ('<h2 id="implementation">Implementation</h2>\n<p>APP IA1 and APP IA4</p>\n'
                   '<h2 id="review">Review</h2>\n<p>APP IA1. Delete this. APP IA4. Delete that.</p>')
        paper = ["Implementation\n• APP IA1 and APP IA4\nPage 1 of 2", "Review\nAPP IA1.\nAPP IA4."]
        self.assertEqual(lists.concordance(article, paper)[1],
                         [("APPIA1", "APP IA1", 2), ("APPIA4", "APP IA4", 2)])
        with self.assertRaisesRegex(ValueError, "Implementation sections differ"):
            lists.concordance(article.replace(" and ", " to "), paper)
        with self.assertRaisesRegex(ValueError, "identifiers differ"):
            lists.concordance(article, [paper[0], "Review\nAPP IA4.\nAPP IA1."])
        with self.assertRaisesRegex(ValueError, "Repeated"):
            lists.concordance(article, [paper[0], paper[1] + "\nAPP IA4."])
        with self.assertRaises(ValueError):
            lists.concordance(article + '<h2 id="review">Review</h2>', paper)

    def test_bare_paragraph_break_inside_a_rule_is_not_an_amendment(self):
        rows = [(8, "3.2"), (8, "The sponsor must have permission."), (9, "3.3."), (9, "For 32 substitute:")]
        self.assertEqual(lists.labels(rows), [("3.3", "3.3", 9)])

    def test_whole_study_guards(self):
        verify.verify_assignments(REPORT["papers"])
        for key, index, field, value, reason in [
            ("hc836", 4, "saving_language", False, "Private Life"),
            ("hc584", 1, "date", "2026-10-09", "October dates"),
            ("hc217", 2, "linked_family", False, "certificate wording"),
        ]:
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, reason):
                changed = deepcopy(PAPERS)
                changed[key]["blocks"][index][field] = value
                verify.verify_assignments(list(changed.values()))
        with self.assertRaisesRegex(ValueError, "assignment gaps"):
            changed = deepcopy(PAPERS)
            next(row for row in changed["hc217"]["records"] if row["code"] == "APPHMAF2")["block"] = 4
            verify.verify_assignments(list(changed.values()))


    def test_clauses_hidden_by_precomputed_counts(self):
        changed = deepcopy(PAPERS)
        changed["hc836"]["records"][0]["block"] = None
        with self.assertRaisesRegex(ValueError, "assignment gaps"):
            verify.verify_assignments(list(changed.values()))
        changed = deepcopy(PAPERS)
        changed["hc217"]["blocks"].append(deepcopy(changed["hc217"]["blocks"][2]))
        with self.assertRaisesRegex(ValueError, "More than one certificate"):
            verify.verify_assignments(list(changed.values()))
        changed = deepcopy(PAPERS)
        next(r for r in changed["hc836"]["records"] if r["code"] == "APPCR1")["block"] = 4
        with self.assertRaisesRegex(ValueError, "Continuous Residence"):
            verify.verify_assignments(list(changed.values()))


class Archives(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.images = snapshot("controls/pages.json")
        cls.pages = {k: {i: controls.extract_page(cls.images[k], i) for i in pins}
                     for k, pins in controls.PAGES.items()}
        cls.texts = {k: " ".join(v.values()) for k, v in cls.pages.items()}

    def test_cited_pages_in_the_two_editions(self):
        primary = {key: snapshot("evidence/" + key + ".json") for key in applied.MEMOS}
        self.assertEqual(controls.exercise(primary), REPORT["followup"])
        checks = controls.controls(self.texts)
        self.assertEqual(len(checks), 10)
        for check in checks:
            key = {"590": "ia", "217": "af", "584": "vda", "836": "pl"}[check["change"].split()[1]]
            for side, field in (("before", "old"), ("after", "new")):
                with self.subTest(change=check["change"], side=side):
                    edition = key + "-" + side
                    quote = check[field]
                    cited = " ".join(self.pages[edition][n] for n in check[side])
                    self.assertEqual(cited.count(quote), 1)
                    self.assertEqual(self.texts[edition].count(quote), 1)
                    missing = dict(self.texts)
                    missing[edition] = missing[edition].replace(quote, " ", 1)
                    with self.assertRaisesRegex(ValueError, "Versions not separated"):
                        controls.controls(missing)
                    conflated = dict(self.texts)
                    conflated[edition] += " " + check["new" if field == "old" else "old"]
                    with self.assertRaisesRegex(ValueError, "Versions not separated"):
                        controls.controls(conflated)

    def test_entire_text_inserted_or_substituted(self):
        # Compare the whole quotation from the statement, including headings.
        # PL5's new PL 15A continues beyond the short marker on page 1,355.
        for key, paper, pins in [
            ("ia", "hc590", {"IA2": (1208, 1209), "IA3": (1209,)}),
            ("af", "hc217", {"HMAF2": (315,), "HMAF5": (321,), "HMAF6": (321, 322), "HMAF7": (322,)}),
            ("vda", "hc584", {"VDA5": (1314,)}),
            ("pl", "hc836", {"PL5": (1355, 1356)}),
        ]:
            text = " ".join(Blocks(body(paper)).amendments)
            for label, pages in pins.items():
                with self.subTest(change=label):
                    anchor = f"APP {label}. "
                    self.assertEqual(text.count(anchor), 1)
                    instruction = text.split(anchor)[1].split("APP ", 1)[0]
                    words, = re.findall(r"(?:insert|substitute): “([^”]+)”", instruction)
                    self.assertNotIn(words, self.texts[key + "-before"])
                    after = " ".join(self.pages[key + "-after"][p] for p in pages)
                    self.assertEqual(after.count(words), 1)

    def test_two_spelling_instructions_make_three_replacements(self):
        body_text = " ".join(Blocks(body("hc217")).amendments)
        for code, subparagraph in [("HMAF3", "a"), ("HMAF4", "c")]:
            self.assertIn(f'APP {code}. In AF 17.1({subparagraph}), for “dependant” substitute “dependent”.',
                          body_text)
        def paragraph(edition):
            return self.texts[edition].split("AF 17.1. ")[1].split("AF 17.2.")[0]
        before = paragraph("af-before")
        # Keep the remaining 'dependant' in (b), including its cross-reference to (a).
        a, rest = before.split("; (b) ")
        b, c = rest.split("; (c) ")
        self.assertEqual([v.count("dependant") for v in (a, b, c)], [2, 1, 1])
        self.assertEqual(a.replace("dependant", "dependent") + "; (b) " + b + "; (c) " +
                         c.replace("dependant", "dependent"), paragraph("af-after"))

    def test_edition_identity_and_page_number(self):
        index = snapshot("controls/archive.json")
        rows = index["links"]["documents"]
        row, = [r for r in rows if r["title"].endswith("8 October 2024 to 8 October 2024")]
        self.assertIn(("af-after", row["base_path"]), list(applied.select(index)))
        with self.assertRaisesRegex(ValueError, "Withdrawn edition"):
            row["withdrawn"] = True
            list(applied.select(index))
        row["withdrawn"] = False
        with self.assertRaises(ValueError):
            rows.append(row.copy())
            list(applied.select(index))
        changed = deepcopy(self.images["vda-before"])
        changed["pages"]["1323"] = changed["pages"]["1323"].replace("Page 1323", "Page 1324", 1)
        with self.assertRaisesRegex(ValueError, "printed page"):
            controls.extract_page(changed, 1323)

    def test_corrupt_capture_and_receipt(self):
        row = json.loads((controls.SITE / "practice.json").read_bytes())["updates.html"]
        source = (controls.SITE / row["file"]).read_bytes()
        data = gzip.decompress(source)
        self.assertEqual(sha256(data).hexdigest(), row["sha256"])
        with TemporaryDirectory() as location:
            folder = Path(location)
            path = folder / row["file"]
            path.write_bytes(source)
            self.assertEqual(controls.raw(row, folder, controls.UPDATES), data)
            for change in ({"url": controls.GUIDE}, {"http": 404}, {"file": "../" + path.name},
                           {"bytes": len(data) - 1}, {"sha256": "0" * 64}):
                with self.subTest(change=change), self.assertRaises(ValueError):
                    controls.raw({**row, **change}, folder, controls.UPDATES)
            modified = data[:-1] + bytes([data[-1] ^ 1])
            path.write_bytes(gzip.compress(modified))
            with self.assertRaisesRegex(ValueError, "Changed bytes"):
                controls.raw(row, folder, controls.UPDATES)

    def test_protocol_digest_is_checked_before_replay(self):
        with TemporaryDirectory() as location, patch.object(verify, "HERE", Path(location)):
            (verify.HERE / "protocol.md").write_bytes((HERE / "protocol.md").read_bytes() + b" ")
            with self.assertRaisesRegex(ValueError, "Recheck protocol"):
                verify.rebuild()


if __name__ == "__main__":
    unittest.main()
