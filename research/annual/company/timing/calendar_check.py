"""A calendar reading independent of the ordinal and Boolean proof definitions."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, fields, replace
from datetime import date, timedelta
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ASSENT = date(2025, 3, 20)
LAST_START = date(2024, 10, 30)
DAY = timedelta(days=1)
PHASES = ("pre", "completed", "abandoned")
FORMS = ("interim", "final")
EVENTS = ("none", "expiry", "supersession", "revocation")
STATES = ("failed", "open", "met")
KINDS = {"pre": {"interim"}, "completed": {"final"}, "abandoned": {"interim", "final"}}
DATES = ("start", "end", "filed", "claim", "effective", "on")


def require(test, message):
    if not test:
        raise ValueError(message)


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "Repeated JSON key")
    return obj


@dataclass(frozen=True)
class Facts:
    start: date
    end: date
    filed: date
    claim: date
    effective: date
    event: str
    on: date | None
    direction: bool
    phase: str
    certificate: str
    accompanies: bool
    completion: str | None

    def check(self, *, worked=False):
        require(self.start <= self.end < min(self.filed, self.claim), "Dates out of order")
        require(self.phase in PHASES and self.certificate in FORMS, "Unrecognised phase or certificate")
        require(type(self.direction) is bool and type(self.accompanies) is bool, "Expected a Boolean")
        require(self.completion in (STATES if self.phase == "pre" else (None,)), "Completion link")
        require(self.event in EVENTS and (self.event == "none") == (self.on is None), "Event and date")
        require(self.on is None or self.on > self.effective, "Empty certificate interval")
        require(self.event == "revocation" or not self.direction, "Direction outside this model")
        require(self.event != "revocation" or self.on != self.filed, "Intraday revocation")
        require(self.event not in ("expiry", "supersession") or self.certificate == "interim",
                "Only interim certificates can expire or be superseded here")
        if worked:
            require(self.claim == self.filed, "Worked cases use the claim-bearing submission")
            require(self.phase != "abandoned" or self.certificate != "final",
                    "A final certificate presupposes actual completion")

    def wire(self):
        def number(d):
            return d.toordinal() if d else 0

        values = [number(getattr(self, k)) for k in DATES[:5]]
        values += [EVENTS.index(self.event), number(self.on), int(self.direction),
                   PHASES.index(self.phase), FORMS.index(self.certificate), int(self.accompanies),
                   STATES.index(self.completion or "met")]
        return ",".join(map(str, values))


def evaluate(f: Facts):
    """First reconstruct the calendar at filing, then review the complete history.

    Treat an unprotected revocation as an empty interval once known. The old
    rule can also remove a historical route on an ordinary lapse. The amended
    rules use the relevant day or days of the surviving interval.
    """
    through = f.on - DAY if f.on else date.max
    at_end = f.effective <= f.end <= through
    at_filing = f.effective <= f.filed <= through
    former = f.claim < ASSENT
    early = f.start <= LAST_START
    regime = "former" if former else "transition" if early else "ordinary"
    withdrawn = f.event == "revocation" and not f.direction
    ceased = f.event == "expiry" or withdrawn
    if former:
        reference = at_end
        loss = ceased and f.on > f.end
    else:
        reference = at_filing or (early and at_end)
        loss = withdrawn and f.on > f.filed
    date_test = reference and not (withdrawn and f.on < f.filed)
    right_kind = f.certificate in KINDS[f.phase]
    possible = right_kind and f.accompanies
    provisional = possible and date_test and not (former and ceased and f.on <= f.filed)

    # Review at the end of the supplied history. Compute this independently
    # of the explicit subsection (6) flag and of the submission verdict.
    survives = possible and reference and not (ceased if former else withdrawn)
    result = (f.completion or "met") if survives else "failed"
    if not f.accompanies:
        reason = "missing"
    elif not right_kind:
        reason = "kind"
    elif not reference:
        reason = "timing"
    elif withdrawn:
        reason = "revoked"
    elif not survives:
        reason = "cessation"
    elif result == "failed":
        reason = "completion"
    else:
        reason = result
    require(survives == (provisional and not loss), "Calendar and trigger disagree")
    return dict(regime=regime, atEnd=at_end, atFiling=at_filing, dateTest=date_test,
                provisional=provisional, loss6=loss, survives=survives, result=result, reason=reason)


def case(row):
    names = {field.name for field in fields(Facts)}
    require(set(row) == names | {"id", "title", "note", "expect"}, "Case fields")
    require(re.fullmatch(r"[a-z][a-z0-9-]+", row["id"]), "Case identifier")
    require(all(isinstance(row[k], str) and row[k].strip() for k in ("title", "note")), "Case wording")
    values = {key: row[key] for key in names}
    for key in DATES:
        if key == "on" and values[key] is None:
            continue
        raw = values[key]
        require(isinstance(raw, str), "Calendar date required")
        values[key] = date.fromisoformat(raw)
        require(values[key].isoformat() == raw, "Use YYYY-MM-DD")
    f = Facts(**values)
    f.check(worked=True)
    require(json.dumps(evaluate(f), sort_keys=True) == json.dumps(row["expect"], sort_keys=True),
            "Changed case expectation " + row["id"])
    return f


def worked():
    rows = json.loads((HERE / "cases.json").read_text(encoding="utf-8"), object_pairs_hook=unique)
    require(type(rows) is list and rows, "Missing worked cases")
    result = {row["id"]: case(row) for row in rows}
    require(len(rows) == len(result) == len(set(result.values())), "Duplicate case identifier or facts")
    return result


def neighbours(day):
    return day - DAY, day, day + DAY


def grid():
    """Cross the claim, submission and accounting dates independently.

    This is a diagnostic grid. The claim may differ from the filing date,
    and certificate histories need not represent attainable filings.
    """
    for start, end, filed, claim in product(neighbours(LAST_START), neighbours(date(2024, 12, 31)),
                                            neighbours(ASSENT), neighbours(ASSENT)):
        days = neighbours(end) + neighbours(filed)
        for effective, form in product(days, FORMS):
            events = [("none", None, False)]
            for on in days:
                if on <= effective:
                    continue
                if form == "interim":
                    events.extend([("supersession", on, False), ("expiry", on, False)])
                if on != filed:
                    events.extend([("revocation", on, False), ("revocation", on, True)])
            for (event, on, direction), phase, attached in product(events, PHASES, (False, True)):
                for review in STATES if phase == "pre" else (None,):
                    yield Facts(start, end, filed, claim, effective, event, on, direction,
                                phase, form, attached, review)


def probes():
    """Paired probes. Each changes a single field of the calendar."""
    # The first two are deliberately decoupled. They distinguish the statutory
    # test being read even though normal claim-bearing returns tie these dates.
    base = Facts(LAST_START + DAY, date(2024, 12, 31), ASSENT, ASSENT,
                 ASSENT, "none", None, False, "pre", "interim", True, "open")
    lapsed = replace(base, effective=date(2024, 12, 31), event="expiry", on=date(2025, 2, 1))
    yield "claim", replace(base, claim=ASSENT - DAY), base
    yield "filed", replace(base, filed=ASSENT - DAY), base
    yield "start", lapsed, replace(lapsed, start=LAST_START)
    yield "end", replace(lapsed, start=LAST_START, end=date(2024, 12, 30)), replace(lapsed, start=LAST_START)


def subsequent(f: Facts, later_start: date, later_claim: date):
    """Sensitivity only. Keep the completion return and vary the choice of period."""
    f.check(worked=True)
    require(f.phase != "pre" and later_start > f.end and later_claim >= ASSENT and
            later_claim > max(f.filed, later_start), "Expected a later amended claim")
    # Reconstruct when the attached completion certificate was in force.
    history = evaluate(f)
    if not f.accompanies or f.certificate not in KINDS[f.phase]:
        return False, False
    if f.event == "revocation" and not f.direction and f.on < f.filed:
        return False, False
    if history["atFiling"]:
        return True, True
    if not history["atEnd"]:
        return False, False
    return f.start <= LAST_START, later_start <= LAST_START


def report():
    examples = worked()
    patterns = Counter()
    requests, expected = [], []
    digest = sha256()

    def add(f):
        f.check()
        result = evaluate(f)
        request = f.wire()
        answer = ",".join(str(result[k]).lower() for k in (
            "regime", "atEnd", "atFiling", "dateTest", "provisional", "loss6", "survives", "result"))
        digest.update(f"{request}={answer}\n".encode())
        requests.append(request + "\n")
        expected.append(answer + "\n")
        return result

    for f in examples.values():
        add(f)
    changes = []
    for key, left, right in probes():
        a, b = add(left), add(right)
        require([k for k in DATES if getattr(left, k) != getattr(right, k)] == [key] and
                replace(left, **{key: getattr(right, key)}) == right and
                not a["survives"] and b["survives"], "Missing independent contrast for " + key)
        changes.append(dict(changed=key, before=vars(left), after=getattr(right, key),
                            regimes=[a["regime"], b["regime"]], survives=[False, True]))
    # Four later-claim probes. Only the positive completion limb is evaluated.
    completion = replace(examples["abandoned-interim"], start=LAST_START)
    later_start, later_claim = date(2025, 1, 1), date(2026, 3, 20)
    sensitivity = []
    for f in (replace(completion, event="expiry", on=date(2025, 2, 1)), completion,
              replace(completion, event="revocation", on=date(2025, 2, 1)),
              replace(examples["completed-final"], start=LAST_START)):
        a, b = subsequent(f, later_start, later_claim)
        request = f"S,{later_claim.toordinal()},{later_start.toordinal()},{f.wire()}"
        answer = f"{a},{b}".lower()
        requests.append(request + "\n")
        expected.append(answer + "\n")
        digest.update(f"{request}={answer}\n".encode())
        sensitivity.append(dict(completion=vars(f), later_start=later_start, later_claim=later_claim,
                                use_completion_start=a, use_later_start=b))
    for f in grid():
        result = add(f)
        patterns[(result["regime"], result["result"])] += 1
    by_regime = {r: {s: patterns[r, s] for s in STATES} for r in ("former", "transition", "ordinary")}
    summary = dict(cases=len(examples), contrasts=json.loads(json.dumps(changes, default=str)),
                   later_periods=json.loads(json.dumps(sensitivity, default=str)),
                   diagnostic_rows=sum(patterns.values()), outcomes=by_regime,
                   trace_rows=len(requests), trace_sha256=digest.hexdigest())
    return summary, "".join(requests), "".join(expected)
