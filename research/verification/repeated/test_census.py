"""Synthetic controls and evidence checks. Run from the root with unittest discover."""

from copy import deepcopy
from hashlib import sha256
import json
import unittest
from xml.etree import ElementTree as ET

import census
import replay


def document(primary, extra=""):
    return (f'<Legislation xmlns="{census.LEG[1:-1]}" xmlns:x="{census.XHTML[1:-1]}">'
            f"<Primary>{primary}</Primary>{extra}</Legislation>").encode()


def provision(mark, key, text, level="P2", territory="", attrs=""):
    address = (f'id="{key}" IdURI="/id/{key}" DocumentURI="/{key}{territory}/2025-01-01"'
               if key else "")
    return (f'<{level} {address} {attrs}><Pnumber>{mark}</Pnumber>'
            f"<{level}para>{text}</{level}para></{level}>")


def section(children):
    return provision("1", "section", children, "P1")


def inspect(raw):
    record = census.scan(ET.fromstring(raw))
    replay.reread(raw, record)
    return record


class Census(unittest.TestCase):
    def test_same_mark_can_have_more_occurrences_than_same_id(self):
        raw = document(section(
            provision('a<CommentaryRef Ref="note">marker</CommentaryRef>', "a", "<Text>one</Text>")
            + provision("<Addition>a</Addition>", "a", "<Text>two</Text>")
            + provision("a", "an1", "<Text>three</Text>")),
            '<Commentaries><Commentary id="note"><Text>evidence</Text></Commentary></Commentaries>')
        result = inspect(raw)
        self.assertEqual(result["same_number"], [{"positions": [2, 3, 4], "p1": "one_p1", "ids": "partial"}])
        self.assertEqual(result["dated"][0]["positions"], [2, 3])
        self.assertEqual(result["nodes"][1]["same_number_siblings"], [3, 4])
        self.assertEqual(result["notes"], {"note": ["evidence"]})

    def test_marks_under_distinct_steps_are_not_siblings(self):
        def step(k):
            return (f"<P2group><Title>Step {k}</Title><P2para>"
                    + provision("b", "b", f"<Text>choice {k}</Text>", "P3")
                    + "</P2para></P2group>")
        result = inspect(document(section(step(1) + step(3))))
        self.assertFalse(result["same_number"])
        self.assertEqual(result["dated"][0]["relation"], "common_numbered_parent")
        self.assertEqual([n["heading"] for n in result["nodes"][1:]], ["Step 1", "Step 3"])

    def test_embedded_amendments_and_missing_ids(self):
        sample = provision("c", "", "<Text>copy</Text>", "P3")
        raw = document(section(
            provision("a", "a", "<Text>join<Emphasis>ed</Emphasis> "
                      "<FootnoteRef>ignored</FootnoteRef>tail</Text>"
                      + f"<BlockAmendment>{sample}{sample}</BlockAmendment>")
            + provision("b", "a", "<Text>. . .</Text>")
            + '<x:P3 id="a"/><P2><Pnumber><CommentaryRef Ref="x"/></Pnumber></P2>'))
        result = inspect(raw)
        self.assertEqual(result["counts"]["embedded"], 2)
        self.assertEqual(result["counts"]["empty_numbers"], 1)
        self.assertEqual(result["counts"]["repeated_id"], 1)
        self.assertEqual(result["same_number"][0]["ids"], "missing_id")
        self.assertEqual(result["nodes"][1]["opening"], "joined tail")
        self.assertEqual(result["nodes"][-1]["content"], "dots")
        self.assertFalse(result["dated"][0]["same_number"])

    def test_separate_table_p1s_under_one_outer_provision(self):
        def row(n):
            return f"<x:tr><x:td>{provision(n, 'cell', '', 'P1')}</x:td></x:tr>"

        raw = document(section(provision("2", "two", row("5") + row("6") + row("7"))))
        result = inspect(raw)
        self.assertEqual(result["dated"][0]["p1"], "different_p1")
        self.assertEqual(result["dated"][0]["relation"], "common_numbered_parent")
        self.assertEqual(result["counts"]["within_p1"], 0)
        self.assertEqual(result["nodes"][-1]["numbers"], ["1", "2", "7"])

    def test_absent_p1_is_not_a_common_owner(self):
        sample = provision("aa", "aa", "<Text>words</Text>", "P3")
        result = inspect(document(f"<P>{sample}</P><P>{sample}</P>"))
        self.assertEqual(result["dated"][0]["p1"], "no_p1")
        self.assertEqual(result["counts"]["within_p1"], 0)

    def test_variant_links_must_be_direct_and_unambiguous(self):
        def alternative(ref="v", description="S", duplicate=""):
            main = provision("1", "s", provision("b", "b", "", territory="/E"), "P1", "/E",
                             f'Concurrent="true" AltVersionRefs="{ref}" RestrictExtent="E"')
            version = provision("1", "s", provision("b", "b", "", territory="/S")
                                + provision("ba", "b", "", territory="/S"), "P1", "/S",
                                'Concurrent="true" AltVersionRefs="v" RestrictExtent="S"')
            return document(main, f'<Versions><Version id="v" Description="{description}">'
                            f"{version}</Version>{duplicate}</Versions>")
        result = inspect(alternative())
        self.assertEqual(result["counts"]["nodes"], 5)
        self.assertEqual(result["counts"]["linked_versions.mixed"], 1)
        self.assertEqual(result["counts"]["linked_versions.different_p1"], 1)
        self.assertEqual(result["counts"]["linked_locations"], 1)
        self.assertEqual(result["counts"]["linked_alternatives"], 1)
        self.assertEqual(result["counts"]["within_p1"], 1)
        self.assertEqual(result["dated"][0]["positions"], [4, 5])
        inventory = {"rows": [{"instrument": "test", "branches": [{"refs": ["v"]}, {"ref": "v"}]}]}
        counts = replay.compare_versions({"test": result}, inventory)
        self.assertEqual(counts, {"linked_locations": 1, "linked_alternatives": 1})
        inventory["rows"][0]["branches"][1]["ref"] = "changed"
        with self.assertRaisesRegex(ValueError, "Different versions"):
            replay.compare_versions({"test": result}, inventory)
        for raw in (alternative("missing"), alternative("v v"), alternative(description="W"),
                    alternative(duplicate='<Version id="v"/>')):
            with self.subTest(raw=raw):
                self.assertEqual(inspect(raw)["addresses"][0]["source"], "unresolved")

    def test_disagreement_between_address_partitions_requires_review(self):
        a = provision("1", "same", "")
        for other in (a.replace("/id/same", "/id/other"),
                      a.replace('id="same"', 'id="other"').replace("/id/same", "/id/other")):
            with self.assertRaises(ValueError):
                census.scan(ET.fromstring(document(section(a + other))))

    def test_wrong_digest_and_source_date(self):
        key = "test/1"
        item = {"id": key, "sha256": "bad", "source": f"https://www.legislation.gov.uk/{key}/2025-01-01/data.xml"}
        xml = document("").replace(b"<Legislation ", (
            f'<Legislation IdURI="{census.SITE}id/{key}" DocumentURI="{census.SITE}{key}/2024-12-31" ').encode())
        with self.assertRaisesRegex(ValueError, "Digest"):
            census.source(item, xml)
        item["sha256"] = sha256(xml).hexdigest()
        with self.assertRaisesRegex(ValueError, "date"):
            census.source(item, xml)

    def test_replay_rejects_mutations(self):
        a = provision("7", "a", "<Text>yes</Text>")
        raw = document(section(a + a + provision("8", "b", "<Text>no</Text>")))
        original = inspect(raw)
        for field in ("path", "p1", "number", "DocumentURI"):
            bad = deepcopy(original)
            bad["nodes"][1][field] = "changed"
            with self.assertRaises(ValueError):
                replay.reread(raw, bad)
        bad = deepcopy(original)
        bad["dated"][0]["neighbour"] = 2
        with self.assertRaisesRegex(ValueError, "control"):
            replay.reread(raw, bad)
        del original["addresses"][:]
        with self.assertRaisesRegex(ValueError, "id"):
            replay.reread(raw, original)


