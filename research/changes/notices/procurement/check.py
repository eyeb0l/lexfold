"""Replay the procurement notices and selected statutory controls offline."""

from datetime import date, datetime, timedelta
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import unittest

HERE = Path(__file__).resolve().parent
CHANGES = HERE.parents[1]
sys.path.insert(0, str(CHANGES))
try:
    from audit import check, find, one, passage
    from compare import DC, DCT, HOST, LEG, UKM, Incomparable, read_evidence, same_url, targets
finally:
    sys.path.pop(0)

LOCAL = HERE / "evidence"
SHARED = HERE.parent / "evidence"
PAIRS = CHANGES / "evidence"
CONTROLS = CHANGES / "controls"
DAY = "2026-12-01"
PCR = "uksi/2015/102/regulation"
SAVING = "uksi/2024/716/regulation/5"
IP = datetime(2020, 12, 31, 23)
SWITCH = date(2025, 2, 24)
PRINT = {(2019, 560), (2020, 1319), (2026, 360), (2026, 746)}


def read(path):
    return json.loads(path.read_bytes())


def document(key, directory=LOCAL, *, flags=False):
    """Use the paired study's receipt checks and reject wrong editions."""
    filename = key.replace("/", "-") + ".xml"
    receipt = read(directory / "manifest.json")[filename if directory == LOCAL else key]
    root = read_evidence(directory, key, receipt)
    meta = root.find(UKM + "Metadata")
    instrument = "/".join(key.split("/")[:3])
    path, version = key.rsplit("/", 1)
    check(root.tag == LEG + "Legislation" and same_url(root.get("IdURI", ""), "id/" + instrument)
          and same_url(root.get("DocumentURI", ""), instrument + "/" + version)
          and same_url(meta.findtext(DC + "identifier", ""), key)
          and meta.findtext(DC + "language", "en") == "en", key)
    if version not in ("made", "enacted"):
        check(date.fromisoformat(meta.findtext(DCT + "valid")) <= date.fromisoformat(version), key)
        if path == instrument or path.endswith("/schedule"):
            branch = root if path == instrument else find(root, "schedule")
            check(same_url(branch.get("DocumentURI", ""), key), key)
            for item in branch.iter():
                check(item.get("Match") != "false" and item.get("Status") not in {
                    "Repealed", "Prospective", "NotYetInForce"
                } and item.get("RestrictStartDate", "") <= version <= item.get("RestrictEndDate", "9999"), key)
        elif not flags:
            one(targets(root, path, version).values(), path)
    return root


def text(root, anchor):
    return passage(find(root, anchor))


def number(item):
    return "".join(item.find(LEG + "Pnumber").itertext()).strip()


def made(root):
    return date.fromisoformat(one(root.iter(UKM + "Made"), "making date").get("Date"))


def quoted_change(parent):
    return one(re.findall(r'for “([^”]+)”,? substitute “([^”]+)”', passage(parent)), "substitution")


def replace_once(value, old, new):
    check(value.count(old) == 1, f"Expected one occurrence of {old!r}")
    return value.replace(old, new)


def pcr(number, directory=LOCAL, day="2025-02-23"):
    return document(f"{PCR}/{number}/{day}", directory)


