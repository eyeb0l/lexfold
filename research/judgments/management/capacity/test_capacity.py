"""Challenge the incidence model, the two clocks and the evidence boundaries."""

from copy import deepcopy
from datetime import date, datetime, timedelta
import gzip
from itertools import product
import json
from pathlib import Path
import unittest
from unittest.mock import patch

if __package__:
    from . import authorities, extracts, ledger, screen, trials
else:
    import authorities
    import extracts
    import ledger
    import screen
    import trials

HERE = Path(__file__).resolve().parent


class Holdings(unittest.TestCase):
    def setUp(self):
        self.cases = trials.load_cases()

    def result(self, key, **updates):
        sheet = ledger.prepare(self.cases[key])
        return ledger.analyse(sheet, {**sheet["facts"], **updates})

    def test_one_answer_or_two(self):
        self.assertEqual(self.result("leases")["counts"], [2, 4])
        self.assertEqual(self.result("demise")["counts"], [2, 4])
        self.assertEqual(self.result("leases", **{"A/L2": None})["counts"], [2, 3, 4])
        self.assertEqual(self.result("leases", A=True, **{"A/L2": False})["counts"], [3])
        self.assertEqual(self.result("leases", A=False, **{"A/L2": None})["counts"], [2])
        c = self.cases["demise"]
        c["coverage"] = {"A/L1": None}
        with self.assertRaisesRegex(ValueError, "Coverage"):
            ledger.prepare(c)

    def test_one_scope_question_for_all_flats_in_an_instrument(self):
        case = self.cases["leases"]
        case["deeds"]["L2"]["flats"].append(5)
        case["members"]["A"] = True
        case["coverage"]["A/L2"] = None
        result = ledger.analyse(ledger.prepare(case))
        self.assertEqual(result["counts"], [3, 5])
        self.assertEqual(result["credit"], [True, None, True, True, None])
        self.assertTrue(result["membership"])
        self.assertEqual(result["pass_if"], [])

    def test_joint_papers_can_be_questioned_for_one_flat_explicitly(self):
        self.assertEqual(self.result("jointdemise")["counts"], [2, 3])
        self.assertEqual(self.result("jointdemise")["pass_if"], [["B/L1/2"]])
        self.assertEqual(self.result("jointdemise", B=False)["counts"], [1])
        case = self.cases["jointdemise"]
        for key in ("B/L1/3", "B/L2/2", "B/L1/0", "C/L2/3", "B/L1/22"):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "Coverage"):
                ledger.prepare({**case, "coverage": {key: True}})
        case["deeds"]["L4"] = {"flats": [5], "holders": ["B"]}
        with self.assertRaisesRegex(ValueError, "Choose"):
            ledger.prepare({**case, "coverage": {"B/L1": True, "B/L1/1": False}})

    def test_one_subscriber_under_a_joint_headlease_at_each_flat(self):
        sheet = ledger.prepare(self.cases["fairfield"])
        self.assertEqual(sheet["landlords"], ["A", "B"])
        self.assertTrue(all(r["people"] == ["A"] and len(r["chain"]) == 2 for r in sheet["rows"]))
        self.assertEqual((sheet["required"], sheet["qualifying"], sheet["groups"]), (6, 12, 1))
        self.assertEqual(self.result("fairfield")["counts"], [12])
        self.assertEqual(self.result("fairfield", A=None)["counts"], [0, 12])
        with self.assertRaisesRegex(ValueError, "Unsupported"):
            ledger.resolve(1, {"L": {"flats": [1], "holders": ["A", "B"]},
                               "S": {"flats": [1], "holders": ["B", "A"], "out_of": "L"}})

    def test_joint_pair_and_overlap(self):
        pair = self.result("pair")
        self.assertEqual(pair["counts"], [2, 4])
        self.assertEqual(pair["pass_if"], [["B"]])
        self.assertEqual(self.result("pair", B=True, **{"B/L2": False})["counts"], [3])
        self.assertEqual(self.result("pair", B=True, A=False)["counts"], [2])
        overlap = self.result("overlap")
        self.assertEqual(overlap["credit"], [True, None, True, False, False])
        self.assertEqual(overlap["pass_if"], [["A/L2"]])
        self.assertEqual(self.result("overlap", C=False)["counts"], [2])
        self.assertEqual(self.result("overlap", A=False)["counts"], [1])
        self.assertEqual(self.result("solo")["counts"], [2, 3])
        self.assertEqual(self.result("solo", A=False)["counts"], [1])

    def test_which_answers_would_settle_it(self):
        gaps = {"A/L1": None, "A/L2": None}
        unknown = self.result("leases", **gaps)
        self.assertEqual(unknown["pass_if"], [["A", "A/L1"], ["A", "A/L2"]])
        self.assertEqual(unknown["fail_if"], [["A"], ["A/L1", "A/L2"]])
        # C cannot settle the count while B's answer is known to be no.
        one = self.result("leases", B=False, C=None)
        self.assertEqual(one["counts"], [1, 3])
        self.assertEqual(one["pass_if"], [["A"]])
        self.assertEqual(one["fail_if"], [["A"]])
        blocked = self.result("leases", B=False, D=False)
        self.assertEqual(blocked["counts"], [0, 2])
        self.assertFalse(blocked["membership"])
        self.assertEqual(blocked["fail_if"], [])

    def test_director_and_company(self):
        self.assertEqual(self.result("company")["pass_if"], [["X Ltd"]])
        self.assertEqual(self.result("company", A=False, **{"X Ltd": True})["counts"], [3])
        self.assertFalse(self.result("company", **{"X Ltd": False})["membership"])

    def test_subletting_changes_the_holder(self):
        for name, people, count in (("short", ["A"], 3), ("long", ["B"], 2)):
            sheet = ledger.prepare(self.cases[name])
            self.assertEqual(sheet["landlords"], ["A"])
            self.assertEqual(sheet["rows"][2]["people"], people)
            self.assertEqual(sheet["rows"][2]["chain"], ["L1", "L2"])
            self.assertEqual(sheet["qualifying"], 4)
            self.assertEqual(ledger.analyse(sheet)["counts"], [count])
        self.assertTrue(self.result("long", B=True)["membership"])
        # A further short letting leaves the lowest qualifying long tenant in place.
        self.cases["long"]["deeds"]["L4"] = dict(flats=[3], holders=["X"], out_of="L2", short=True)
        sheet = ledger.prepare(self.cases["long"])
        self.assertEqual((sheet["rows"][2]["people"], sheet["landlords"]), (["B"], ["A", "B"]))

    def test_exactly_two_and_distinct_people(self):
        for k in ("two", "three"):
            s = ledger.prepare(self.cases[k])
            self.assertEqual((s["branch"], s["required"], s["qualifying"], s["building"]), (4, 2, 2, True))
            for a, b, c in product((True, False), repeat=3):
                self.assertEqual(self.result(k, A=a, B=b, C=c)["membership"], a and b and c)
        for k in ("portfolios", "short", "building"):
            s = ledger.prepare(self.cases[k])
            self.assertEqual((s["branch"], s["groups"]), (5, 2))
        station = self.result("station")
        self.assertEqual(station["credit"], [True, True, False])
        self.assertTrue(station["membership"])
        self.assertEqual(station["both_groups"], [False])
        self.assertEqual(self.result("station", C=True)["both_groups"], [True])
        self.assertEqual(self.result("station", A=None, C=True)["counts"], [1, 3])
        portfolios = self.result("portfolios")
        self.assertTrue(portfolios["membership"])
        self.assertEqual(portfolios["both_groups"], [False])
        self.assertEqual(self.result("portfolios", B=None)["both_groups"], [False, True])
        self.assertEqual(self.result("long")["both_groups"], [])
        self.assertFalse(ledger.prepare(self.cases["building"])["building"])
        self.assertTrue(self.result("building")["membership"])

    def test_two_members_but_too_few_qualifying_flats(self):
        c = self.cases["two"]
        c["flats"] = 5
        sheet = ledger.prepare(c)
        self.assertFalse(sheet["building"])
        both = self.result("two", C=True)
        self.assertTrue(both["membership"])
        self.assertFalse(both["sufficient_number"])

    def test_unsupported_titles_fail_closed(self):
        for patch_in in [
            {"L1": {"flats": [1], "holders": ["A"], "out_of": "L1"}},
            {"L1": {"flats": [2], "holders": ["A"], "out_of": "L2"},
             "L2": {"flats": [2], "holders": ["B"], "out_of": "L1"}},
            {"L4": {"flats": [3], "holders": ["C"], "out_of": "L2"}},
            {"L4": {"flats": [4], "holders": ["X"], "out_of": "L1"}},
            {"L4": {"flats": [2], "holders": ["X"]}},
            {"L4": {"flats": [3], "holders": ["Y"], "out_of": "L1"}},
            {"L4": {"flats": [3], "holders": ["A"], "out_of": "L1"}},
        ]:
            with self.subTest(patch_in=patch_in), self.assertRaises(ValueError):
                ledger.resolve(5, {**self.cases["short"]["deeds"], **patch_in})

    def test_evidence_input(self):
        for change in (dict(holders=["A", "A"]), dict(holders=[]), dict(holders=[" A"]), dict(flats=[0]),
                       dict(flats=[True]), dict(flats=[6]), dict(flats=[1, 1]), dict(short=1), dict(unknown="A")):
            with self.subTest(change=change), self.assertRaises(ValueError):
                ledger.resolve(5, {"L": dict({"holders": ["A"], "flats": [1]}, **change)})
        s = ledger.prepare(self.cases["leases"])
        for evidence in ({"A": True}, dict(s["facts"], E=True), dict(s["facts"], A=1), dict(s["facts"], A="?")):
            with self.subTest(evidence=evidence), self.assertRaises(ValueError):
                ledger.analyse(s, evidence)
        with self.assertRaisesRegex(ValueError, "membership answer"):
            ledger.prepare({**self.cases["company"], "members": {"A": True, "D": False}})

    def test_trials(self):
        data, totals, out = trials.grid()
        self.assertEqual(len(data), 15)
        self.assertEqual(len(out.splitlines()), 646 + len(data))
        self.assertEqual(totals, dict(complete=646, pass_if=3231, fail_if=7320, original=81,
                                      records=11181, with_gaps=79, dependent=2407, consistent_completions=94836))
        assess = trials.comparisons()
        self.assertEqual(assess["two_groups"], dict(trials=20978, disagreements=8554, first=[3, 2, 1, 0]))
        self.assertEqual(assess["adelphi"]["running"], [208, 213, 211, 206, 203])
        self.assertEqual(assess["cubix"]["without_two_disputed_dates"], 27)
        self.assertEqual(assess["tudor"], {"calendar_difference": 18, "breach_found": False})
        self.assertEqual(assess["lawcom"]["head_tenant"], [*range(1, 14), 19, 20])
        self.assertEqual([r["if_represented"] for r in assess["vizion"]["membership_hypotheses"]
                          if r["threshold_met"]], [191, 192])
        self.assertEqual(assess["vizion"]["over_limit"], {"25": True, "50": False})


