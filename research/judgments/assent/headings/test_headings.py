"""Adverse controls for Court bylines. All changes to evidence stay in memory."""

from copy import deepcopy
import csv
import json
import lzma
import re
import unittest

from bylines import HERE, STUDY, analyse, digest, rebuild, roles, run, sources
from pins import check_pin, crosscheck, subdivision
from read_html import Structure, audit_markup, reduce_byline, reduce_html
from verify import check_later, compare, counts, verify


def example(body):
    """Use one linked judge, one unlinked judge and a second unlinked name."""
    raw = (
        '<article id="article"><p id="case-id">UKSC/2024/0001</p>'
        '<p id="neutral-citation-number">[2024] UKSC 1</p>'
        '<p id="judgment-date">3 February 2024</p><h3 id="justices">Justices</h3>'
        '<a href="/justices/lord-reed">Lord Reed</a><span>Lady Rose</span>'
        '<div>Lord Sales</div><h3 id="judgment-details">Judgment details</h3>'
        + body + '</article>'
    ).encode()
    parsed = Structure()
    parsed.feed(raw.decode())
    parsed.close()
    source = dict(receipt=dict(sha256=digest(raw)), citation="[2024] UKSC 1",
                  case="UKSC/2024/0001", blocks=len(parsed.lines),
                  sha256=digest(" ".join(parsed.lines).encode()))
    return raw, source


