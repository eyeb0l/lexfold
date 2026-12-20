"""Independent enumeration of named choices, with tests for the published readings."""
from collections import Counter
import json
from copy import deepcopy
from fractions import Fraction
from itertools import combinations
from unittest import TestCase

import compare_readings as study


def independent(rows, model):
    """Toggle each judgment separately. Do not use bucket multiplicities or cell formulas."""
    definite = {r["key"] for r in rows if r["models"][model] == "yes"}
    uncertain = [r["key"] for r in rows if r["models"][model] == "open"]
    narrow = {r["key"] for r in rows if r["search"] == "both"}
    wide = {r["key"] for r in rows if r["search"] != "neither"}
    signs = Counter()
    points = set()
    for size in range(len(uncertain) + 1):
        for add in combinations(uncertain, size):
            selected = definite.union(add)
            a, b = len(selected & narrow), len(selected & wide)
            points.add((a, b, len(selected)))
            diff = Fraction(a, len(narrow)) - Fraction(b, len(wide))
            signs["equal" if diff == 0 else "narrow" if diff > 0 else "wide"] += 1
    return signs, points


class Inputs(TestCase):
    def test_choice_assumptions(self):
        self.assertEqual(study.choices("yes", "yes", [dict(group="objections", web="holds", paper="open")],
                                       "distinct"), dict(paired="yes", challenged="yes", same_point="open"))
        result = study.choices("none", "none", [dict(group="challenge", answer="yes")], None)
        self.assertEqual(result, dict(paired="none", challenged="open", same_point="open"))
        # No retrospective relabelling of the earlier assessments.
        for l, r in (("open","open"), ("none","yes"), ("open","yes"), ("yes","none")):
            self.assertEqual(set(study.choices(l, r, [dict(group="referee", answer="yes")], None).values()),
                             {"open"})

    def test_incomplete_or_stale_review(self):
        bad = [("yes", "yes", [], "same"),
               ("none", "yes", [], None),
               ("yes", "no", [dict(group="referee")], None),
               ("none", "none", [dict(group="challenge", answer="unsure")], None),
               ("none", "none", [dict(group="challenge", answer="none")]*2, None),
               ("yes", "yes", [dict(group="objections", web="holds", paper="holds")], None)]
        for args in bad:
            with self.subTest(inputs=args), self.assertRaises(ValueError):
                study.choices(*args)

    def test_subparagraphs_and_headings(self):
        item = dict(matches=[dict(family="depart", pin=p) for p in ["19(ii)", "h23", "25", "44(G3)"]],
                    second=dict(context="uncertain"), direct=False, narrow=False, group="other")
        self.assertEqual(study.bands(item), ("added", "open", {19, 25, 44}))
        item["matches"][0]["pin"] = "19 or 20"
        with self.assertRaisesRegex(ValueError, "pinpoint"):
            study.bands(item)

    def test_search_membership_cannot_be_inferred_from_yes(self):
        row = dict(matches=[], group="none", followup=dict(reading="yes"), narrow=False, direct=False)
        self.assertEqual(study.bands(row), ("neither", "yes", set()))
        for flag in ("narrow", "direct"):
            with self.assertRaises(ValueError):
                study.bands(dict(row, **{flag:True}))

    def test_no_positives_and_one_sided_choices(self):
        self.assertIsNone(study.endpoints({"yes":[0,0], "open":[0,0]}))
        self.assertEqual(study.endpoints({"yes":[0,0], "open":[0,3]}),
                         {"low":[0,3], "high":[0,3]})
        self.assertEqual(study.endpoints({"yes":[0,0], "open":[2,0]}),
                         {"low":[2,2], "high":[2,2]})
        self.assertEqual(study.endpoints({"yes":[0,0], "open":[2,3]}),
                         {"low":[0,3], "high":[2,2]})

    def test_one_selection_for_both_searches(self):
        rows = [dict(key=i, search=s, models=dict(paired=y)) for i,(s,y) in
                enumerate((("both","yes"), ("added","yes"), ("neither","open")))]
        ranges = study.totals(rows, "paired")["searches"]
        # Taking a minimum and maximum obtained from different positive lists
        # would give 2/3 - 1/2. No choice of the third case gives that gain.
        self.assertEqual(ranges["gain"]["coverage"], dict(low=[1,3], high=[1,2]))
        self.assertNotEqual(Fraction(2,3) - Fraction(1,2), Fraction(*ranges["gain"]["coverage"]["low"]))


