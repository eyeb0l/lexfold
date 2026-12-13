"""Tables for the dated creative-industry studies. The browser selects finished readings."""
from datetime import date, timedelta
from itertools import product
from library import RESEARCH, read

STUDY = RESEARCH / "annual/company"
REGIMES = {"former": "Before Royal Assent", "transition": "Transitional rule", "ordinary": "Ordinary new rule"}
EXPLANATIONS = {
    "former": ("No", "The interim was in force at the end of December. Its expiry then removed the right to rely on it under the old subsection (6)."),
    "transition": ("Yes, for now", "The certificate counted on the last day. Under the amended subsection (6), expiry alone does not undo that result. Completion still matters."),
    "ordinary": ("No", "The period began too late for the alternative. By the time the return went in the certificate had expired."),
}
BUNDLES = [
    ("Expiry", ["expiry-transition", "expiry-before", "expiry-ordinary", "later-expiry"]),
    ("Issue and delivery", ["grant-before", "grant-after", "without-certificate"]),
    ("A final replaces an interim", ["replaced-before", "replaced-ordinary"]),
    ("Revocation", ["revoked-before", "revoked-after", "direction"]),
    ("Completion", ["completed-interim", "abandoned-interim", "completed-final"]),
    ("Looking back", ["completion-fails", "completion-met", "preserved-but-lost"]),
]
OUTCOMES = {"failed": "This route fails", "met": "Condition met in the example", "open": "Still subject to completion"}
PHASES = {"pre": "Before completion", "completed": "Completed", "abandoned": "Abandoned"}
ACTIONS = {"expiry": "First day out of effect", "revocation": "Revoked", "supersession": "Replaced by a final"}
TRIALS = {
    "100": "Upload after expiry",
    "110": "Upload before expiry",
    "010": "A film receives its final",
    "111": "In force all three days",
    "000": "Expired before period end",
    "011": "A later final for the film",
}
CANDIDATES = [
    ("Last day or filing", "Our reading of the transition"),
    ("Filing day", "The manual’s date sentence alone"),
    ("Last day or filing, plus upload", "An extra condition on the form"),
    ("Last day or upload", "Use upload in place of filing"),
    ("Upload day", "Check the form alone"),
]


def require(test, reason):
    if not test:
        raise ValueError(reason)


def expiry():
    """Use the same event as the filing study, varying only start and submission."""
    item, = [r for r in read(STUDY / "procedure/model/cases.json") if r["id"] == "before-expiry"]
    check = ("2022-02-01", "2024-12-31", "2025-01-15", "2025-01-31", "expiry", "110")
    require(tuple(item[k] for k in ["effective", "last", "upload", "through", "event", "pattern"]) == check,
            "Revisit the effect interval on the certificate page")
    rows = []
    for start, filed in product(("30", "31"), ("20", "19")):
        regime = "former" if filed == "19" else "transition" if start == "30" else "ordinary"
        outcome, reason = EXPLANATIONS[regime]
        rows.append(dict(key=start+"-"+filed, start=start, filed=filed, title=REGIMES[regime],
                         regime=regime, outcome=outcome, reason=reason))
    return rows


def examples():
    saved = read(STUDY / "timing/cases.json")
    by_id = {row["id"]: row for row in saved}
    names = [key for _, group in BUNDLES for key in group]
    require(len(saved) == len(by_id) == len(names) and set(names) == set(by_id), "Certificate selection")
    for row in saved:
        expect = row["expect"]
        require(row["filed"] == row["claim"] and row["end"] == "2024-12-31", "A different claim date")
        for day, fact in [("end", "atEnd"), ("filed", "atFiling")]:
            at = row["effective"] <= row[day] and (row["on"] is None or row[day] < row["on"])
            require(at == expect[fact], "Check the certificate calendar")
        row["verdict"] = OUTCOMES[expect["result"]]
        row["rule"] = REGIMES[expect["regime"]]
        row["stage"] = PHASES[row["phase"]]
        row["action"] = ACTIONS[row["event"]] if row["on"] else None
    return [(label, [by_id[key] for key in group]) for label, group in BUNDLES]