class MarkupTests(unittest.TestCase):
    def test_names_joiners_and_silence(self):
        raw, source = example(
            "<p><b>THE COURT ORDERED that something be done.</b></p>"
            "<p><b>Lord Reed (with whom Lady Rose agrees):</b></p>"
            "<h4>1. Introduction</h4><p>1. A short reason.</p>"
        )
        evidence = reduce_html(raw, source)
        case, locations = analyse("fixture", evidence)
        self.assertEqual(case["panel"], ["Lord Reed", "Lady Rose", "Lord Sales"])
        self.assertEqual(case["bylines"][0]["agree"], ["Lady Rose"])
        self.assertEqual(case["unassigned"], ["Lord Sales"])
        self.assertEqual(locations, {1: 4})
        self.assertNotIn("short reason", json.dumps(evidence))

    def test_court_does_not_imply_individual_signatures(self):
        evidence = reduce_html(*example("<h3>JUDGMENT OF THE COURT:</h3><p>1. Example</p>"))
        case, _ = analyse("fixture", evidence)
        self.assertEqual(case["unassigned"], case["panel"])
        self.assertTrue(case["bylines"][0]["court"])
        self.assertFalse(case["bylines"][0]["authors"])

    def test_joint_authorship_is_separate_from_agreement(self):
        byline = roles("j and j (with whom j agrees):", ["a", "b", "c"])
        self.assertEqual(byline["authors"], ["a", "b"])
        self.assertEqual(byline["agree"], ["c"])
        self.assertEqual(roles("j, j and j:", ["a", "b", "c"])["agree"], [])

    def test_qualifications_never_become_unconditional_agreement(self):
        for limit in ("in part", "as to the result"):
            row = roles(f"j (with whom j agrees {limit}):", ["a", "b"])
            self.assertEqual((row["agree"], row["qualified"]), ([], ["b"]))
        with self.assertRaisesRegex(ValueError, "qualification"):
            roles("j (with whom j agrees except on issue 2):", ["a", "b"])

    def test_appeal_specific_label_is_redacted_and_retained(self):
        sig, people = reduce_byline("LORD REED (DISSENTING ON THE EXAMPLE APPEAL):", ["Lord Reed"])
        self.assertNotIn("example", sig)
        self.assertEqual(people, [1])
        self.assertTrue(roles(sig, ["Lord Reed"])["dissent"])
        self.assertIn("one appeal", roles(sig, ["Lord Reed"])["notes"][0])

    def test_unexpected_or_repeated_name(self):
        with self.assertRaisesRegex(ValueError, "absent"):
            reduce_byline("LORD REED (with whom Lord Sales agrees)", ["Lord Reed"])
        with self.assertRaisesRegex(ValueError, "Repeated name"):
            reduce_byline("LORD REED (with whom Lord Reed agrees)", ["Lord Reed"])
        with self.assertRaisesRegex(ValueError, "Unrecognised"):
            reduce_byline("LORD REED AND LORD EXAMPLE:", ["Lord Reed"])

    def test_unstyled_byline_is_detected_by_the_second_pass(self):
        with self.assertRaisesRegex(ValueError, "set or sequence"):
            reduce_html(*example("<p>Lady Rose:</p><p>1. Example.</p>"))

    def test_alternate_parser_detects_changed_roles_at_an_unchanged_digest(self):
        raw, source = example("<h3>LORD REED (with whom Lord Sales agrees)</h3><p>1. X.</p>")
        evidence = reduce_html(raw, source)
        evidence["bylines"][0][4].reverse()
        with self.assertRaisesRegex(ValueError, "name or role"):
            audit_markup(raw, evidence["panel"], evidence["bylines"])

    def test_originals_must_match_receipt_and_normalised_body(self):
        raw, row = example("<h4>LORD SALES:</h4><p>1. One.</p>")
        with self.assertRaisesRegex(ValueError, "Original bytes"):
            reduce_html(raw + b" ", row)
        row["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "Normalised body"):
            reduce_html(raw, row)

    def test_ambiguous_quotation_refuses_to_choose(self):
        with self.assertRaisesRegex(ValueError, "Ambiguous"):
            run([(2, 1), (3, 2), (4, 3), (5, 2), (6, 3), (7, 4)], 0)


class RegisterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = json.loads((STUDY / "readings.json").read_bytes())["pages"]
        cls.groups = sources(cls.pages)
        cls.markers = json.loads(lzma.decompress((HERE / "markers.json.xz").read_bytes()))
        cls.cases, cls.locations = rebuild(cls.groups, cls.markers)
        with (HERE / "later.tsv").open(encoding="utf-8", newline="") as source:
            cls.later = list(csv.DictReader(source, delimiter="\t"))

    def test_verified_release(self):
        self.assertEqual(verify()["named_agreements"], 430)
        self.assertEqual(crosscheck(self.groups, self.cases, self.locations)["all"], 391)

    def test_panel_and_block_coverage_in_every_edition(self):
        for url, evidence in self.markers.items():
            citation = next(k for k, group in self.groups.items() if url in group)
            case, positions = analyse(citation, evidence)
            appearances = [n for b in case["bylines"] for role in ("authors", "agree", "qualified")
                           for n in b[role]]
            self.assertEqual(set(appearances), set(case["panel"]))
            self.assertEqual(set(positions), set(range(1, case["bylines"][-1]["last"] + 1)))
            intervals = [(b["heading"], b["text_end"]) for b in case["bylines"]]
            intervals += [(first, last) for first, last, _ in case["omitted"]]
            blocks = [n for first, last in sorted(intervals) for n in range(first, last + 1)]
            self.assertEqual(blocks, list(range(1, evidence["blocks"] + 1)))

    def test_guide_links_refer_to_the_right_citations(self):
        guide = (HERE / "README.md").read_text(encoding="utf-8").replace("\\", "")
        matches = re.findall(r"\[(\[20\d\d\] UKSC \d+)[^\]]*\]\((https://[^)]+)\)", guide)
        self.assertGreaterEqual(len(matches), 14)
        for key, url in matches:
            self.assertIn(url, self.cases[key]["editions"])
        for url in re.findall(r"\]\((https://[^)]+)\)", guide):
            self.assertIn(url, self.markers)

    def test_duplicate_or_missing_url(self):
        with self.assertRaisesRegex(ValueError, "Duplicate URL"):
            sources(self.pages + self.pages[:1])
        missing = dict(self.markers)
        missing.pop(next(iter(missing)))
        with self.assertRaisesRegex(ValueError, "Edition coverage"):
            rebuild(self.groups, missing)

    def test_date_filter_and_valid_suffix(self):
        self.assertNotIn("[2026] UKSC 39", self.groups)
        self.assertTrue(any(url.endswith("-a") for url in self.groups["[2026] UKSC 27"]))
        p = deepcopy(self.pages[0])
        p["citation"] = "[2026] UKSC 99"
        p["handed"] = "2026-12-01"
        self.assertIn(p["citation"], sources([p]))
        p["handed"] = "2026-12-02"
        self.assertEqual(sources([p]), {})

    def test_reciprocal_joining_and_duplicate_476(self):
        case = self.cases["[2024] UKSC 36"]
        first, second = case["bylines"]
        self.assertEqual(case["repeated"], case["panel"])
        self.assertIn("Lord Reed", first["agree"])
        self.assertIn("Lord Kitchin", second["agree"])
        self.assertEqual((first["last"], first["text_end"], first["end"]), (475, 891, 992))
        self.assertEqual(self.locations[case["url"]][476], 994)
        self.assertIn([894, 476], self.markers[case["url"]]["numbers"])
        self.assertEqual(self.markers[case["url"]]["other"], [4, 83])

    def test_competing_labels_are_resolved_individually(self):
        for citation, number, block in [
            ("[2024] UKSC 9", 11, 35), ("[2025] UKSC 15", 1, 4), ("[2026] UKSC 16", 4, 14)
        ]:
            self.assertEqual(self.locations[self.cases[citation]["url"]][number], block)
        self.assertEqual(self.cases["[2024] UKSC 4"]["bylines"][0]["last"], 149)

    def test_unlabelled_is_not_dissent_and_joint_dissent_is_not_agreement(self):
        for b in self.cases["[2024] UKSC 24"]["bylines"][1:]:
            self.assertFalse(b["dissent"] or b["concurring"] or b["agree"])
        joint = self.cases["[2025] UKSC 27"]["bylines"][1]
        self.assertEqual(joint["authors"], ["Lord Richards", "Sir Declan Morgan"])
        self.assertTrue(joint["dissent"])
        self.assertFalse(joint["agree"])

    def test_missing_paragraph_does_not_shorten_opinion(self):
        key = "[2026] UKSC 5"
        markers = deepcopy(self.markers[self.cases[key]["url"]])
        markers["numbers"].remove([239, 152])
        with self.assertRaisesRegex(ValueError, "No consecutive"):
            analyse(key, markers)

    def test_variant_needs_its_own_locations(self):
        case = self.cases["[2025] UKSC 29"]
        first, second = map(self.locations.get, case["editions"])
        self.assertEqual(first[211], second[211])
        self.assertEqual((first[212], second[212]), (389, 388))
        self.assertEqual(first[235] - second[235], 1)
        changed = dict(self.markers)
        url = case["editions"][1]
        changed[url] = deepcopy(changed[url])
        changed[url]["bylines"][0][-1].reverse()
        with self.assertRaisesRegex(ValueError, "Different panel or bylines"):
            rebuild(self.groups, changed)

    def test_swapping_author_and_joiner_preserves_totals_but_fails_replay(self):
        changed = deepcopy(self.cases)
        first = changed["[2024] UKSC 2"]["bylines"][0]
        first["authors"][0], first["agree"][0] = first["agree"][0], first["authors"][0]
        self.assertEqual(counts(list(changed.values())), counts(list(self.cases.values())))
        with self.assertRaisesRegex(ValueError, "Different register"):
            compare(changed, (HERE / "register.json").read_bytes(), "register")

    def test_later_readings_require_matching_author_and_paragraph(self):
        for field, value in [("authors", "Lady Rose"), ("paragraphs", "143"), ("blocks", "213")]:
            rows = deepcopy(self.later)
            rows[0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                check_later(rows, self.cases, self.locations)

    def test_pin_checks_distinguish_an_adjacent_heading_and_a_quotation(self):
        bounds = [dict(heading=1, first=1, last=2, text_end=6)]
        positions = {1: 2, 2: 6}
        hit = dict(block=5, family="depart")
        check_pin("depart@h2", hit, bounds, positions)
        for pin in ["depart@2", "depart@h1", "wrong@h2"]:
            with self.assertRaises(ValueError):
                check_pin(pin, hit, bounds, positions)
        self.assertEqual(subdivision(["(v) Example", "“Further text”"]), "v")
        self.assertEqual(subdivision(["e .Example"]), "e")
        self.assertEqual(subdivision(["Ground 3: Example"]), "G3")


if __name__ == "__main__":
    unittest.main()
