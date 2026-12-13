"""Check selection, relationships, legal controls and deliberately corrupted copies."""
from __future__ import annotations

from collections import Counter, defaultdict
from copy import deepcopy
import gzip
from hashlib import sha256
import json
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

import records as rec
import substitutions as sub
import verify


class Register(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.results = json.loads(verify.OUT.read_bytes())
        cls.rows = cls.results["notices"]
        cls.expected = rec.frozen("audit.json")["target_notices"]
        cls.comparison = rec.frozen("results.json")["rows"]
        cls.manifest = rec.frozen("evidence/manifest.json")
        cls.readings = [r for name in rec.DIGESTS if name.endswith("/readings.json") for r in rec.frozen(name)]

    def test_saved_register(self):
        self.assertEqual(verify.serial(verify.verify()), verify.OUT.read_bytes())

    def test_separate_census_from_all_250_raw_responses(self):
        # Traverse the explicit paths independently of records.screen, down to
        # direct children and the endpoints of a range. A parent URI is too broad.
        censuses = []
        for day in rec.DATES:
            hits, by_id, by_uri = [], defaultdict(set), Counter()
            for row in self.comparison:
                base = row["after_url"].split("/")[3:-1]
                locator = "/".join(base)
                filename = self.manifest[locator + "/" + day]["file"]
                xml = gzip.decompress((rec.CHANGES / "evidence" / filename).read_bytes())
                doc = ET.fromstring(xml)
                for change in doc.findall(".//{*}UnappliedEffect"):
                    uri, key = change.get("URI"), change.get("EffectId")
                    by_uri[uri] += 1
                    by_id[key].add(uri)
                    refs = change.findall("{*}AffectedProvisions/{*}Section")
                    refs += change.findall("{*}AffectedProvisions/{*}SectionRange/{*}Section")
                    if any(r.get("URI").split("/id/")[1].split("/")[:len(base)] == base for r in refs):
                        hits.append((key, locator))
            self.assertEqual(sum(by_uri.values()), 1150)
            self.assertEqual(len(by_uri), 480)
            self.assertEqual(Counter(map(len, by_id.values())), {1: 470, 2: 5})
            self.assertEqual(hits, [(e["id"], e["locator"]) for e in self.expected])
            censuses.append((hits, by_id, by_uri))
        self.assertEqual(*censuses)

    def test_preserve_every_field(self):
        for earlier, new in zip(self.expected, self.rows, strict=True):
            self.assertEqual(earlier, {key: new[key] for key in earlier})
            self.assertEqual(new["effect_uri"], rec.ID + "effect/" + new["id"])
        self.assertEqual(self.rows[7]["in_force"][1]["Qualification"], "wholly in force")
        self.assertEqual(self.rows[7]["references"]["CommencingProvisions"][0]["text"], "art. 3(e)")
        self.assertNotIn("Applied", self.rows[2]["in_force"][0])
        self.assertEqual(self.rows[2]["in_force"][0]["OtherQualification"], "Sch. 1 para. 35")
        self.assertIn("revoked", self.rows[17]["publisher"]["Notes"])
        self.assertIn("2026/746", self.rows[20]["publisher"]["AppendedCommentary"])

    def test_labels_and_dates_are_separate(self):
        dated = {r["ordinal"] for r in self.rows if any("Date" in f for f in r["in_force"])}
        future = {r["ordinal"] for r in self.rows if any(f.get("Prospective") == "true" for f in r["in_force"])}
        self.assertEqual(dated & future, {8})
        self.assertEqual((len(dated), len(future), len(dated | future)), (9, 15, 23))
        self.assertEqual({r["ordinal"] for r in self.rows if r["modified"][:10] > "2025-01-01"},
                         {1, 2, 3, 4, 6, 11, 13, 14, 15, 16, 17, 21, 22, 23})

    def test_target_boundary_and_nested_endpoint(self):
        node = ET.Element(rec.M + "UnappliedEffect")
        targets = ET.SubElement(node, rec.M + "AffectedProvisions")
        host = "ukpga/1997/12/section/2"
        candidate = ET.SubElement(targets, rec.M + "Section", URI=rec.ID + host + "0")
        ET.SubElement(ET.SubElement(node, rec.M + "AffectingProvisions"), rec.M + "Section", URI=rec.ID + host)
        self.assertEqual(rec.target_refs(node, host), [])
        limits = ET.SubElement(targets, rec.M + "SectionRange")
        endpoint = ET.SubElement(limits, rec.M + "Section", URI=rec.ID + host + "/8")
        self.assertEqual(rec.target_refs(node, host), [endpoint])
        candidate.set("URI", rec.ID + host)
        self.assertEqual(rec.target_refs(node, host), [candidate, endpoint])
        self.assertEqual([r["Ref"] for r in self.rows[11]["endpoints"]], ["section-2-6", "section-2-8"])
        self.assertEqual([r["Ref"] for r in self.rows[22]["endpoints"]], ["regulation-5-4-ba", "regulation-5-4-bc"])

    def test_anchor_found_at_parent_is_not_the_endpoint(self):
        for index in (8, 10, 22, 23):
            for ref in self.rows[index - 1]["endpoints"]:
                self.assertIn("FoundRef", ref)
                self.assertNotEqual(ref["FoundRef"], ref["Ref"])
                self.assertFalse(ref["earlier"] or ref["later"])
        for row in self.rows[17:20]:
            self.assertTrue(row["endpoints"][0]["earlier"])
            self.assertFalse(row["endpoints"][0]["later"])
        self.assertEqual(self.rows[7]["endpoints"], self.rows[9]["endpoints"])

    def test_target_alias_does_not_replace_the_named_uri(self):
        root = ET.fromstring('<root><p id="section-2-8" IdURI="a"/></root>')
        self.assertTrue(rec.point(root, {"Ref": "section-2-8", "URI": "a"}))
        with self.assertRaises(ValueError):
            rec.point(root, {"Ref": "section-2-8", "URI": "b"})

    def test_loss_or_reorder_in_either_sequence_is_rejected(self):
        root = ET.Element("root")
        e = ET.SubElement(root, rec.M + "UnappliedEffect", EffectId="one")
        f = ET.SubElement(e, rec.M + "InForce", Date="2014-04-06", Qualification="wholly in force")
        f.text = "kept"
        ET.SubElement(root, rec.M + "UnappliedEffect", EffectId="two")
        for mode in ("flag", "text", "order", "extra"):
            with self.subTest(mode=mode):
                other = deepcopy(root)
                if mode == "flag":
                    del other[0][0].attrib["Qualification"]
                elif mode == "text":
                    other[0][0].text = "another"
                elif mode == "order":
                    other[:] = other[::-1]
                else:
                    other.append(deepcopy(other[0]))
                with self.assertRaises(ValueError):
                    rec.paired(root, other)

    def test_input_identity(self):
        address = next(iter(self.manifest))
        for key, replacement in [("url", "https://example.org"), ("sha256", "0" * 64),
                                 ("observed", "2025-01-01T00:00:00+00:00"), ("http", 404)]:
            record = dict(self.manifest[address])
            record[key] = replacement
            with self.subTest(key=key), self.assertRaises(ValueError):
                rec.read_xml("evidence", {address: record}, address)

    def test_all_sources_are_grouped_and_bidirectional(self):
        lookup = {g["ordinals"][0]: g for g in self.results["readings"]}
        self.assertEqual(len(lookup), 14)
        for first, group in lookup.items():
            members = [n for n in self.rows if n["reading"] == first]
            self.assertEqual([n["ordinal"] for n in members], group["ordinals"])
            self.assertEqual(len({n["authority"] for n in members}), 1)
            for related in group["related"]:
                self.assertIn(first, lookup[related]["related"])
        self.assertEqual(lookup[18]["related"], [21])
        self.assertEqual(lookup[8]["related"], [7, 9])

    def test_reject_omission_duplicate_or_spurious_merger(self):
        for operation in ("drop", "repeat", "merge", "remove test", "remove source"):
            groups = sorted(deepcopy(self.readings), key=lambda g: g["ordinals"][0])
            if operation == "drop":
                groups.pop()
            elif operation == "repeat":
                groups.append(groups[0])
            elif operation == "merge":
                groups[0]["ordinals"].extend(groups.pop(1)["ordinals"])
            elif operation == "remove test":
                groups[0]["test"] = ""
            else:
                groups[0]["sources"] = groups[0]["sources"][:1]
            with self.subTest(operation=operation), self.assertRaises(ValueError):
                verify.join(self.rows, groups)

    def test_no_silent_swap_of_an_effect(self):
        rows = deepcopy(self.rows)
        rows[1]["authority"] = rows[2]["authority"]
        with self.assertRaises(ValueError):
            verify.join(rows, self.readings)

    def test_five_substitutions_do_not_have_one_answer(self):
        matches = self.results["contrasts"]["examples"]
        self.assertEqual([m["ordinal"] for m in matches], [1, 2, 11, 16, 17])
        signatures = set()
        for m in matches:
            row = self.rows[m["ordinal"] - 1]
            signatures.add((row["type"], row["requires_applied"], json.dumps(row["in_force"])))
            self.assertEqual(m["earlier_sha256"], m["later_sha256"])
            self.assertEqual(m["earlier_words"], m["later_words"])
            self.assertEqual(sha256(m["later_words"].encode()).hexdigest(), m["later_sha256"])
            change, = m["replacements"]
            self.assertEqual(m["earlier_words"].count(change["old"]), 1)
            self.assertNotIn(change["new"], m["earlier_words"])
        self.assertEqual(len(signatures), 1)
        # Conditional on the separate legal readings, a rule with only this input
        # cannot distinguish the tax and environmental pairs. Leave #11 open.
        apply = {1: False, 2: False, 16: True, 17: True}
        for answer in (False, True):
            self.assertEqual(sum(answer != expected for expected in apply.values()), 2)
        control = self.results["contrasts"]["control"]
        self.assertNotEqual(control["earlier_sha256"], control["later_sha256"])
        words = control["earlier_words"]
        for change in control["replacements"]:
            words = words.replace(change["old"], change["new"])
        self.assertEqual(words, control["later_words"])
        self.assertEqual(len(control["replacements"]), 2)

    def test_late_assessment_is_a_separate_destination(self):
        p = sub.extract.source("ukpga/2017/32/schedule/14/paragraph/23/enacted")
        real = sub.extract.source
        clone = deepcopy(p)
        t = rec.lookup(clone, "schedule-14-paragraph-23-3").find(".//" + rec.L + "Text")
        t.text = t.text.replace("(4A)(a)", "(1)(a)")
        with patch.object(sub.extract, "source", side_effect=lambda key: clone if key.endswith(
                "schedule/14/paragraph/23/enacted") else real(key)), self.assertRaisesRegex(ValueError, "tax direction"):
            sub.payment_checks()

    def test_partial_or_extra_writing_fails_the_comparison(self):
        key = "uksi/2004/3391/regulation/13"
        pair = [rec.read_xml("evidence", self.manifest, key + "/" + day) for day in rec.DATES]
        for count in (0, 1, 2):
            altered = deepcopy(pair)
            for member in altered[:count]:
                t = rec.lookup(member, "regulation-13-6").find(".//" + rec.L + "Text")
                t.text = "Extra wording. " + (t.text or "")
            if count == 1:
                with self.assertRaises(ValueError):
                    sub.information_check(altered)
            else:
                self.assertEqual(sub.information_check(altered)[1]["later_text"], "instructed")
        selection = sub.information_check(pair)[1]
        one_edit = [(v["old"], v["new"]) for v in selection["replacements"]][:1]
        with self.assertRaises(ValueError):
            sub.compare(pair, "regulation-13-6", one_edit, changed=True)

    def test_background_does_not_spill_into_legal_counts(self):
        controls = self.results["controls"]
        self.assertTrue(all(x["target"] == "Table of Contents" and len(x["records"]) == 2
                            for x in controls["repeated_ids"]))
        self.assertEqual({u["modified"] for u in controls["late"]}, {"2026-12-07"})
        self.assertFalse({u["uri"] for u in controls["late"]} & {v["effect_uri"] for v in self.rows})
        self.assertEqual(controls["effect_uris"] - controls["effect_ids"], 5)


if __name__ == "__main__":
    unittest.main()