class Dates(unittest.TestCase):
    def test_every_history_and_service_choice(self):
        computed = trials.timing()["results"]
        owing = {"promised", "late", "after", "only"}
        joining = {"entered", "late", "subscriber", "member"}
        length = {"earlier": 15, "first": 14, "second": 13, "none": None}
        self.assertEqual(len(computed), 160)
        for code, row in computed.items():
            h, c, d = code.split("/")
            wanted = {}
            if h in owing:
                wanted["C"] = length[c]
            if d != "exemption":
                wanted["D"] = length[d]

            def timing(items):
                missing = [k for k, v in items.items() if v is None]
                late = [k for k, v in items.items() if v == 13]
                state = "none" if not items else "missing" if missing else "short" if late else "met"
                gap = None if missing or not items else min(items.values())
                return dict(state=state, elapsed=gap, late=late, missing=missing)

            remaining = {k: v for k, v in wanted.items() if k == "D" or h in {"after", "only"}}
            self.assertEqual(row, dict(owed=list(wanted), initial=timing(wanted), required=list(remaining),
                                       at_claim=h in joining, membership=h in joining,
                                       represented=2 + int(h in joining), **timing(remaining)), code)

    def test_later_agreement_affects_procedure_without_credit(self):
        dates = trials.timing()["results"]
        late = dates["promised/none/exemption"]
        self.assertEqual((late["owed"], late["initial"]["missing"]), (["C"], ["C"]))
        self.assertEqual((late["required"], late["state"], late["represented"]), ([], "none", 2))
        after = dates["after/none/exemption"]
        self.assertEqual((after["missing"], after["represented"]), (["C"], 2))
        joined = dates["late/second/first"]
        self.assertEqual((joined["initial"]["elapsed"], joined["elapsed"], joined["represented"]), (13, 14, 3))
        self.assertEqual(dates["late/first/none"]["missing"], ["D"])

    def test_assent_entry_and_subscription(self):
        for subscribed, assent, entry in product((False, True), repeat=3):
            self.assertEqual(ledger.introduction(subscribed, assent, entry),
                             subscribed or (assent and entry))
        with self.assertRaises(ValueError):
            ledger.introduction(False, None, True)

    def test_last_required_invitation_only(self):
        end = date(2026, 9, 15)
        sent = {k: end - timedelta(days=i) for k, i in zip("ABC", (14, 15, 1))}
        self.assertEqual(ledger.notice(["A", "B"], sent, end)["elapsed"], 14)
        self.assertEqual(ledger.notice(["B", "C"], sent, end)["late"], ["C"])
        incomplete = ledger.notice(["A", "B", "C"], dict(sent, B=None), end)
        self.assertIsNone(incomplete["elapsed"])
        self.assertEqual(incomplete["late"], ["C"])
        self.assertEqual(incomplete["missing"], ["B"])
        self.assertEqual(ledger.notice([], sent, end)["state"], "none")
        with self.assertRaises(ValueError):
            ledger.due(set("ABC"), {"D"}, set())

    def test_effective_dates(self):
        end = date(2026, 1, 1)
        for invalid in ({}, {"B": end}, {"A": "2025-12-01"}, {"A": end + timedelta(days=1)},
                        {"A": datetime(2025, 12, 1)}):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                ledger.notice(["A"], invalid, end)
        with self.assertRaises(ValueError):
            ledger.notice(["A", "A"], {"A": end}, end)
        with self.assertRaises(ValueError):
            ledger.repair(end, end - timedelta(days=1), outstanding=True, interested=True)
        for days in range(40):
            earlier = end - timedelta(days=days)
            self.assertEqual(ledger.notice(["A"], {"A": earlier}, end)["state"] == "met", days >= 14)
            for pending, interest in product((True, False), repeat=2):
                r = ledger.repair(earlier, end, outstanding=pending, interested=interest)
                self.assertEqual(r["interval"], days > 14)
                self.assertEqual(r["conditions"], days > 14 and pending and interest)

    def test_default_is_independent(self):
        a = trials.timing()["applications"]
        self.assertEqual([k for k, r in a.items() if r["conditions"]], ["fifteen"])
        self.assertEqual([k for k, r in a.items() if r["interval"]], ["fifteen", "done", "interest"])
        self.assertIsNone(a["absent"]["elapsed"])
        self.assertFalse(a["done"]["outstanding"])
        self.assertFalse(a["interest"]["interested"])
        self.assertNotIn("order", a["fifteen"])


