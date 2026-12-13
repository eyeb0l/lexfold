"""Offline controls for the link classification and the fixed sample."""
import gzip
import unittest

import verify as v


def with_canonical(path, suffix):
    element = f'<link rel="CANONICAL" href="{v.ORIGIN}{suffix}">'
    return v.classify(path, v.Head(f"<head>{element}</head>".encode()))


class Metadata(unittest.TestCase):
    def test_positions_and_link_types(self):
        page = b"""<head>
            <!-- <link rel="canonical" href="/comment"> -->
            <script>var s = '<link rel="canonical" href="/script">'</script>
            <link rel="alternate" type="application/akn+xml" href="/other">
            <link rel="alternate" type="application/xml" href="/x/data.xml">
            </head><body><link rel="canonical" href="/body"></body>"""
        self.assertEqual(v.classify("/x", v.Head(page)),
                         dict(route="plain", canonical="absent", xml="same-path"))

    def test_ambiguous_or_incomplete_head_fails(self):
        tag = b'<link rel="canonical" href="/x">'
        xml = b'<link rel="alternate" type="application/xml" href="/x">'
        for content in [tag * 2, xml * 2, b'<link rel="canonical">',
                        b'<link rel="canonical" href="/x" href="/y">']:
            with self.subTest(content=content), self.assertRaises(ValueError):
                v.Head(b"<head>" + content + b"</head>")
        with self.assertRaises(ValueError):
            v.Head(b"<head>" + tag)

    def test_edition_is_independent_of_host(self):
        for suffix, edition in [("sr/2017/190/made", "retained"), ("sr/2017/190", "omitted")]:
            r = with_canonical("/nisr/2017/190/made", suffix)
            self.assertEqual((r["canonical"], r["host_extension"], r["edition"]),
                             ("deleted-/ni", "sr", edition))
        self.assertEqual(with_canonical("/nia/2025/1/enacted", "/nia/2025/1")["canonical"],
                         "official")
        self.assertEqual(with_canonical("/asc/2025/1/enacted/welsh", "/asc/2025/1/welsh")["edition"],
                         "omitted")
        self.assertEqual(with_canonical("/uksi/2000/1/original", "/uksi/2000/1")["edition"],
                         "omitted")

    def test_only_the_exact_initial_deletion_qualifies(self):
        path = "/nia/2025/1/enacted"
        self.assertEqual(with_canonical(path, "a/2025/1")["canonical"], "deleted-/ni")
        for bad in ("a/2025/2", "a/2025/1#x", "a/2025/1?", "/a/2025/1", "A/2025/1"):
            with self.subTest(suffix=bad):
                self.assertEqual(with_canonical(path, bad)["canonical"], "other")
        self.assertEqual(with_canonical("/changes/nia/2025/1", "/changesa/2025/1")["canonical"],
                         "other")

    def test_receipt_uses_recorded_route_preserving_query(self):
        row = dict(url=v.ORIGIN + "/id/abc", http=200, observed="2026-12-13T01:02:03+00:00",
                   effective=v.ORIGIN + "/abc?q=1#point")
        row["chain"] = [dict(url=row["url"], http=303),
                        dict(url=row["effective"], http=200, observed=row["observed"])]
        self.assertEqual(v.recorded_route(row), "/abc?q=1")
        row["chain"][-1]["http"] = 404
        with self.assertRaises(ValueError):
            v.recorded_route(row)

    def test_digest_drift_fails(self):
        with self.assertRaisesRegex(ValueError, "Digest mismatch"):
            v.pinned(b"changed", v.RECEIPTS, "control")

    def test_frozen_records_and_repeat_captures(self):
        rows = list(v.observations())
        self.assertEqual(len({r["file"] for r in rows}), 321)
        result = v.study(rows)
        self.assertEqual(v.serial(result).encode(), (v.HERE / "results.json").read_bytes())
        self.assertEqual(len(result["excluded_overlap"]), 4)
        self.assertEqual(result["whole_2025_instruments"], 68)
        archive = result["archive"]
        self.assertEqual(archive["canonical"], {"official": 255, "deleted-/ni": 6, "absent": 54})
        self.assertEqual((archive["routes"], len(archive["repeats"])), (304, 7))
        self.assertTrue(all(r["bodies"] == 1 for r in archive["repeats"].values()))
        self.assertEqual(result["nisr"]["edition_in_canonical"], {"omitted": 1, "retained": 1})
        for group in ("archive", "nisr"):
            for r in result[group]["ni_paths"]:
                self.assertEqual((r["canonical"], r["xml"]), ("deleted-/ni", "same-path"))
                # Check the literal saved attributes independently of HTML entity decoding.
                path = r["request"].encode()
                base = path.rsplit(b"/", 1)[0] if r["edition"] == "omitted" else path
                head = gzip.decompress((v.RESEARCH / r["file"]).read_bytes()).split(b"</head>")[0]
                self.assertIn(b'rel="canonical" href="' + v.ORIGIN.encode() + base[3:] + b'"', head)
                self.assertIn(b'type="application/xml" href="' + path + b'/data.xml"', head)


if __name__ == "__main__":
    unittest.main()
