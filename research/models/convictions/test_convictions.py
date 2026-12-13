"""Offline comparison of evidence, public examples and all labelled model outputs."""
from collections import Counter
from copy import deepcopy
from datetime import date
import gzip
from hashlib import sha256
from itertools import combinations_with_replacement, product
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
# Run both as a single file and under unittest discovery without claiming the
# other studies' short module names or leaving a modified import path behind.
with patch.dict(sys.modules), patch.object(sys, "path", [str(HERE), *sys.path]):
    for key in ("collect", "capture", "records", "replay", "verify"):
        sys.modules.pop(key, None)
    import records
    import replay
    import verify

WHOLE = "ukpga/2020/17/2025-01-01"
ADULT = "uksi/2012/1696/2025-01-01"
ORDERS = ("uksi/2019/985/made", "uksi/2020/310/made", "uksi/2022/584/made")


def read(name):
    return json.loads((HERE / name).read_text(encoding="utf-8"))


def part(root, name):
    item, = root.findall(f".//*[@id='{name}']")
    return item


def replace_text(node, original, revised):
    hits = [(child, attr) for child in node.iter() for attr in ("text", "tail")
            if original in (getattr(child, attr) or "")]
    if len(hits) != 1:
        raise AssertionError((original, len(hits)))
    child, attr = hits[0]
    setattr(child, attr, getattr(child, attr).replace(original, revised))


class SourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.docs = dict(records.read_evidence(HERE / "evidence", records.LOCATORS, True))
        cls.docs.update(records.read_evidence(records.RESEARCH / "changes/evidence", records.SHARED))
        cls.docs[WHOLE] = records.checked_xml(
            ROOT / "data/raw/ukpga-2020-17.xml.gz", WHOLE, records.ACT_HASH
        )

    def edited(self, *keys):
        return {**self.docs, **{key: deepcopy(self.docs[key]) for key in keys}}

    def test_article_links_reach_the_retained_versions_and_anchors(self):
        essay = (HERE / "essay.md").read_text(encoding="utf-8")
        cited = set()
        for link in essay.split("](")[1:]:
            url = urlsplit(link.partition(")")[0])
            if not url.netloc.endswith("legislation.gov.uk"):
                continue
            self.assertEqual((url.scheme, url.netloc, url.query), ("https", "www.legislation.gov.uk", ""))
            locator = url.path.strip("/")
            self.assertIn(locator, self.docs)
            if url.fragment:
                part(self.docs[locator], url.fragment)
            cited.add(locator)
        self.assertEqual(cited, set(read("results.json")["sources"]["selected_provisions"]))

    def test_wrong_version_with_matching_byte_hash(self):
        key = ORDERS[0]
        copy = deepcopy(self.docs[key])
        copy.set("DocumentURI", copy.get("DocumentURI").replace("/made", "/2025-01-01"))
        raw = ET.tostring(copy)
        with TemporaryDirectory() as directory:
            path = Path(directory) / "wrong-version.xml.gz"
            path.write_bytes(gzip.compress(raw))
            with self.assertRaisesRegex(ValueError, "Different target"):
                records.checked_xml(path, key, sha256(raw).hexdigest())

    def test_shared_digest_cannot_be_substituted_with_its_receipt(self):
        key = records.SHARED[1]
        row = json.loads((records.RESEARCH / "changes/evidence/manifest.json").read_text())[key]
        row["sha256"] = "a" * 64
        with TemporaryDirectory() as directory:
            base = Path(directory)
            (base / "manifest.json").write_text(json.dumps({key: row}))
            with self.assertRaisesRegex(ValueError, "Shared capture differs"):
                list(records.read_evidence(base, (key,)))

    def test_unchanged_paragraphs_do_not_excuse_reversed_continuation(self):
        fragment = records.SHARED[0]
        docs = self.edited(fragment, WHOLE)
        for key in (fragment, WHOLE):
            replace_text(part(docs[key], "section-2-2"), "continues on and after", "ceases on and after")
        with self.assertRaisesRegex(ValueError, "continues on and after"):
            records.project(docs)

    def test_whole_act_and_fragment_must_agree(self):
        key = "ukpga/2020/17/section/42/2025-01-01"
        docs = self.edited(key)
        replace_text(part(docs[key], "section-42-5-a"), "absolutely", "conditionally")
        with self.assertRaisesRegex(ValueError, "Whole Act and fragment differ at section-42"):
            records.project(docs)

    def test_schedule_and_regulations_are_different_exception_routes(self):
        key = records.SHARED[1]
        docs = self.edited(key)
        replace_text(part(docs[key], "section-1-5-a"), "Schedule 1", "Schedule 2")
        with self.assertRaisesRegex(ValueError, "section-1-5-a"):
            records.project(docs)
        key = records.SHARED[2]
        docs = self.edited(key)
        part(docs[key], "schedule-1-paragraph-6").tail = "S.I. 2020/310"
        with self.assertRaisesRegex(ValueError, "exception routes"):
            records.project(docs)
        key = "uksi/2020/1081/made"
        docs = self.edited(key)
        replace_text(part(docs[key], "regulation-2"), "does not affect", "does affect")
        with self.assertRaisesRegex(ValueError, "does not affect"):
            records.project(docs)

    def test_reversed_savings_preamble_with_both_limbs_intact(self):
        for key, kind in zip(ORDERS, ("article", "article", "regulation"), strict=True):
            docs = self.edited(key)
            replace_text(part(docs[key], kind + "-3"), "do not apply", "do apply")
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "do not apply"):
                records.project(docs)

    def test_multiple_offences_require_only_one_earlier_offence(self):
        key = ORDERS[2]
        docs = self.edited(key)
        replace_text(part(docs[key], "regulation-3-b"), "at least one of which", "each of which")
        with self.assertRaisesRegex(ValueError, "at least one of which"):
            records.project(docs)

    def test_dated_schedule_must_amend_the_adult_table(self):
        docs = self.edited(WHOLE)
        replace_text(part(docs[WHOLE], "schedule-24-paragraph-407-3"), "In Table 2", "In Table 3")
        with self.assertRaisesRegex(ValueError, "In Table 2"):
            records.project(docs)

    def test_age_at_each_offence_for_plural_disposals(self):
        docs = self.edited(ADULT)
        replace_text(part(docs[ADULT], "article-4-2"), "every one", "any one")
        with self.assertRaisesRegex(ValueError, "every one"):
            records.project(docs)

    def test_comparison_rows_by_table_and_disposal(self):
        for key, expected in zip((*ORDERS, ADULT), ((16, 21, 21), (17, 22, 22), (20, 26, 26), (20, 26, 26)),
                                 strict=True):
            texts = []
            for table in self.docs[key].findall(".//{*}Tabular"):
                row, = [tr for tr in table.findall(".//{*}tr") if "conditional discharge" in records.words(tr[0])]
                texts.append(records.words(row[1]))
            with self.subTest(key=key):
                self.assertEqual(texts, ["£" + str(p) for p in expected])
                self.assertEqual(records.rate(self.docs[key])["pounds"], expected[1])

    def test_other_tables_can_change_without_changing_the_adult_row(self):
        copy = deepcopy(self.docs[ORDERS[0]])
        youth, adult, organisation = copy.findall(".//{*}Tabular")
        for table in (youth, organisation):
            table.findall(".//{*}tr")[1][1].text = "£999"
        self.assertEqual(records.rate(copy)["pounds"], 21)
        adult.findall(".//{*}tr")[1][1].text = "£31"
        self.assertEqual(records.rate(copy)["pounds"], 31)

    def test_organisation_table_disguised_as_adult_table(self):
        copy = deepcopy(self.docs[ORDERS[1]])
        _, adult, organisation = copy.findall(".//{*}Tabular")
        adult[1], organisation[1] = organisation[1], adult[1]
        self.assertEqual(records.words(adult.findall(".//{*}tr")[1][1]), "£22")
        with self.assertRaisesRegex(ValueError, "adult table layout"):
            records.rate(copy)

    def test_wrong_currency_or_wrong_disposal(self):
        for index, text in ((1, "21"), (1, "£+21"), (0, "An expired conditional discharge")):
            copy = deepcopy(self.docs[ORDERS[0]])
            cell = copy.findall(".//{*}Tabular")[1].findall(".//{*}tr")[1][index]
            cell.clear()
            cell.text = text
            with self.subTest(text=text), self.assertRaisesRegex(ValueError, "disposal or currency"):
                records.rate(copy)

    def test_same_table_in_the_wrong_place(self):
        copy = deepcopy(self.docs[ORDERS[2]])
        block, = part(copy, "regulation-2").findall(".//{*}BlockAmendment")
        parent, = [n for n in copy.iter() if block in n]
        parent.remove(block)
        part(copy, "regulation-3").append(block)
        with self.assertRaisesRegex(ValueError, "schedule substitution"):
            records.rate(copy)


