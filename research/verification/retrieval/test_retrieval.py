"""Hostile examples for the text, order, receipt and navigation checks."""
import copy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree as ET

from navigation import walk, next_step, allowed
from verify import LEG, HERE, read, check_chain, compare, occurrences, requested, identifier, abbreviated
from routes import routes, selection


def passage(label, words):
    return dict(level="P3", number=label, text=words)


def reply(address, following):
    return {"identifier": address, "next": following}


class Comparison(unittest.TestCase):
    first = passage("b", "one or")
    second = passage("b", "two")

    def test_two_identical_replies_still_need_two_positions(self):
        expected = [self.first, self.first]
        observed = compare(expected, [self.first])
        self.assertEqual(("ambiguous", [[1, 2]]), (observed["outcome"], observed["matches"]))
        self.assertEqual(compare(expected, expected)["outcome"], "complete")

    def test_first_and_last(self):
        expected = [self.first, self.second]
        for observed, category in ((expected[:1], "first"), (expected[1:], "last"),
                                   (expected[::-1], "other sequence"), ([], "absent")):
            self.assertEqual(compare(expected, observed)["outcome"], category)

    def test_different_punctuation(self):
        self.assertEqual(compare([self.first], [passage("b", "one or.")])["outcome"], "different")

    def test_relettered(self):
        self.assertEqual(compare([self.first], [passage("c", "one or")])["outcome"], "different")

    def test_subordinate_lines_and_quotations(self):
        source = ET.fromstring("""
          <P1 xmlns="http://www.legislation.gov.uk/namespaces/legislation" DocumentURI="section">
           <Pnumber>1</Pnumber><P1para><P2 DocumentURI="slot"><Pnumber><Addition>1</Addition></Pnumber>
             <P2para><Text>A<Emphasis>BC</Emphasis> D</Text>
              <BlockAmendment><Text>“omit”</Text></BlockAmendment>
             </P2para>
           </P2></P1para></P1>""")
        row, = occurrences(source, {"slot"})["slot"]
        self.assertEqual(row["text"], "ABC D “omit”")
        self.assertEqual(row["ancestry"], ["section"])
        self.assertEqual([line["words"] for line in row["lines"]], ["ABC D", "“omit”"])

    def test_follow_quoted_words_and_nested_marks(self):
        source = ET.fromstring(f"""<P1 xmlns="{LEG[1:-1]}" DocumentURI="unit">
            <Pnumber>3</Pnumber><P1para><Text>Insert <InlineAmendment>“this”</InlineAmendment>—</Text>
            <P2><Pnumber>a</Pnumber><P2para><Text>the point.</Text></P2para></P2>
            </P1para></P1>""")
        row, = occurrences(source, {"unit"})["unit"]
        self.assertEqual(abbreviated(row)["lines"], [
            {"depth":0,"words":"Insert “this”—"}, {"depth":1,"mark":"a"},
            {"depth":1,"words":"the point."}])
        row["lines"].pop(1)
        with self.assertRaisesRegex(ValueError, "Transcription"):
            abbreviated(row)

    def test_spelling_is_not_a_territorial_switch(self):
        scot, = [r for r in selection() if "/scotland/" in r["DocumentURI"]]
        self.assertIn("/1/ba/scotland/2025-01-01/", routes(scot)["spelling-ba"])
        self.assertNotIn("spelling-b", routes(scot))

    def test_spelling_is_not_always_the_last(self):
        case, = [r for r in selection() if r["labels"] == ["3A", "4"]]
        self.assertTrue(routes(case)["spelling-3A"].endswith("/section/207/3A/2025-01-01/data.xml"))

    def test_missing_body_disqualifies_200(self):
        record = read(HERE / "evidence/manifest.json")["1.xml"]
        record.pop("file")
        with self.assertRaises(ValueError):
            check_chain(record, record["url"])

    def test_404_is_not_empty_text(self):
        manifest = read(HERE / "evidence/manifest.json")
        row = next(v for v in manifest.values() if v["http"] == 404)
        record, nodes = requested(row, HERE, identifier(row["url"]), [])
        self.assertEqual((record["outcome"], record["received"], nodes), ("unavailable", None, []))

    def test_chain_requires_the_original(self):
        record = read(HERE / "evidence/manifest.json")["1.xml"]
        record["chain"][0]["url"] += "?different"
        with self.assertRaises(ValueError):
            check_chain(record, record["url"])

    def test_changed_body(self):
        row = read(HERE / "evidence/manifest.json")["1.xml"]
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            (folder / row["file"]).write_bytes((HERE / "evidence/2.xml.gz").read_bytes())
            with self.assertRaisesRegex(ValueError, "Changed capture"):
                requested(row, folder, identifier(row["url"]), [])

    def test_other_territory_excluded_from_navigation(self):
        root = ET.fromstring("""
        <Legislation xmlns="http://www.legislation.gov.uk/namespaces/legislation">
        <P1 DocumentURI="west"><P2 DocumentURI="a"/></P1>
        <Versions><Version><P1 DocumentURI="east"><P2 DocumentURI="b"/></P1></Version></Versions>
        </Legislation>""")
        self.assertEqual(allowed(root, "b", True), {"east", "b"})


class Navigation(unittest.TestCase):
    def test_do_not_follow_next_in_force(self):
        self.assertIsNone(next_step(ET.fromstring('<a><link rel="nextInForce" href="b"/></a>')))

    def test_multiple_links(self):
        root = ET.fromstring('<a><link rel="next" href="b"/><link rel="next" href="c"/></a>')
        with self.assertRaisesRegex(ValueError, "Multiple"):
            next_step(root)

    def test_cycles_after_a_prefix(self):
        data = {k: reply(k, v) for k, v in {"a":"b", "b":"c", "c":"b"}.items()}
        record = walk("a", set(data), data.get)
        self.assertEqual(("cycle", 2, ["a", "b", "c"]),
                         (record["stop"], record["period"], record["path"]))

    def test_changed_identifier(self):
        self.assertEqual(walk("a", {"a"}, lambda _: reply("b", "a"))["stop"], "different address")

    def test_cap_and_departure(self):
        calls = []
        def lookup(a):
            calls.append(a)
            return reply(a, a+1)
        self.assertEqual(walk(0, set(range(8)), lookup)["stop"], "limit")
        self.assertEqual(calls, [0,1,2,3,4])
        calls.clear()
        self.assertEqual(walk(0, {0,1}, lookup)["stop"], "outside")
        self.assertEqual(calls, [0,1])

    def test_missing_response_and_terminal_link(self):
        self.assertEqual(walk("x", {"x"}, lambda _: None)["stop"], "unavailable")
        self.assertEqual(walk("x", {"x"}, lambda _: reply("x", None))["stop"], "no link")


if __name__ == "__main__":
    unittest.main()
