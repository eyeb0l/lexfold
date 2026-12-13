"""Independent court-marker and report scans. The pair unit is the junction between them."""
from __future__ import annotations

from dataclasses import dataclass
import re

FAMILIES = ("UKSC", "UKHL", "UKPC", "EWCA", "EWHC")
DIVISIONS = ("Admin", "Ch", "Comm", "QB", "KB", "Fam", "Pat", "TCC", "Admlty", "IPEC", "COP")
# Closed vocabulary of report series found adjacent to an in-scope court marker.
# The coverage denominator for reports deliberately uses just these names.
NAMES = (
    "AC", "ACD", "All ER", "All ER (Comm)", "BCC", "BCLC", "BLR", "BMLR", "BPIR",
    "Bus LR", "Ch", "CLC", "Costs LR", "CP Rep", "Cr App R", "Cr App R (S)", "EGLR",
    "EMLR", "Env LR", "ETMR", "Fam", "Fam Law", "FCR", "FLR", "FSR", "HLR", "ICR",
    "Imm AR", "INLR", "Inquest LR", "IRLR", "JP", "JPL", "KB", "L & TR", "Lloyd’s Rep",
    "Lloyd’s Rep FC", "Lloyd’s Rep IR", "Lloyd’s Rep Med", "LRC", "Med LR", "MHLR", "NI",
    "NPC", "P & CR", "PIQR", "PNLR", "PTSR", "QB", "RPC", "RTR", "SC (UKSC)", "SLT",
    "STC", "WLR", "WTLR",
)
ALTERNATES = ("Lloyd's Rep", "W.L.R.", "P&CR")
FORMS = NAMES + ALTERNATES


def spell(s):
    return r"[. ]*".join(s)


COURTS = "(?:" + "|".join(map(spell, FAMILIES)) + ")"
MARKER = re.compile(rf"(?<![a-z]){COURTS}(?![a-z])", re.I)
UNIT = "|".join(DIVISIONS)
# The marker is the anchor even if a page number is absent. UKPC D1 and 1
# are kept distinct. Parentheses around a High Court division are significant.
NEUTRAL = re.compile(
    rf"\[ *(?P<year>[0-9]{{4}}) *\] *(?P<family>{COURTS})(?![a-z])"
    rf"(?: +(?P<kind>Civ|Crim|D))? *(?P<num>[1-9][0-9]*)(?!\w)"
    rf"(?: *\( *(?P<division>{UNIT}) *\))?", re.I)
FAMILIES_BY_CASE = {s.casefold(): s for s in (*DIVISIONS, "Civ", "Crim", "D")}
YEAR = r"(?P<year>\[ *[0-9]{4} *\]|\( *[0-9]{4} *\))"
VOL = r" *(?:(?P<volume>[1-9][0-9]*) *)?"
LABEL = "|".join(re.escape(s) for s in sorted(FORMS, key=len, reverse=True))
# PIQR numbers include a part letter. ETMR occasionally encloses its number
# in brackets. Preserve both rather than silently equating them with plain pages.
# "240per", "1163per", "736the" and "807at" are four HTML word joins.
REPORT = re.compile(YEAR + VOL + rf"(?P<series>{LABEL}) *"
                    r"(?P<page>(?:[PQ] *)?[1-9][0-9]*|\[[1-9][0-9]*\])"
                    r"(?=\b|(?<=\])|(?:per|the|at)\b)", re.I)
SCOTTISH = re.compile(r"(?<!\d)(?P<year>\d{4}) (?P<series>SC \((?:UKSC|PC)\)) (?P<page>\d+)\b")
GAP = re.compile(r"[ ,;:.]*")
STANDARD_GAPS = {", ", "; "}


@dataclass(frozen=True)
class Neutral:
    year: str
    court: str
    num: str
    division: str = ""

    @property
    def label(self):
        suffix = f" ({self.division})" if self.division else ""
        join = "" if self.court == "UKPC D" else " "
        return f"[{self.year}] {self.court}{join}{self.num}{suffix}"

    @property
    def missing(self):
        return self.court == "EWHC" and not self.division

    @property
    def broad(self):
        return self.year, self.court, self.num


@dataclass(frozen=True)
class Report:
    year: str
    volume: str
    series: str
    page: str

    @property
    def label(self):
        return " ".join(filter(None, (self.year, self.volume, self.series, self.page)))

    @property
    def variant(self):
        clean = re.sub(r"[. ’']", "", self.series).casefold()
        return next(s for s in NAMES if re.sub(r"[. ’']", "", s).casefold() == clean)


def family_id(value):
    return re.sub("[. ]", "", value).upper()


def neutral(m):
    family = family_id(m["family"])
    kind = FAMILIES_BY_CASE.get((m["kind"] or "").casefold(), "")
    division = FAMILIES_BY_CASE.get((m["division"] or "").casefold(), "")
    if family == "EWCA" and kind not in {"Civ", "Crim"}:
        return None
    if kind and family != "EWCA" and (family, kind) != ("UKPC", "D"):
        return None
    if division and family != "EWHC":
        return None
    return Neutral(m["year"], (family + " " + kind).strip(), m["num"], division)


def report(m):
    page = m["page"].replace(" ", "")
    series = m["series"].casefold()
    if (page[0] in "PQ") != (series == "piqr") or (page[0] == "[" and series != "etmr"):
        return None
    return Report(m["year"].replace(" ", ""), m.groupdict().get("volume") or "", m["series"], page)


def gap(text, left, right):
    return left <= right and GAP.fullmatch(text, left, right) is not None


def reports(text):
    for m in REPORT.finditer(text):
        if (entry := report(m)) is not None:
            yield m, entry


def find_junctions(text, at):
    """Both directions, confined to the neutral citation beginning at this marker."""
    for m in NEUTRAL.finditer(text):
        if m.start("family") != at:
            continue
        n = neutral(m)
        if n is None:
            break
        for r, item in reports(text):
            if gap(text, m.end(), r.start()):
                yield n, item, m, r, text[m.end():r.start()], "NR"
            if gap(text, r.end(), m.start()):
                yield n, item, m, r, text[r.end():m.start()], "RN"
        return
