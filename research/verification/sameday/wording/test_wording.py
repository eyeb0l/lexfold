"""Negative controls for the offline same-day reading comparison."""
import gzip
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from xml.etree import ElementTree as ET

spec = importlib.util.spec_from_file_location("wording", Path(__file__).with_name("replay.py"))
w = importlib.util.module_from_spec(spec)
spec.loader.exec_module(w)
KEY = "ukpga/2000/36"
BASE = w.HOST + KEY + "/" + w.DATE
URL = BASE.replace("http:", "https:") + "/data.xml"
NAME = "ukpga-2000-36.xml"


def document(body="", extra="", meta=""):
    return ET.fromstring(f"""
    <Legislation xmlns="{w.LEG[1:-1]}" xmlns:m="{w.UKM[1:-1]}" xmlns:dc="{w.DC[1:-1]}"
       xmlns:x="{w.X[1:-1]}" DocumentURI="{BASE}" IdURI="{w.HOST}id/{KEY}">
    <m:Metadata><dc:identifier>{BASE}</dc:identifier>{meta}</m:Metadata>
    <Primary><Body>{body}</Body></Primary>{extra}</Legislation>""")


def change(a, b):
    return w.compare(document(a), document(b))


class WordingTests(unittest.TestCase):
    def test_attribute_order_is_not_an_attribute_change(self):
        d = change('<P1 id="a" RestrictExtent="E"/>', '<P1 RestrictExtent="E" id="a"/>')
        self.assertTrue(d["parsed_equal"])
        self.assertEqual(d["attribute_order_differences"], 1)

    def test_raw_permutation_proof_preserves_all_other_bytes(self):
        first = b'<ukm:UnappliedEffect Row="2" Type="a b">x</ukm:UnappliedEffect>'
        other = b'<ukm:UnappliedEffect Type="a b" Row="2">x</ukm:UnappliedEffect>'
        self.assertEqual(w.sorted_effect_attributes(first), w.sorted_effect_attributes(other))
        for changed in (other.replace(b"a b", b"ab"), other + b" ", other.replace(b">x", b">y")):
            self.assertNotEqual(w.sorted_effect_attributes(first), w.sorted_effect_attributes(changed))
        self.assertNotEqual(w.sorted_effect_attributes(first.replace(b"UnappliedEffect", b"Other")),
                            w.sorted_effect_attributes(other.replace(b"UnappliedEffect", b"Other")))

    def test_marker_tails_and_inline_boundaries(self):
        d = change('<Text>may<FootnoteRef Ref="f1"/> not <Emphasis>do</Emphasis> it</Text>',
                   '<Text>may<FootnoteRef Ref="f2"/>  not do it</Text>')
        self.assertEqual(set(d["streams_changed"]), {"references"})
        self.assertFalse(d["equal_except_scope_and_commentary"])
        d = change('<Text>may<FootnoteRef Ref="f1"/> not</Text>',
                   '<Text>may<FootnoteRef Ref="f1"/> now</Text>')
        self.assertEqual(d["streams_changed"]["main"]["before"][-1], "may not")

    def test_spacing_and_punctuation(self):
        self.assertEqual(change("<Text>a    b</Text>", "<Text>a\nb</Text>")["streams_changed"], {})
        d = change("<Text>a b</Text>", "<Text>ab</Text>")["streams_changed"]["main"]
        self.assertTrue(d["text_changed"])
        self.assertFalse(d["nonspace_changed"])
        d = change("<Text>a, b</Text>", "<Text>a b</Text>")["streams_changed"]["main"]
        self.assertTrue(d["nonspace_changed"])

    def test_duplicate_addresses_and_empty_mark(self):
        e = '<P2 id="same"><Pnumber>{}</Pnumber><P2para><Text>{}</Text></P2para></P2>'
        a, b = e.format("b", "left"), e.format("b", "right")
        d = change(a + b, b + a)
        self.assertEqual(d["counts"]["numbered"], 2)
        self.assertEqual(set(d["streams_changed"]), {"main"})
        d = change(a + b, a + e.format("", "right"))
        self.assertEqual(set(d["streams_changed"]), {"marks"})
        self.assertEqual(d["streams_changed"]["marks"]["after"][-1], "")
        self.assertIn("numbered", change(a + b, a)["streams_changed"])

    def test_structure_alone_can_move_an_identical_text(self):
        d = change("<P1><P2><Text>a</Text></P2></P1>", "<P1/><P2><Text>a</Text></P2>")
        self.assertIn("numbered", d["streams_changed"])
        self.assertFalse(d["streams_changed"]["main"]["text_changed"])
        self.assertFalse(d["equal_except_scope_and_commentary"])

    def test_markup_only_change_does_not_escape_residual_check(self):
        d = change('<P1><Pnumber PuncAfter=".">1</Pnumber></P1>',
                   '<P1><Pnumber PuncAfter=")">1</Pnumber></P1>')
        self.assertFalse(d["equal_except_scope_and_commentary"])
        self.assertEqual(set(d["streams_changed"]), {"mark_punctuation"})

    def test_nested_regions_count_text_once(self):
        tree = document("""<P1><Pnumber>1</Pnumber><Title>Heading</Title><P1para>
            <Text>A<BlockAmendment><P2><Pnumber>2</Pnumber><Text>B</Text></P2>
            </BlockAmendment>C</Text><Tabular><x:table><x:tr>
            <x:td><Text>D</Text>E</x:td></x:tr></x:table></Tabular></P1para></P1>""",
            """<Versions><Version id="v"><P1><Text>F</Text></P1></Version></Versions>
            <Footnotes><Footnote><Text>Note</Text></Footnote></Footnotes>""")
        streams, _ = w.project(tree)
        texts = {k: [r[-1] for r in rows] for k, rows in streams.items() if k not in w.NON_TEXT and rows}
        self.assertEqual(texts, {"headings": ["Heading"], "marks": ["1", "2"], "main": ["A", "C"],
                                 "quotations": ["B"], "tables": ["D", "E"],
                                 "versions": ["F"], "notes": ["Note"]})
        self.assertEqual(len(streams["numbered"]), 3)

    def test_changed_territorial_version_and_table(self):
        for container, key in (("Versions", "versions"), ("Tabular", "tables"),
                               ("BlockExtract", "quotations"), ("Title", "headings")):
            markup = "<" + container + "><Text>{}</Text></" + container + ">"
            self.assertEqual(set(change(markup.format("may"), markup.format("shall"))["streams_changed"]), {key})

    def test_own_attribute_missing_is_distinct_from_inheritance(self):
        body = '<Part RestrictStartDate="2000-01-01" RestrictExtent="E"><P1 {} /></Part>'
        d = change(body.format('RestrictExtent="E"'), body.format('RestrictEndDate="2024-01-01"'))
        self.assertEqual(d["streams_changed"], {})
        self.assertTrue(d["equal_except_scope"])
        self.assertEqual([(r["attribute"], r["before"], r["after"]) for r in d["scope_changes"]],
                         [("RestrictEndDate", None, "2024-01-01"), ("RestrictExtent", "E", None)])

    def test_commentary_changes_separate_from_the_reading(self):
        note = ('<Commentaries><Commentary id="c1"><Text>See '
                '<CitationSubRef URI="{}">{}</CitationSubRef></Text></Commentary></Commentaries>')
        d = w.compare(document(extra=note.format("one", "A")), document(extra=note.format("two", "B")))
        self.assertEqual(set(d["streams_changed"]), {"commentary_links", "commentary"})
        self.assertEqual(d["changed_commentaries"][0]["after"]["text"], "See B")
        self.assertTrue(d["equal_except_scope_and_commentary"])

    def test_unchanged_modification_stamp_cannot_hide_a_changed_effect_date(self):
        effect = ('<dc:modified>2026-03-04</dc:modified><m:UnappliedEffect EffectId="a">'
                  '<m:InForceDates><m:InForce Date="{}"/></m:InForceDates></m:UnappliedEffect>')
        d = w.metadata(document(meta=effect.format("2026-04-01")), document(meta=effect.format("2026-04-02")))
        self.assertEqual(len(set(d["modified"])), 1)
        edit = d["effects"]["changes"][0]
        self.assertTrue(edit["contents_changed"])
        self.assertEqual(edit["subfields"]["/InForceDates[1]/InForce[1]"][1][0]["Date"], "2026-04-02")

    def test_repeated_effect_ids_and_record_order(self):
        effect = '<m:UnappliedEffect EffectId="{}" Row="{}"/>'
        a, b, c = effect.format("a", 1), effect.format("b", 2), effect.format("a", 3)
        d = w.metadata(document(meta=a+b+c), document(meta=b+a+c.replace('Row="3"', 'Row="4"')))
        self.assertTrue(d["effects"]["shared_reordered"])
        self.assertEqual(d["effects"]["counts"], [3, 3])
        self.assertEqual(d["effects"]["changes"][0]["occurrence"], 2)
        self.assertEqual(d["effects"]["changes"][0]["attributes"], {"Row": ["3", "4"]})


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix="lexfold-wording-")
        self.addCleanup(folder.cleanup)
        self.base = Path(folder.name)
        self.raw = self.base / "raw"
        self.raw.mkdir()
        self.data = ET.tostring(document("<Text>abc</Text>"))
        (self.raw / (NAME + ".gz")).write_bytes(gzip.compress(self.data))
        digest = sha256(self.data).hexdigest()
        self.item = {"id": KEY, "source": URL, "sha256": digest}
        self.row = {"url": URL, "reuse": "data/raw/" + NAME + ".gz", "sha256": digest,
                    "bytes": len(self.data), "http": 200}

    def observe(self):
        return w.observe(self.item, self.row, self.base, self.raw)

    def test_reuse_integrity_and_missing_observation(self):
        self.assertTrue(self.observe()["bytes_equal"])
        self.row["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "Digest"):
            self.observe()
        (self.base / "manifest.json").write_text("{}")
        self.assertEqual(w.replay(self.base, [self.item], self.raw)["instruments"][KEY]["status"], "missing")

    def test_failed_or_misdirected_request(self):
        self.row["http"] = 404
        self.assertEqual(self.observe()["status"], "failed")
        self.row["url"] = URL.replace(w.DATE, "2026-01-01")
        with self.assertRaisesRegex(ValueError, "request"):
            self.observe()

    def test_wrong_response_identity_and_invalid_xml(self):
        del self.row["reuse"]
        self.row["file"] = NAME + ".gz"
        for raw, status in ((self.data.replace(w.DATE.encode(), b"2025-01-02"), "wrong_identity"),
                            (self.data.replace(KEY.encode(), b"ukpga/2000/37"), "wrong_identity"),
                            (b"<html>", "invalid_xml")):
            (self.base / (NAME + ".gz")).write_bytes(gzip.compress(raw))
            self.row.update(sha256=sha256(raw).hexdigest(), bytes=len(raw))
            self.assertEqual(self.observe()["status"], status)


if __name__ == "__main__":
    unittest.main()