def filing_cases():
    rows = read(STUDY / "procedure/model/cases.json")
    require([r["pattern"] for r in rows] == list(TRIALS), "Check the six filing cases")
    for row in rows:
        require(row["start"] == "2024-10-30" and row["last"] == "2024-12-31"
                and row["filed"] == "2025-03-20" and row["last"] < row["upload"] <= row["filed"],
                "A different period in the filing study")
        facts = [row["effective"] <= row[k] <= row["through"] for k in ("last", "upload", "filed")]
        end, sent, filed = facts
        expect = [end or filed, filed, (end or filed) and sent, end or sent, sent]
        require("".join(str(int(q)) for q in facts) == row["pattern"] and row["passes"] == expect,
                "Filing answers disagree with effective days")
        row.update(title=TRIALS[row["pattern"]], facts=facts,
                   next_day=(date.fromisoformat(row["through"]) + timedelta(days=1)).isoformat())
    checks = []
    for i, (title, note) in enumerate(CANDIDATES):
        values = [r["passes"][i] for r in rows]
        checks.append(dict(title=title, note=note, values=values, key="".join(str(int(v)) for v in values[:3])))
    require(len({r["key"] for r in checks}) == len(checks), "Cases fail to distinguish the five checks")
    return dict(cases=rows, rules=checks)


CONVERSION_DATES = ("ordinary_application", "ordinary_grant", "enquiry", "application", "decision")
CONVERSION_LABELS = ("Ordinary application", "Ordinary grant", "First enquiry", "Complete application", "Decision")
CHECK_NAMES = {"ordinary_application": "Application", "ordinary_grant": "Grant",
               "enquiry": "Enquiry", "application": "Application", "decision": "Decision"}


def conversion():
    """Recalculate every displayed result before exposing the question tree."""
    record = read(STUDY/"conversion/cases.json")
    tree = record["adaptive"]
    experiment = record["experiment"]
    codes = ["1000", "0012", "0001", "0002", "0022", "0122"]
    lettering = dict(zip(codes,"ABCDEF",strict=True))
    require(set(codes)==set(tree["order"]) and len(tree["order"])==6,"Decision table keys")
    require(experiment["regimes"]["distinct"]["examples"]==[sorted(codes)],"Minimum file set")
    require(record["calendar"]["last"]=="2025-04-29" and
            record["calendar"]["opened"]=="2024-10-30","Conversion boundaries")
    files=[]
    for code in codes:
        example=experiment["cases"][code]
        dates = [date.fromisoformat(example["events"][k]) for k in CONVERSION_DATES]
        require(dates==sorted(set(dates)) and dates[2]>=date(2024,10,30),"Date order")
        # The reading edition prints the shared dates once before the table.
        grant = date(2024,11,22) if code=="1000" else date(2024,10,16)
        require(dates[:2]==[date(2024,9,4),grant] and all(d.year==2025 for d in dates[2:]),
                "Shared dates in the printed exercise")
        late=[date(2025,4,29),date(2025,4,30)]
        values=[early < date(2024,10,30) and event <= end
                for early in dates[:2] for event in (dates[3],dates[2],dates[4]) for end in late]
        require(values==example["passes"],"Conversion answers")
        files.append(dict(code=code,letter=lettering[code],dates=example["events"],values=values))
    rules=[]
    require(len(experiment["rules"])==12,"Conversion rule count")
    for i,items in enumerate(product(CONVERSION_DATES[:2],("application","enquiry","decision"),(29,30)),1):
        first,later,last=items
        rule=experiment["rules"][i-1]
        require(rule==dict(id=i,ordinary=first,later=later,last=f"2025-04-{last}"),"Conversion rule order")
        yes=[r["letter"] for r in files if r["values"][i-1]]
        rules.append(dict(id=i,first=CHECK_NAMES[first],later=CHECK_NAMES[later],last=last,
                          passes=", ".join(yes) or "None",path=tree["paths"][str(i)]))
    require(len(rules)==len(experiment["rules"])==len({r["passes"] for r in rules})==12
            and rules[0]["passes"]=="A, C, D","Twelve distinct checks")
    expected={}
    def follow(path,possible):
        entry=tree["steps"][path]
        require(possible==entry["candidates"] and possible and len(path)<=4,"Conversion path")
        if len(possible)==1:
            n,=possible
            require(n==entry["rule"] and rules[n-1]["path"]==path,"Conversion endpoint")
            expected[path]=dict(rule=n,count=1)
        else:
            key=lettering[entry["example"]]
            expected[path]=dict(letter=key,count=len(possible))
            values=files[ord(key)-65]["values"]
            for symbol in "YN":
                follow(path+symbol,[n for n in possible if values[n-1]==(symbol=="Y")])
    follow("",list(range(1,13)))
    require(set(expected)==set(tree["steps"]) and rules[0]["path"]=="YNYY","Unreachable tests")
    return dict(files=files,rules=rules,steps=expected,events=list(zip(CONVERSION_DATES,CONVERSION_LABELS)))
