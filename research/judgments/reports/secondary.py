"""Challenge the PDF extraction with pypdf. No network or general text output."""
from __future__ import annotations

from bisect import bisect_right
from contextlib import closing
from io import BytesIO
import re
from unicodedata import normalize

from evidence import digest, direct, require, starts
from grammar import MARKER, reports
from observations import extract


def pdf_text(binary):
    from pypdf import PdfReader
    with closing(PdfReader(BytesIO(binary))) as pdf:
        pages = []
        for page in pdf.pages:
            text = page.extract_text()
            text = re.sub(r"(?m)^\s*Page\s+\d+\s*$", " ", text)
            text = re.sub(r"(?<=\w)-[ \t]*\r?\n[ \t]*(?=[a-z])", "", text)
            pages.append(" ".join(normalize("NFKC", text).replace("\u00ad", "").split()))
    return pages


def literal(mark):
    require(mark.order != "RN", "Extend page alignment for report-first examples")
    return mark.raw + mark.separator + mark.report_text


def align(text, index, expected, before):
    """Locate both edges of the printed string on either side of the court marker."""
    prefix = "".join(expected[:before].split())
    suffix = "".join(expected[before:].split())
    left = index
    right = index
    for c in reversed(prefix):
        while left > 0 and text[left-1].isspace():
            left -= 1
        require(left > 0 and text[left-1] == c, "Different prefix in second extraction")
        left -= 1
    for c in suffix:
        while right < len(text) and text[right].isspace():
            right += 1
        require(right < len(text) and text[right] == c, "Different suffix in second extraction")
        right += 1
    require(right == len(text) or not (text[right-1].isdigit() and text[right].isdigit()),
            "Unconsumed number")
    return left, right


def collect(pages, primary):
    """Preserve the independently parsed junctions before allowing spacing changes."""
    text = " ".join(pages)
    offsets = starts(pages)
    joined = {k for k, v in direct(text, list(reports(text)))}
    tests = []
    for marker, original in zip(MARKER.finditer(text), extract(primary), strict=True):
        left, right = align(text, marker.start(), literal(original), original.marker - original.start)
        reaches = marker.start() in joined
        joined.discard(marker.start())
        tests.append([1 + bisect_right(offsets, left), 1 + bisect_right(offsets, right-1),
                      text[left:right], reaches])
    require(not joined, "Additional junction in second extraction")
    return dict(sha256=digest(text), pages=len(pages)+1, checks=tests)


def check(secondary, primary):
    require(secondary["pages"] == len(primary["starts"])+1, "Page count changed")
    require(re.fullmatch(r"[a-f0-9]{64}", secondary["sha256"]), "Missing second extraction digest")
    results, misses, changes = {}, {}, []
    for i, (test, mark) in enumerate(zip(secondary["checks"], extract(primary), strict=True)):
        page, last, printed, recognised = test
        expect = literal(mark)
        require("".join(printed.split()) == "".join(expect.split()), "Different printed citation")
        first = 1 + bisect_right(primary["starts"], mark.start)
        through = 1 + bisect_right(primary["starts"], mark.start + len(expect)-1)
        require([page, last] == [first, through], "Different page reference")
        require(type(recognised) is bool and recognised == bool(direct(printed, list(reports(printed)))),
                "Secondary parse does not replay")
        wanted = mark.status in {"pair", "division omitted, paired"}
        if recognised != wanted:
            require(wanted, "Additional citation in second extraction")
            misses[i] = printed
        if printed != expect:
            changes.append(i)
        results[i] = recognised
    return results, misses, changes