class Comparison(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = study.study()
        cls.reports = cls.result["periods"]
        cls.records = cls.result["records"]

    def test_actual_readings(self):
        self.assertEqual([r["same"] for r in self.reports.values()], [47,41,37,125])
        y = self.reports["2025"]
        self.assertEqual(y["direct"], {"narrow":1, "wide":2})
        self.assertEqual([x["opened"] for x in y["lists"].values()], [6,21,15])
        self.assertEqual(y["lists"]["wide"]["readers"]["paper"]["yes"], [11,9])
        self.assertEqual(y["lists"]["wide"]["readers"]["web"]["yes"], [10,8])
        self.assertEqual(y["models"]["paired"]["narrow_advantage"][0], [8,21])

    def test_reader_tables(self):
        """Compare printed matrices, hit and miss counts and the article with the sealed inputs."""
        def tables(filename):
            blocks = (study.HERE / filename).read_text().strip().split("\n\n")
            return [[[c.strip() for c in row.strip("|").split("|")]
                     for row in block.splitlines()[2:]] for block in blocks if block.startswith("| ")]

        _, responses, searches, earlier, bounds = tables("README.md")
        primary, periods, intersection, comparison, followup = tables("essay.md")
        review = json.loads((study.HERE / "earlier/review/results.json").read_bytes())
        questions = {r["id"]: r for r in review["records"]}
        # Two further reports are discussed in the text immediately before the table.
        self.assertEqual(len(followup) + 2, review["summary"]["reasons_recovered"])
        for key, (original, reading, later) in zip(
            ("elm-4", "ash-15", "ash-14", "ash-16", "elm-3", "ash-11", "oak-15"), followup, strict=True
        ):
            self.assertEqual(questions[key]["first"]["finding"], "unseen")
            self.assertIn("](" + review["sources"][key]["url"], original)
            self.assertTrue(reading)
            self.assertIn("](readings.html#case-" + questions[key]["later"]["key"] + ")", later)
        matched = json.loads((study.HERE / "intersection/results.json").read_bytes())["records"]
        joint = Counter((r["authority"], r["web"], r["paper"]) for r in matched if r["overlap"] == "same")
        self.assertEqual(sum(joint.values()), self.reports["all"]["point"]["same"])
        for label, row in zip(("shared", "line"), intersection, strict=True):
            for decision, cell in zip(("holds", "open"), row[1:], strict=True):
                n = joint[label, decision, decision]
                self.assertEqual(cell.split("]")[0].lstrip("["), str(n))
        returned = json.loads((study.HERE / "earlier/results.json").read_bytes())["records"]
        matrix = Counter((r["earlier"]["finding"], r["later"]["attributed"]) for r in returned)
        self.assertEqual(len(returned), joint["shared", "holds", "holds"])
        self.assertEqual(sum(int(n) for row in comparison for n in row[1:]), len(returned))
        for finding, row in zip(("applied", "aside", "unseen"), comparison, strict=True):
            self.assertEqual(row[1:], [str(matrix[finding, b]) for b in ("applied", "aside", "unclear")])
        for table, key in [(responses, "answers"), (earlier, "earlier")]:
            self.assertEqual(table, [
                [year.title(), label.title(), *(str(r[key][label][x]) for x in study.LABELS)]
                for year, r in self.reports.items() for label in study.LABELS
            ])
        expected = []
        for year, r in self.reports.items():
            for kind in ("narrow", "wide"):
                group = r["lists"][kind]
                readings = [group["readers"][k] for k in ("web", "paper")]
                expected.append([year.title(), "Wider" if kind == "wide" else "Narrow", str(group["opened"]),
                                 *(" / ".join(map(str, x[k])) for x in readings for k in ("yes", "open")),
                                 *(f"{x['yes'][0]}/{sum(x['yes'])}" for x in readings)])
        self.assertEqual(searches, expected)
        self.assertEqual(len(bounds), len(study.MODELS))
        for row, rule in zip(bounds, study.MODELS, strict=True):
            m = self.reports["all"]["models"][rule]
            self.assertEqual(row[1:], [
                *(str(m[k]) for k in study.LABELS),
                *(" to ".join("/".join(map(str, p)) for p in m["searches"][search]["coverage"].values())
                  for search in ("narrow", "wide"))
            ])
        for bucket, row in zip(study.BUCKETS, primary, strict=True):
            counts = Counter(r["models"]["paired"] for r in self.records
                             if r["year"] == 2025 and r["search"] == bucket)
            self.assertEqual(row[1:], [str(counts[k]) for k in study.LABELS])
        for year, row in zip(self.reports, periods, strict=True):
            counts = Counter((r["search"], r["models"]["paired"]) for r in self.records
                             if year == "all" or str(r["year"]) == year)
            def span(bucket):
                start = counts[bucket, "yes"]
                extra = counts[bucket, "open"]
                return f"{start} to {start + extra}" if extra else str(start)
            self.assertEqual(row[1:], [str(sum(counts["added", k] for k in study.LABELS)),
                                       span("added"), span("neither")])

    def test_actual_propositions(self):
        r = self.reports["all"]
        self.assertEqual(r["point"], dict(same=51, part=1, distinct=5))
        self.assertEqual([r["models"][k]["yes"] for k in study.MODELS], [57,55,49])
        self.assertEqual([r["models"][k]["open"] for k in study.MODELS], [10,20,26])
        self.assertEqual(r["earlier"]["yes"], dict(yes=41, open=1, none=0))

    def test_date_and_case_are_part_of_identity(self):
        case = study.cohort()[0]
        item = study.load(study.HERE.parent/"results.json")["records"][0]
        for key, other in [("key", "2024-2"), ("year", 2026), ("html", []), ("pdf", "")]:
            changed = deepcopy(item)
            changed[key] = other
            with self.assertRaisesRegex(ValueError, "Inconsistent edition"):
                study.compare(case, changed, [], None)

    def test_each_named_choice(self):
        for year, result in self.reports.items():
            rows = [r for r in self.records if year == "all" or str(r["year"]) == year]
            for model, data in result["models"].items():
                if year == "all" and model != "paired":
                    continue  # All 32,768 primary-year choices still run in the strict model.
                with self.subTest(period=year, model=model):
                    signs, points = independent(rows, model)
                    self.assertEqual(len(points), data["triples"])
                    self.assertEqual(sum(signs.values()), data["resolutions"])
                    self.assertEqual(signs, {s:v["resolutions"] for s,v in data["higher_yield"].items()})
                    for search in study.SEARCHES:
                        rates = {Fraction({"narrow":a,"wide":b,"gain":b-a}[search], n) for a,b,n in points}
                        item = data["searches"][search]
                        self.assertEqual(item["shares"],len(rates))
                        self.assertEqual((min(rates), max(rates)),
                                         tuple(Fraction(*item["coverage"][key]) for key in ("low","high")))

    def test_witness_for_reversal(self):
        result = self.reports["2024"]["models"]["same_point"]
        example = result["higher_yield"]["wide"]
        self.assertEqual(example["include"], ["2024-19", "2024-28"])
        self.assertEqual(example["hits"], [4,14,23])
        self.assertGreater(Fraction(14,26), Fraction(4,8))
        self.assertEqual(result["higher_yield"]["equal"]["resolutions"], 6)
        self.assertEqual(result["higher_yield"]["narrow"]["resolutions"], 114)
        self.assertEqual(set(self.reports["2024"]["models"]["paired"]["higher_yield"]), {"narrow"})