class Sources(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = HERE / "evidence"
        cls.receipts = authorities.load(folder / "manifest.json")
        cls.roots = {key: authorities.load_xml(key, row, folder) for key, row in cls.receipts.items()}
        cls.data = json.loads(gzip.decompress(screen.REGISTER.read_bytes()))
        cls.assets, cls.summary = screen.validate(cls.data)

    def test_coverage_and_candidate_locations(self):
        self.assertEqual(screen.locations(["", "Joint te-", "nants are mem", "bers", "Sec tion 79(4)"]),
                         {"joint": [2], "two": [5]})
        self.assertEqual(screen.locations(["the register of mem", "bers", "", "register of mem bers"]),
                         {"entry": [1, 4]})
        self.assertEqual((self.summary["both"], self.summary["listings"], self.summary["matched_any"]),
                         (235, 370, 195))
        self.assertEqual(len(self.assets), 381)
        self.assertEqual(len({a["sha256"] for a in self.assets.values()}), 377)
        self.assertLess(self.summary["matched_any"], sum(self.summary["attachments_matching"].values()))
        self.assertEqual((self.summary["dated_pairs"], self.summary["attachments_with_pairs"]), (205, 121))

    def test_dates_are_mentioned_in_either_order_and_may_be_unrelated(self):
        self.assertEqual(screen.fortnights(["14TH March 2024", "29 February 2024 and 30 February 2024",
                                            "14th March 2024", "29 February 2023 and 15 March 2023"]),
                         [{"start": "2024-02-29", "end": "2024-03-14", "first": [2], "last": [1, 3]}])
        self.assertFalse(screen.fortnights(["2 November", "2024", "16 November 2024"]))
        cases = authorities.documents(self.assets)
        readings = authorities.load(HERE / "fortnights.json")
        pairs = trials.date_examples(self.assets, cases, readings)
        self.assertEqual({k for k, v in pairs.items() if "if_given_on_deadline_or_next_day" in v},
                         {"st-james", "vizion"})
        self.assertEqual(pairs["whitworth"]["role"], "withdrawn")
        self.assertEqual(pairs["belsize"]["role"], "registration")
        self.assertEqual((pairs["nonet"]["first"], pairs["nonet"]["last"]), ([3, 4], [2]))
        self.assertEqual(pairs["sloane-costs"]["live_claim"]["elapsed"], 15)
        self.assertEqual(pairs["hampton"]["invitation_after_claim"], 34)
        self.assertEqual(pairs["newport"]["role"], "admission")
        v = pairs["vizion"]
        self.assertEqual((v["first"], v["last"]), ([7], [3, 4, 5, 6, 7]))
        self.assertEqual([d["elapsed"] for d in v["if_given_on_deadline_or_next_day"]], [14, 13])
        with self.assertRaisesRegex(ValueError, "Missing date pair vizion"):
            missing = {**self.assets["p036-0"], "fortnights": [], "pdfium": []}
            trials.date_examples({**self.assets, "p036-0": missing}, cases, readings)

    def test_mixed_date_formats(self):
        hit = screen.fortnights(["1 Sept. 26", "15/09/2026 and 2026-09-15", "1.9.26", "15 September 2026"])
        self.assertEqual(hit, [{"start": "2026-09-01", "end": "2026-09-15",
                                "first": [1, 3], "last": [2, 4], "extended": ["first"]}])
        self.assertEqual(screen.fortnights(["5th and 19th April 2021"])[0]["extended"], ["first"])
        self.assertEqual(screen.fortnights(["31-12-23", "14.01.24"])[0]["extended"], ["first", "last"])
        self.assertEqual(screen.fortnights(["2024-02-29", "14 Mar 2024"])[0]["last"], [2])
        for dates in ("30/02/2024 and 15/03/24", "09/16/2026 and 30 Sep 2026",
                      "case X/01/09/2026 and 15 Sep 26", "01.09/26 and 15 Sep 26",
                      "01/09/99 and 15 Sep 99", "01/09/30 and 15 Sep 2030"):
            with self.subTest(dates=dates):
                self.assertFalse(screen.fortnights([dates]))

    def test_bad_date_or_location(self):
        for field, wrong in (("end", "2024-12-25"), ("last", [0]), ("first", []),
                             ("extended", ["last", "last"])):
            data = deepcopy(self.data)
            asset = next(a for e in data["entries"] for a in e["attachments"] if a["id"] == "p036-0")
            asset["fortnights"][0][field] = wrong
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "(fortnight|location) p036-0"):
                screen.validate(data)

    def test_calendar_covers_both_extractions_and_repeated_uploads(self):
        readings = authorities.load(HERE / "fortnights.json")
        counts = screen.calendar_review(self.assets, readings)
        self.assertEqual([counts[k] for k in ("primary", "pdfium", "shared", "same_locations",
                                               "candidates", "attachments", "distinct_file_and_date",
                                               "after_split_digits", "distinct_after_split_digits")],
                         [205, 209, 198, 191, 216, 127, 214, 213, 211])
        self.assertEqual((counts["written"], counts["additional"]), (199, 17))
        # A pair already found by the other reader cannot be counted again
        # just because we now accept an additional form of the date.
        source = self.assets["p264-0"]
        for field, value in (("fortnights", ["last"]), ("pdfium", None)):
            pair = next(p for p in source[field] if p["start"] == "2020-06-23")
            self.assertEqual(pair.get("extended"), value)
        self.assertEqual({r["copy"] for r in readings if r["role"] == "deadline"}, {"p036-0", "p254-0"})
        self.assertEqual({r["copy"] for r in readings if r["role"] == "split"},
                         {"p204-0", "p238-0", "p299-0"})
        for copy in ("p011-0", "p116-0", "p051-0", "p228-0", "p196-0"):
            with self.subTest(copy=copy), self.assertRaisesRegex(ValueError, "Incomplete date review"):
                screen.calendar_review(self.assets, [r for r in readings if r["copy"] != copy])
        with self.assertRaisesRegex(ValueError, "duplicate date"):
            screen.calendar_review(self.assets, readings + [readings[0]])
        with self.assertRaisesRegex(ValueError, "unobserved sheet"):
            screen.calendar_review(self.assets, [dict(readings[0], sheets={"first": 1}), *readings[1:]])
        divergent = [dict(r, role="registration") if r["copy"] == "p228-0" else r for r in readings]
        with self.assertRaisesRegex(ValueError, "Inconsistent duplicate"):
            screen.calendar_review(self.assets, divergent)

    def test_incomplete_dates_remain_separate(self):
        pages = ["Notice sent on 18 December 2024.", "A reply dated the 1st."]
        rows = screen.adjacent(pages, [], set())
        self.assertFalse(screen.fortnights(pages))
        self.assertEqual(rows, [dict(reader="main", dated="2024-12-18", suggested="2025-01-01",
                                     missing="month-year", dated_sheet=1, other_sheet=2)])
        self.assertFalse(screen.adjacent([pages[0], "", pages[1]], [], set()))
        self.assertFalse(screen.adjacent(pages, [], {"2024-12-18"}))
        self.assertFalse(screen.adjacent(["18 December", "1 January"], [], set()))
        self.assertFalse(screen.adjacent(["18 December 2024", "1st January 2024"], [], set()))
        self.assertFalse(screen.adjacent(["18 December 24", "1 January"], [], set()))
        self.assertFalse(screen.adjacent(["18 December 2024", "1st February"], [], set()))
        self.assertEqual(screen.adjacent([], ["4 December 2024. About 19–20 November."], set()),
                         [dict(reader="pdfium", dated="2024-12-04", suggested="2024-11-20",
                               missing="year", dated_sheet=1, other_sheet=1)])

    def test_incomplete_date_review(self):
        readings = authorities.load(HERE / "incomplete.json")
        summary = screen.incomplete_review(self.assets, readings)
        self.assertEqual([summary[k] for k in ("attachments", "candidates", "both", "locations")],
                         [32, 50, 47, 117])
        self.assertEqual([r["copy"] for r in readings if r["role"] == "receipt"], ["p064-0"])
        for rows in (readings[:-1], readings + readings[:1]):
            with self.assertRaisesRegex(ValueError, "date lead review"):
                screen.incomplete_review(self.assets, rows)
        name = "p064-0"
        record = self.assets[name]
        for field, value in (("suggested", "2024-11-19"), ("other_sheet", 20), ("dated_sheet", 0),
                             ("missing", "day"), ("reader", "other")):
            hits = deepcopy(record["incomplete"])
            hits[0][field] = value
            changed = {**self.assets, name: dict(record, incomplete=hits)}
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "Bad date lead"):
                screen.incomplete_review(changed, readings)

    def test_second_reader_and_scanned_schedules(self):
        self.assertEqual(self.summary["rotated_sheets"], 98)
        with self.assertRaisesRegex(ValueError, "OCR orientation"):
            screen.validate({**self.data, "rotation": {}})
        data = deepcopy(self.data)
        data["entries"][11]["attachments"][0]["pdfium"][0]["first"] = [1, 1]
        with self.assertRaisesRegex(ValueError, "Check location p011-0"):
            screen.validate(data)

    def test_broken_registry(self):
        for defect in ("scan", "duplicate", "query", "future", "empty", "source"):
            data = deepcopy(self.data)
            entry = data["entries"][0]
            asset = entry["attachments"][0]
            if defect == "scan":
                asset["ocr"] = [asset["sheets"] + 1]
            elif defect == "duplicate":
                data["entries"][1] = deepcopy(entry)
            elif defect == "query":
                data["patterns"]["joint"] = ".*"
            elif defect == "future":
                asset["observed"] = "2027-01-01T00:00:00+00:00"
            elif defect == "empty":
                asset["hits"]["two"] = []
            else:
                entry["found"] = []
            with self.subTest(defect=defect), self.assertRaises(ValueError):
                screen.validate(data)

    def test_selections(self):
        doc = authorities.documents(self.assets)
        self.assertEqual((len(doc), sum(len(v["starts"]) for v in doc.values())), (58, 781))
        self.assertEqual([doc["novel"]["starts"][str(n)] for n in (29, 36, 91, 101)], [7, 9, 27, 29])
        self.assertEqual(sum(d["copy"].startswith("papers/") for d in doc.values()), 34)
        self.assertEqual(doc["boodia"]["starts"]["40"], 10)
        self.assertEqual(doc["gateway-appeal"]["starts"]["23"], 10)
        self.assertEqual(doc["forms"]["starts"]["leases"], 8)
        self.assertEqual(doc["avon"]["starts"]["52"], 18)
        with self.assertRaisesRegex(ValueError, "Screened document"):
            authorities.documents({**self.assets, "p056-0": dict(self.assets["p056-0"], sha256="0"*64)})
        original = authorities.load

        def change(path):
            data = original(path)
            if path == HERE / "documents.json":
                data["cubix"]["starts"]["1"] = 0
            return data

        with patch.object(authorities, "load", change), self.assertRaisesRegex(ValueError, "Check source cubix"):
            authorities.documents(self.assets)

    def test_extracts_excluded_from_the_pdf_tally(self):
        cases = extracts.indexed()["cases"]
        self.assertEqual(len(cases), 5)
        record = cases["wentworth"]
        self.assertTrue(all(x["http"] == 403 for x in record["requests"]))
        url = record["extracts"][0]["index_url"]
        body = "\nURL: " + url + "\n21. In its case\n...\n31. Text\ncD 18"
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            extracts.indexed_passage(body, url, 21, 31, "Text")

    def test_company_dates(self):
        checked = authorities.audit()
        self.assertEqual((checked["xml"], len(checked["outside"])), (147, 27))
        self.assertEqual(len(checked["chapter"]["dates"]), 33)
        self.assertEqual(sorted(v["http"] for v in checked["failed_requests"]),
                         [0]*4 + [404]*2 + [500]*7 + [502]*4 + [504]*6)
        self.assertIn("jointly", checked["articles"]["previous"]["as_made"]["6"])
        self.assertIn("30th September 2010", checked["articles"]["previous"]["replacement"])
        table = checked["company"]["comparisons"]
        self.assertEqual(len(table), 28)
        self.assertEqual(checked["outside"][authorities.COMPANY + "127/2020-09-02"]["end"], "2020-09-01")
        self.assertEqual(table["2016-06-30"], dict(election_words_present=False, outside_interval=True,
                                                   election_available_by_law=True))
        self.assertTrue(table["2017-04-27"]["outside_interval"])
        self.assertFalse(table["2017-10-16"]["outside_interval"])
        self.assertIn("single address", checked["company"]["company_register"]["113-5"])
        self.assertIn("names and addresses", checked["company"]["company_register"]["113-6"])
        self.assertEqual(table["2026-01-26"], dict(election_words_present=True, outside_interval=True,
                                                  election_available_by_law=False))
        self.assertEqual(table["2026-02-23"], dict(election_words_present=False, outside_interval=False,
                                                  election_available_by_law=False))
        self.assertIn("names and addresses", checked["company"]["company_register"]["113-2"])
        self.assertNotIn("113A", checked["company"]["company_register"]["113-2"])
        self.assertEqual(len(checked["chapter"]["matched"]), 38)
        self.assertIn("one third", checked["articles"]["changes"]["2025-03-03"]["33-3"])
        self.assertNotIn("one third", checked["articles"]["changes"]["2025-03-02"]["33-3"])

    def test_edition_must_cover_the_requested_date(self):
        k = authorities.PART + authorities.CENTRAL
        root = deepcopy(self.roots[k])
        self.assertEqual(authorities.interval(root, k)["end"], authorities.CENTRAL)
        root.set("RestrictEndDate", "2026-04-01")
        with self.assertRaisesRegex(ValueError, "Revisit"):
            authorities.interval(root, k)
        root.set("RestrictEndDate", authorities.CENTRAL)
        with self.assertRaisesRegex(ValueError, "Outside"):
            authorities.interval(root, authorities.PART + "2026-02-23")
        with self.assertRaisesRegex(ValueError, "Changed XML"):
            authorities.load_xml(k, dict(self.receipts[k], sha256="0"*64), HERE / "evidence")

    def test_do_not_silently_follow_a_newer_or_older_law(self):
        dates = authorities.CLAIMS
        changed = {**self.roots, authorities.CHAPTER + dates[0]: deepcopy(self.roots[authorities.CHAPTER + dates[0]])}
        authorities.element(changed[authorities.CHAPTER + dates[0]], "section-79-2").text = "Changed period"
        with self.assertRaisesRegex(ValueError, "Dated sections"):
            authorities.chapter(changed)
        with self.assertRaisesRegex(ValueError, "voting change"):
            authorities.articles({**self.roots, authorities.ARTICLES + authorities.AFTER:
                                  self.roots[authorities.ARTICLES + authorities.BEFORE]})
        earlier = self.roots[authorities.SCHEDULE + authorities.BEFORE]
        with self.assertRaisesRegex(ValueError, "schedule-6"):
            authorities.chapter({**self.roots, authorities.SCHEDULE + authorities.AFTER: earlier})

    def test_wrong_prescribed_form(self):
        k = authorities.FORMS + authorities.TODAY
        root = deepcopy(self.roots[k])
        authorities.element(root, "r00006")[0].set("URI", "https://example.org")
        with self.assertRaisesRegex(ValueError, "form image"):
            authorities.forms({**self.roots, k: root})

    def test_tudor_requires_coverage_for_the_second_date(self):
        k = authorities.DEFAULT + authorities.TUDOR_NOTICE
        root = deepcopy(self.roots[k])
        root.set("RestrictEndDate", authorities.TUDOR_APPLICATION)
        with self.assertRaisesRegex(ValueError, "Coverage for Tudor"):
            authorities.chapter({**self.roots, k: root})

    def test_recovered_notice_text_and_registration_dates(self):
        for k, label, why in (
                ("ukpga/2002/15/section/79/2021-04-19", "section-79-2", "Dated invitation"),
                (authorities.POST + authorities.ILLUSTRATION, "section-7", "Service by post"),
                (authorities.TITLE + "27/" + authorities.ILLUSTRATION, "section-27-2-a", "Land registration")):
            root = deepcopy(self.roots[k])
            authorities.element(root, label).text = "Changed"
            with self.subTest(k=k), self.assertRaisesRegex(ValueError, why):
                authorities.notice_sources({**self.roots, k: root})
        k = authorities.TITLE + "27/2022-01-21"
        root = deepcopy(self.roots[k])
        root.set("RestrictEndDate", "2022-02-25")
        with self.assertRaisesRegex(ValueError, "Registration interval"):
            authorities.notice_sources({**self.roots, k: root})


if __name__ == "__main__":
    unittest.main()