class Published(unittest.TestCase):
    def test_distinct_within_cases_and_controls(self):
        result = json.loads((census.HERE / "results.json").read_bytes())
        within = [g for g in result["cases"] if g["p1"] == "one_p1"]
        self.assertEqual(len(within), 18)
        self.assertEqual(len({g["occurrences"][0]["DocumentURI"] for g in within}), 18)
        self.assertEqual(sum(len(g["occurrences"]) for g in within), 37)
        self.assertEqual(len({g["neighbour"]["DocumentURI"] for g in within}), 17)
        self.assertEqual(len(result["version_controls"]), 2)
        self.assertEqual(result["counts"]["linked_locations"], 69)
        self.assertEqual(result["counts"]["linked_alternatives"], 70)
        for g in result["version_controls"]:
            self.assertEqual(g["source"], "linked_versions")
            self.assertEqual(g["p1"], "different_p1")
            self.assertEqual(len({n["DocumentURI"] for n in g["occurrences"]}), 2)
        pairs = {g["occurrences"][0]["id"]: g for g in within
                 if g["same_number"] and g["relation"] == "siblings"}
        self.assertEqual(set(pairs), {"section-25-2A-b", "section-6D-2A", "section-153-1-n",
                                      "section-153-1-rr", "section-153-1-uu", "rule-45.37-a-i",
                                      "rule-82.23-3", "rule-85.2-1-u-vi"})
        self.assertEqual(pairs["section-153-1-n"]["other_occurrences"][0]["id"], "section-153-1-nn2")
        self.assertEqual(pairs["section-153-1-rr"]["occurrences"][0]["content"], "dots")
        for g in pairs.values():
            self.assertEqual(len({n["body_sha256"] for n in g["occurrences"]}), 2)


if __name__ == "__main__":
    unittest.main()