class Procurement(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = document("uksi/2019/560/regulation/5/made", SHARED)
        cls.replacement = document("uksi/2020/1319/made", SHARED)
        cls.before = pcr(84, SHARED, "2020-12-30")
        cls.after = pcr(84, SHARED, "2021-01-01")
        cls.last = pcr(84, SHARED)
        cls.returned = document(f"{PCR}/84/{DAY}", PAIRS, flags=True)
        cls.saved = document(f"{SAVING}/{DAY}", PAIRS)
        cls.amender = document("uksi/2026/360/made", CONTROLS)

    def test_local_receipts_and_printed_copies(self):
        manifest = read(LOCAL / "manifest.json")
        successes = {key for key, receipt in manifest.items() if not receipt.get("failure")}
        self.assertEqual({f.name for f in LOCAL.glob("*.gz")}, {key + ".gz" for key in successes})
        self.assertEqual(set(manifest) - successes, {"uksi-2020-93-made.xml"})
        self.assertEqual(len(successes), 20)
        self.assertEqual({n for n in manifest if n.endswith(".pdf")},
                         {f"uksi-{y}-{n}-made.pdf" for y, n in PRINT})
        for y, n in PRINT:
            name = f"uksi-{y}-{n}-made.pdf"
            receipt = manifest[name]
            self.assertEqual(receipt["url"], f"{HOST}uksi/{y}/{n}/pdfs/uksi_{y}{n:04d}_en.pdf")
            self.assertEqual((receipt["http"], receipt["file"]), (200, name + ".gz"))
            self.assertIsNotNone(datetime.fromisoformat(receipt["observed"]).tzinfo)
            raw = gzip.decompress((LOCAL / receipt["file"]).read_bytes())
            self.assertTrue(raw.startswith(b"%PDF-") and raw.rstrip().endswith(b"%%EOF"))
            self.assertEqual(sha256(raw).hexdigest(), receipt["sha256"])

    def test_readings_point_to_captured_sources(self):
        receipts = {r["url"].removesuffix("/data.xml")
                    for directory in [LOCAL, SHARED, PAIRS, CONTROLS]
                    for r in read(directory / "manifest.json").values() if r.get("http") == 200}
        groups = read(HERE / "readings.json")
        self.assertEqual([g["ordinals"] for g in groups], [[18, 19, 20], [21, 22, 23]])
        for group in groups:
            self.assertEqual(set(group), {"ordinals", "title", "conclusion", "reason", "test", "sources"})
            self.assertTrue(group["sources"])
            for source in group["sources"]:
                self.assertEqual(set(source), {"label", "url"})
                url = source["url"].split("#", 1)[0].removesuffix("/data.xml")
                self.assertIn(url, receipts)

    def test_six_effects_and_two_sources(self):
        rows = read(CHANGES / "audit.json")["target_notices"][17:23]
        self.assertEqual(len({row["id"] for row in rows}), 6)
        self.assertEqual([row["target"] for row in rows], [
            "reg. 84(4)", "reg. 84(5)", "reg. 84(6) and cross-heading",
            "reg. 5(1)", "reg. 5(4)(aa)", "reg. 5(4)(ba)-(bc)",
        ])
        for i, row in enumerate(rows):
            old = i < 3
            source = "id/uksi/2019/560" if old else "id/uksi/2026/360"
            self.assertEqual(row["locator"], f"{PCR}/84" if old else SAVING)
            self.assertTrue(same_url(row["authority"], source))
            self.assertEqual(row["provision"], "reg. 5" + ("(55)" if old else "") + f"({'abc'[i % 3]})")
            root = self.returned if old else self.saved
            effect = one((e for e in root.iter(UKM + "UnappliedEffect")
                          if e.get("EffectId") == row["id"]), row["id"])
            direction = effect.find(UKM + "AffectingProvisions/" + UKM + "Section")
            provision = source + "/regulation/5/" + ("55/" if old else "") + "abc"[i % 3]
            self.assertTrue(same_url(direction.get("URI"), provision))
            locations = effect.find(UKM + "AffectedProvisions")
            refs = [part.get("Ref") for part in locations.iter(UKM + "Section")]
            self.assertEqual(refs, [["regulation-84-4"], ["regulation-84-5"], ["regulation-84-6"],
                                    ["regulation-5-1"], ["regulation-5-4-aa"],
                                    ["regulation-5-4-ba", "regulation-5-4-bc"]][i])
            for field, attr in [("target", "AffectedProvisions"), ("type", "Type"),
                                ("authority", "AffectingURI"), ("provision", "AffectingProvisions")]:
                self.assertEqual(effect.get(attr), row[field])
            self.assertEqual([e.attrib for e in effect.iter(UKM + "InForce")], row["in_force"])
            expected = {"Date": "2020-12-31", "Qualification": "wholly in force"} if old else {
                "Date": "2027-05-01", "Qualification": "wholly in force", "Applied": "false"}
            self.assertEqual(row["in_force"], [expected])
            self.assertEqual(effect.get("RequiresApplied"), "false" if old else "true")
            commencement = effect.find(UKM + "CommencementAuthority/" + UKM + "Section")
            authority = source + "/regulation/1/" + ("2" if old else "4")
            self.assertTrue(same_url(commencement.get("URI"), authority), authority)
            if old:
                self.assertIn("revoked (20.11.2020) by S.I. 2020/1319", effect.get("Notes"))
                self.assertEqual(effect.get("Comments"), "IP completion day")
                self.assertIn("Sch. 5 para. 1(1)", effect.get("AppendedCommentary"))
                self.assertEqual(effect.find(UKM + "Savings/" + UKM + "Section").get("Ref"), "schedule")
            else:
                self.assertIn("2026/746", effect.get("AppendedCommentary"))
            if i == 5:
                span = one(locations.iter(UKM + "SectionRange"), "notice 23 range")
                self.assertEqual((span.get("Start"), span.get("End")), tuple(refs))

    def test_deferral_and_exceptions(self):
        start = document("uksi/2019/560/regulation/1/made", SHARED)
        other = document("uksi/2019/623/made", SHARED)
        self.assertEqual([made(start), made(other)], [date(2019, 3, 13), date(2019, 3, 20)])
        self.assertEqual(text(start, "regulation-1-2"),
                         "Except for regulations 6, 8, and 10, these Regulations come into force on exit day.")
        self.assertIn("immediately before exit day", text(other, "regulation-1"))
        self.assertIn("2019 are amended", text(other, "regulation-2-1"))
        self.assertEqual([re.search(r"in paragraph \((\d+)\)", text(other, "regulation-2-3-" + k))[1]
                          for k in "abc"], ["20", "45", "58"])
        self.assertNotIn("regulation 84", text(other, "regulation-2"))
        provision = "ukpga/2020/1/schedule/5/paragraph/1/"
        original = document(provision + "enacted", SHARED)
        revised = document(provision + DAY)
        self.assertEqual(text(original, "schedule-5-paragraph-1"), text(revised, "schedule-5-paragraph-1"))
        self.assertIn("immediately before IP completion day, on IP completion day",
                      text(original, "schedule-5-paragraph-1-1"))
        self.assertIn("expressly disapplied", text(original, "schedule-5-paragraph-1-2"))
        self.assertIn("make different provision", text(original, "schedule-5-paragraph-1-3"))
        exceptions = [passage(n) for n in revised.iter(LEG + "Commentary") if n.get("Type") == "C"]
        self.assertEqual(len(exceptions), 8)
        self.assertNotRegex(" ".join(exceptions), "Procurement|2019/560|2019/623")
        order = document("uksi/2020/75/made")
        self.assertIn("immediately before exit day", text(order, "regulation-3"))
        self.assertIn("paragraph 1(1) and (2) of Schedule 5", text(order, "regulation-3-b"))

    def test_disapplication_in_wales(self):
        failed = read(LOCAL / "manifest.json")["uksi-2020-93-made.xml"]
        self.assertEqual((failed["http"], failed["failure"]), (301, "HTTP 301"))
        with self.assertRaisesRegex(Incomparable, "HTTP 301"):
            document("uksi/2020/93/made")
        welsh = document("wsi/2020/93/made")
        self.assertIn("Disapplication of the Deferral", welsh.findtext(".//" + DC + "title"))
        self.assertEqual([n.get("id") for n in welsh.iter(LEG + "P1")], ["regulation-1", "regulation-2"])
        self.assertEqual(text(welsh, "regulation-2"),
                         "Paragraph 1(1) of Schedule 5 to the European Union (Withdrawal Agreement) Act 2020 "
                         "does not apply to the Elections (Wales) (Amendment) (EU Exit) Regulations 2019.")

    def test_time_and_revocation(self):
        law = document("ukpga/2020/1/section/39/enacted", SHARED)
        self.assertIn("31 December 2020 at 11.00 p.m", text(law, "section-39-1"))
        self.assertIn("at 11.00 p.m. on 31 December 2020", text(law, "section-39-2"))
        definitions = document("ukpga/2020/1/schedule/5/paragraph/12/enacted")
        self.assertIn("section 39(1) to (5)", text(definitions, "schedule-5-paragraph-12-b"))
        application = document("ukpga/1978/30/section/23/2020-12-31")
        self.assertIn("to subordinate legislation made after", text(application, "section-23-1"))
        start = document("ukpga/2020/1/section/42/enacted")
        self.assertIn("31 to 40", text(start, "section-42-6-c"))
        self.assertIn("12(a) and (b)", text(start, "section-42-6-e-v"))
        self.assertIn("day on which this Act is passed", text(start, "section-42-6"))
        self.assertIn("Regulation 2 comes into force on the day after", text(self.replacement, "regulation-1-3"))
        revocation = made(self.replacement) + timedelta(days=1)
        self.assertEqual(revocation, date(2020, 11, 20))
        self.assertLess(revocation, IP.date())
        self.assertIn("The following are revoked", text(self.replacement, "regulation-2"))
        for limb, si in [("a", "2019/560"), ("b", "2019/623")]:
            part = find(self.replacement, "regulation-2-" + limb)
            ref = one(part.iter(LEG + "FootnoteRef"), "instrument number").get("Ref")
            note = text(self.replacement, ref)
            self.assertIn("S.I. " + si, note)
            if limb == "a":
                self.assertIn("will never come into force", note)
        self.assertEqual(text(self.replacement, "regulation-1-2"),
                         "Except for regulations 2, 7, 9, 11 and 26, these Regulations come into force on IP completion day.")

    def test_identical_instructions_and_distinct_neighbour(self):
        self.assertEqual(text(self.original, "regulation-5-55"), text(self.replacement, "regulation-6-55"))
        comparison = pcr(83, day="2021-01-01")
        for letter, limb, past, later in [("a", "i", "£820,370", "£884,720"),
                                          ("b", "ii", "£8,203,700", "£8,847,200")]:
            old = quoted_change(find(self.original, "regulation-5-54-a-" + limb))
            new = quoted_change(find(self.replacement, "regulation-6-54-a-" + limb))
            self.assertEqual(old[0], new[0])
            self.assertEqual((old[1], new[1]), (past, later))
            value = text(comparison, "regulation-83-1-" + letter)
            self.assertIn(later, value)
            self.assertNotIn(past, value)

    def test_reporting_words_and_linked_annotations(self):
        self.assertIn("to the Commission", text(self.before, "regulation-84-4"))
        self.assertIn("or to such other body", text(self.before, "regulation-84-5"))
        self.assertIn("provide the Commission with information", text(self.before, "regulation-84-6"))
        heading = "Reporting other information required by the Cabinet Office"
        self.assertIn(heading, text(self.before, "regulation-84"))
        edit = find(self.replacement, "regulation-6-55-a")
        insertion = one(edit.iter(LEG + "P2"), "replacement paragraph")
        self.assertEqual(number(insertion), "4")
        self.assertEqual(text(self.replacement, "regulation-6-55-b"), "omit paragraph (5);")
        self.assertEqual(text(self.replacement, "regulation-6-55-c"),
                         "omit paragraph (6) and the italic heading preceding it.")
        for root in [self.after, self.last]:
            self.assertEqual(text(root, "regulation-84-4"), passage(insertion))
            self.assertNotIn(heading, "".join(find(root, "regulation-84").itertext()))
            for n, limb in zip("456", "abc", strict=True):
                part = find(root, "regulation-84-" + n)
                if n == "4":
                    ref = next(part.iter(LEG + "Substitution")).get("CommentaryRef")
                else:
                    self.assertRegex(passage(part), r"^[. ]+$")
                    ref = one(part.iter(LEG + "CommentaryRef"), n).get("Ref")
                note = find(root, ref)
                self.assertIn("31.12.2020", passage(note))
                self.assertTrue(any(same_url(link.get("URI", ""), "id/uksi/2020/1319/regulation/6/55/" + limb)
                                    for link in note.iter(LEG + "CitationSubRef")))
            for n in "123789":
                self.assertEqual(text(self.before, "regulation-84-" + n), text(root, "regulation-84-" + n))
        self.assertIn("at least 3 years from the date of award", text(self.last, "regulation-84-9"))

    def test_version_flags_do_not_set_commencement(self):
        path = "uksi/2019/560/regulation/5"
        earlier = document(path + "/2020-11-23", SHARED, flags=True)
        with self.assertRaises(Incomparable):
            targets(earlier, path, "2020-11-23")
        for root in [earlier, document(path + "/" + DAY, SHARED)]:
            self.assertRegex(text(root, "regulation-5"), r"^[. ]+$")
            self.assertIn("revoked (20.11.2020)", passage(one(root.iter(LEG + "Commentary"), "revocation")))
        with self.assertRaises(Incomparable):
            targets(self.returned, PCR + "/84", DAY)
        group = one(self.returned.iter(LEG + "P1group"), "repealed regulation")
        self.assertEqual((group.get("Match"), group.get("Status"), group.get("RestrictStartDate")),
                         ("false", "Repealed", str(SWITCH)))
        self.assertRegex(text(self.returned, "regulation-84"), r"^[. ]+$")

    def test_launch_is_distinct_from_finalisation(self):
        schedule = document("uksi/2020/1319/schedule/" + DAY)
        for n in "12345":
            anchor = "schedule-paragraph-" + n
            self.assertEqual(text(self.replacement, anchor), text(schedule, anchor))
        self.assertIn("Public Contracts Regulations 2015", text(schedule, "schedule-paragraph-1-1"))
        self.assertIn("including future amendments", text(schedule, "schedule-paragraph-2"))
        self.assertIn("was launched before IP completion day", text(schedule, "schedule-paragraph-3-1-a"))
        self.assertIn("not yet finalised by IP completion day", text(schedule, "schedule-paragraph-3-1-b"))
        self.assertIn("call for competition", text(schedule, "schedule-paragraph-3-4-a"))
        self.assertIn("contacted economic operators", text(schedule, "schedule-paragraph-3-4-b"))
        self.assertIn("upon publication of a contract award notice", text(schedule, "schedule-paragraph-3-5-a"))
        self.assertIn("regulation 33(4) to (11)", text(schedule, "schedule-paragraph-4-1-a"))
        self.assertIn("neither expired nor been terminated", text(schedule, "schedule-paragraph-4-2-a"))
        self.assertIn("a procedure to which paragraph 3 applied", text(schedule, "schedule-paragraph-4-2-b"))
        self.assertIn("modifications", text(schedule, "schedule-paragraph-5-1-f"))

        # Stipulate a valid call and mandatory award notice. The instants are UK time.
        def pending(call, award_publication):
            return call < IP < award_publication

        minute = timedelta(minutes=1)
        self.assertTrue(pending(IP - minute, datetime(2021, 3, 1)))
        self.assertFalse(pending(IP, datetime(2021, 3, 1)))
        self.assertFalse(pending(datetime(2020, 9, 1), IP - minute))

    def test_2025_revocation_and_saving(self):
        act = document("ukpga/2023/54/section/119/enacted", CONTROLS)
        repeals = document("ukpga/2023/54/schedule/11/paragraph/5/enacted", CONTROLS)
        self.assertIn("Schedule 11 are repealed or revoked", text(act, "section-119-1"))
        self.assertIn("Public Contracts Regulations 2015", text(repeals, "schedule-11-paragraph-5"))
        commencement = document("uksi/2024/716/" + DAY)
        self.assertIn("England and Wales, Scotland and Northern Ireland", text(commencement, "regulation-1-2"))
        self.assertIn("24th February 2025", text(commencement, "regulation-2-2"))
        self.assertIn("Section 119 (repeals etc.).", text(commencement, "schedule"))
        self.assertIn("Schedule 11.", text(commencement, "schedule"))
        self.assertEqual(text(commencement, "regulation-5"), text(self.saved, "regulation-5"))
        postponed = document("uksi/2024/959/regulation/2/made", CONTROLS)
        for n in ("2", "4-a", "7-a"):
            self.assertIn("24th February 2025", text(postponed, "regulation-2-" + n))
        self.assertIn("before 26th May 2023", text(self.saved, "regulation-5-2"))
        self.assertIn("before 24th February 2025", text(self.saved, "regulation-5-3"))
        self.assertIn("concluded the framework agreement", text(self.saved, "regulation-5-3-a"))
        self.assertIn("contract notice required by regulation 26(8)", text(self.saved, "regulation-5-3-c-i"))
        self.assertIn("submitted for publication in accordance with regulation 51", text(self.saved, "regulation-5-3-c"))
        self.assertIn("has had published", text(self.saved, "regulation-5-3-d"))
        self.assertEqual(text(self.saved, "regulation-5-4-a"), "the Act does not apply;")
        self.assertIn("immediately before 24th February 2025", text(self.saved, "regulation-5-5"))
        self.assertIn("by means of a contract notice", text(pcr(26, CONTROLS), "regulation-26-8"))
        self.assertIn("submitted to the UK e-notification service", text(pcr(51, CONTROLS), "regulation-51-1"))
        # Isolate paragraph (3)(c). A publication date alone does not recover submission.
        published = date(2025, 2, 25)
        submitted = [date(2025, 2, 23), date(2025, 2, 24)]
        self.assertTrue(all(d < published for d in submitted))
        self.assertEqual([d < SWITCH for d in submitted], [True, False])

    def test_postponement_and_the_other_regulation_five(self):
        amending = document("uksi/2026/746/made", CONTROLS)
        amended = document("uksi/2026/360/regulation/1/" + DAY, CONTROLS)
        self.assertIn("on the day after the day", text(amending, "regulation-1-2"))
        self.assertIn("In regulation 1(4)", text(amending, "regulation-2"))
        old, new = quoted_change(find(amending, "regulation-2"))
        self.assertEqual((old, new), ("1st October 2026", "1st May 2027"))
        self.assertEqual(text(self.amender, "regulation-1-4"), f"Regulation 5 comes into force on {old}.")
        self.assertEqual(replace_once(text(self.amender, "regulation-1"), old, new), text(amended, "regulation-1"))
        revised_on = made(amending) + timedelta(days=1)
        self.assertEqual(revised_on, date(2026, 7, 1))
        self.assertTrue(revised_on < date(2026, 10, 1) < date.fromisoformat(DAY) < date(2027, 5, 1))
        self.assertIn("same extent and application", text(self.amender, "regulation-2"))
        self.assertIn("amendments made by regulation 3(2)(a) and (7)", text(self.amender, "regulation-6-1"))
        # Regulation 3 did change another regulation 5 before December.
        platform = document("uksi/2024/692/regulation/5/" + DAY)
        self.assertIn("3(2)(b)", text(self.amender, "regulation-1-2"))
        self.assertIn("3(2)(a)", text(self.amender, "regulation-1-3"))
        self.assertIn("1st April 2026", text(self.amender, "regulation-1-3"))
        self.assertIn("online system established by the Minister", text(platform, "regulation-5-2"))
        self.assertIn(quoted_change(find(self.amender, "regulation-3-2-b"))[1], text(platform, "regulation-5-5"))
        payment = one(find(self.amender, "regulation-3-2-a").iter(LEG + "BlockAmendment"), "payment notice")
        self.assertEqual(passage(payment), text(platform, "regulation-5-3-pa"))

    def test_substitution_and_insertion_points(self):
        old = document(SAVING + "/2025-01-01", PAIRS)
        change = document("uksi/2025/1337/made", CONTROLS)
        added = quoted_change(find(change, "regulation-3-2-a"))
        # One space before the comma at a Substitution boundary in the revised XML.
        current = text(self.saved, "regulation-5-1").replace(" ,", ",")
        expected = replace_once(text(old, "regulation-5-1"), *added).replace(" ,", ",")
        self.assertEqual(expected, current)
        word_change = quoted_change(find(self.amender, "regulation-5-a"))
        self.assertIn("paragraph (4)(aa) to (e)", replace_once(current, *word_change))
        with self.assertRaises(ValueError):
            replace_once(text(old, "regulation-5-1"), *word_change)
        limbs = [number(n) for n in find(self.saved, "regulation-5-4").iter(LEG + "P3")]
        self.assertEqual(limbs, list("abcde"))
        for source, after in [("b", "a"), ("c", "b")]:
            instruction = find(self.amender, "regulation-5-" + source)
            self.assertTrue(passage(instruction).startswith(f"after paragraph (4)({after}), insert"))
            quoted = [number(n) for n in instruction.iter(LEG + "P3") if n is not instruction]
            pos = limbs.index(after) + 1
            limbs[pos:pos] = quoted
        self.assertEqual(limbs, ["a", "aa", "b", "ba", "bb", "bc", "c", "d", "e"])
        definition = text(self.amender, "regulation-5-b")
        self.assertIn("after the definition of “candidate”", definition)
        self.assertIn("meaning given by regulation 5(2) of the Procurement Regulations 2024", definition)
        definitions = text(pcr(2), "regulation-2-1")
        self.assertIn("“candidate” means", definitions)
        self.assertIn("“Contracts Finder” means", definitions)
        self.assertNotIn("central digital platform", definitions)
        self.assertNotIn("central digital platform", text(self.saved, "regulation-5"))

    def test_portal_changes_are_selective(self):
        direct = find(self.amender, "regulation-5-c")
        ba, bb, bc = [n for n in direct.iter(LEG + "P3") if n is not direct]
        self.assertRegex(passage(ba), r"regulation 106 .* were omitted;")
        self.assertIn("published on Contracts Finder", text(pcr(106), "regulation-106-1"))
        self.assertIn("regulation 108", passage(bb))
        changes = {number(n): passage(n) for n in bb.iter(LEG + "P4")}
        self.assertEqual(list(changes), ["i", "ii", "iii", "iv", "v", "vi"])
        self.assertIn("paragraph (1)(a) were omitted", changes["ii"])
        self.assertIn("paragraph (5) were omitted", changes["iv"])
        self.assertIn("paragraphs (7) to (9) were omitted", changes["vi"])
        awards = pcr(108)
        self.assertIn("submits a contract award notice", text(awards, "regulation-108-1-a"))
        self.assertIn("awards a contract based on a framework", text(awards, "regulation-108-1-b"))
        self.assertIn("before the notice is published", text(awards, "regulation-108-5"))
        self.assertIn("deemed to have complied", text(awards, "regulation-108-8"))
        self.assertIn("regulation 50 or 75(3)", text(awards, "regulation-108-9"))
        omitted = one(re.findall("the words “([^”]+)” were omitted", changes["v"]), "omitted qualifier")
        self.assertNotIn("paragraph (5)", replace_once(text(awards, "regulation-108-6-b"), omitted, ""))
        self.assertIn("in paragraphs (2) and (6)(a)", changes["iii"])
        self.assertIn("in the heading and paragraphs (1) and (3)(a)", passage(bc))
        for reg, root, anchors, change in [(108, awards, ("2", "6-a"), changes["iii"]),
                                          (112, pcr(112), ("1", "3-a"), passage(bc))]:
            old, new = one(re.findall("for “([^”]+)” there were substituted “([^”]+)”", change), str(reg))
            self.assertEqual((old, new), ("Contracts Finder", "the central digital platform"))
            title = one(root.iter(LEG + "P1group"), "heading").findtext(LEG + "Title")
            for words in [title, *(text(root, f"regulation-{reg}-{k}") for k in anchors)]:
                self.assertIn(new, replace_once(words, old, new))
        self.assertIn("regulation 112", passage(bc))
        self.assertIn("whether the contractor is a SME or VCSE", text(pcr(112), "regulation-112-1-d"))

    def test_report_and_publication_are_different_duties(self):
        scope = pcr(1, PAIRS, "2025-01-01")
        self.assertIn("do not extend to Scotland", text(scope, "regulation-1-7"))
        self.assertIn("Part 4 does not apply", text(scope, "regulation-1-8"))
        self.assertIn("regulation 113A", text(scope, "regulation-1-8A"))
        self.assertIn("106 and 108 do not apply", text(pcr(105), "regulation-105-2-b"))
        self.assertIn("110 and 112 do not apply", text(pcr(109), "regulation-109-5"))
        frameworks = pcr(33, CONTROLS)
        self.assertIn("single economic operator", text(frameworks, "regulation-33-7"))
        self.assertIn("through reopening competition", text(frameworks, "regulation-33-8-c"))
        self.assertIn("regulation 33(7) or (8)(a)", text(self.last, "regulation-84-2"))
        self.assertIn("all procurement procedures", text(self.last, "regulation-84-7"))
        awards = pcr(108)
        self.assertIn("published on Contracts Finder", text(awards, "regulation-108-2"))
        self.assertIn("may withhold", text(awards, "regulation-108-3"))
        self.assertIn("reasonable time", text(awards, "regulation-108-4"))


if __name__ == "__main__":
    unittest.main()