class Projections(unittest.TestCase):
    dates = ("20190628", "20200229", "20200413", "20200414", "20201201", "20220615", "20220616", "20250101")

    @classmethod
    def setUpClass(cls):
        cls.study = read("study.json")
        cls.schedules = read("results.json")["sources"]["schedules"]
        cls.counts, cls.transcript = replay.comparisons(cls.schedules)
        cls.program = (HERE / "Entries.lean").read_text()
        cls.statements = (HERE / "Statements.lean").read_text()

    def test_full_frozen_record(self):
        with patch.dict(sys.modules):
            self.assertEqual(verify.results(), read("results.json"))
        self.assertEqual(sha256(self.transcript.encode()).hexdigest(), self.counts["sha256"])

    def test_all_entry_inputs_including_unknown_and_inconsistent(self):
        # Independent outcome for every labelled row, including both deemed-date flags.
        hearings = ("20201130", "20201201", "20201202", "20250101")
        convictions = ("0", "19900209", *hearings, "20240229", "20250102")
        expected = {}
        for h, d, act, flag in product(hearings, convictions, ("offence", "sentence"), ("true", "false")):
            if h == "20201130":
                result = "outside"
            elif d == "0":
                result = "unknown"
            elif date.fromisoformat(d) > date.fromisoformat(h):
                result = "inconsistent"
            elif d in ("19900209", "20201130"):
                result = "saved-" + act
            else:
                result = "no-exclusion"
            expected[h, d, act, flag] = result
        actual = [row.split(",") for row in self.transcript.splitlines() if row.startswith("entry,")]
        self.assertEqual(len(actual), 128)
        for _, hearing, original, occasion, flag, before, after in actual:
            answer = expected.pop((hearing, original, occasion, flag))
            self.assertEqual((before, after), (answer, answer))
        self.assertFalse(expected)

    def test_every_ordered_group_against_nested_savings(self):
        # Use the two legal questions in reverse chronological order, without a minimum-version lookup.
        expected = {}
        for size in (1, 2, 3):
            for days in product(self.dates, repeat=size):
                version = 2
                if any(d < "20220616" for d in days):
                    version = 0 if any(d < "20200414" for d in days) else 1
                expected["/".join(days)] = (str(version), min(days))
        actual = [row.split(",") for row in self.transcript.splitlines() if row.startswith("group,")]
        self.assertEqual(len(actual), 584)
        for _, key, version, earliest in actual:
            self.assertEqual((version, earliest), expected.pop(key))
        self.assertFalse(expected)
        self.assertEqual(self.counts["entries"] + self.counts["groups"], len(self.transcript.splitlines()))

    def test_intervals_by_boundary_crossing(self):
        # An interval changes vintage iff at least one cut lies strictly after the lower bound and at
        # or before the upper bound. This includes point intervals and a leap day.
        cuts = ("20200414", "20220616")
        hist = Counter(sum(lo < cut <= hi for cut in cuts)
                       for lo, hi in combinations_with_replacement(self.dates, 2))
        self.assertEqual((sum(hist.values()), hist[0]), (36, 15))
        self.assertEqual((self.counts["intervals"], self.counts["stable"]), (sum(hist.values()), hist[0]))

    def test_article_table_uses_the_observed_order_amounts_and_date_ranges(self):
        essay = (HERE / "essay.md").read_text(encoding="utf-8")
        rows = [line.strip("|").split("|") for line in essay.splitlines() if line.startswith("| ") and "£" in line]
        periods = ("28 June 2019 to 13 April 2020", "14 April 2020 to 15 June 2022",
                   "16 June 2022 to 1 January 2025")
        for (period, amount, authority), interval, schedule in zip(rows, periods, self.schedules, strict=True):
            self.assertEqual(period.strip(), interval)
            self.assertEqual(amount.strip(), "£" + str(schedule["pounds"]))
            self.assertIn("](" + records.HOST + schedule["key"] + ")", authority)

    def test_one_missing_ordering_of_the_joint_example(self):
        dropped = "group,20200414/20200413,0,20200413\n"
        transcript = self.transcript.replace(dropped, "")
        with self.assertRaisesRegex(ValueError, "Same court, different days"):
            verify.public_examples(self.study, transcript, self.schedules)

    def test_same_versions_cannot_mask_wrong_amounts(self):
        for index in range(3):
            altered = deepcopy(self.schedules)
            altered[index]["pounds"] += 1
            self.assertEqual(replay.comparisons(altered)[1], self.transcript)
            with self.subTest(index=index), self.assertRaisesRegex(ValueError, "Example"):
                verify.public_examples(self.study, self.transcript, altered)

    def test_missing_example_or_swapped_facts(self):
        altered = deepcopy(self.study)
        altered["examples"].pop(2)
        with self.assertRaisesRegex(ValueError, "Example count"):
            verify.public_examples(altered, self.transcript, self.schedules)
        altered = deepcopy(self.study)
        altered["examples"][0]["facts"] = altered["examples"][1]["facts"]
        with self.assertRaisesRegex(ValueError, "The day before"):
            verify.public_examples(altered, self.transcript, self.schedules)

    def test_changed_occasion_deeming_or_interval_with_same_printed_result(self):
        for index, attr, old, new in (
            (0, "facts", "the sentence", "the offence"),
            (0, "facts", "must treat", "must not treat"),
            (1, "facts", "the offence", "the sentence"),
            (4, "reason", "16 to 17 June", "15 to 17 June"),
        ):
            altered = deepcopy(self.study)
            item = altered["examples"][index]
            self.assertEqual(item[attr].count(old), 1)
            item[attr] = item[attr].replace(old, new)
            with self.subTest(index=index, change=new), self.assertRaisesRegex(ValueError, "Example"):
                verify.public_examples(altered, self.transcript, self.schedules)

    def test_replaced_statement_reference_and_duplicate_claim(self):
        with self.assertRaisesRegex(ValueError, "Unmatched claim"):
            verify.check_claims(self.program, self.statements.replace("interval_exact", "monotone"), self.study)
        bad = deepcopy(self.study)
        bad["claims"][-1] = bad["claims"][0]
        with self.assertRaisesRegex(ValueError, "Unmatched claim"):
            verify.check_claims(self.program, self.statements, bad)

    def test_all_witnesses_require_opposite_conclusions(self):
        program = verify.witness_program(self.program)
        self.assertEqual(len(replay.MUTATIONS), 9)
        for index, (old, new, prop) in enumerate(replay.MUTATIONS.values()):
            wrong = prop.replace("Entry.", f"Wrong{index}.Entry.").replace("Charge.", f"Wrong{index}.Charge.")
            self.assertEqual(program.count(f"example : {prop} := by decide"), 1)
            self.assertEqual(program.count(f"example : ¬ ({wrong}) := by decide"), 1)
            self.assertNotEqual(old, new)

    def test_noop_and_unlocatable_mutations_are_rejected(self):
        name = next(iter(replay.MUTATIONS))
        old, new, prop = replay.MUTATIONS[name]
        for before, after, message in ((old, old, "Unchanged mutation"), ("absent source", new, "Mutation site")):
            with patch.dict(replay.MUTATIONS, {name: (before, after, prop)}), self.assertRaisesRegex(ValueError, message):
                verify.witness_program(self.program)

    def test_proofs_page_uses_the_five_examples_and_current_lean_locations(self):
        # Exercise the site's own projection, isolating this bundle from unrelated studies.
        with patch.dict(sys.modules), patch.object(sys, "path", [str(ROOT / "tools"), *sys.path]):
            for name in ("library", "proofs"):
                sys.modules.pop(name, None)
            import proofs
            with (patch.object(proofs, "BUNDLES", {"convictions": proofs.BUNDLES["convictions"]}),
                  patch.object(proofs, "DRAFTS", {"DR-SENT-01": proofs.DRAFTS["DR-SENT-01"]})):
                projected, = proofs.studies()
                self.assertEqual(proofs.programme(projected["chapter"]), self.program)
        self.assertEqual(projected["examples"], self.study["examples"])
        self.assertEqual(projected["source"], "Entries.lean")
        self.assertEqual(len({row["anchor"] for row in projected["claims"]}), 10)
        lines = self.program.splitlines()
        for row, saved in zip(projected["claims"], self.study["claims"], strict=True):
            self.assertEqual((row["name"], row["statement"]), (saved["name"], saved["statement"]))
            short = row["name"].rsplit(".", 1)[-1]
            start = row["line"] - 1
            self.assertTrue(lines[start].startswith("theorem " + short))
            header = " ".join("\n".join(lines[start:]).split(":= by", 1)[0].split())
            self.assertEqual(row["formal"], header)


if __name__ == "__main__":
    unittest.main()
