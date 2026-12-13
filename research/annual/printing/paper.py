"""Fixed, one-based PDF locations. Import either PDF engine only on --pdf."""
from __future__ import annotations

from io import BytesIO
import re
import unicodedata

from catalogue import require

# Act number -> SP Bill number, number of notice PDF pages.
NOTICES = {2: (35, 2), 3: (40, 1), 4: (42, 2), 5: (29, 1), 6: (32, 1),
           8: (25, 8), 9: (17, 3), 10: (39, 2), 11: (49, 2), 12: (26, 3),
           13: (45, 3), 14: (52, 2)}
LATE = "Power to make provision about late applications for assistance"
DEADLINE = "Re-determination and appeal deadlines in exceptional circumstances"
BRACKET = "in subsection (4)(b)(i) (as modified by section 4(2)(b)(i))"
SUPPORT = "(7) Subsection (6)(b) does not preclude the same person"
COVERAGE = {
    "02-passed.pdf": (58, {9: ["3A " + LATE], 10: ["4 " + DEADLINE, "in accordance with section 40"],
                           13: ["7 New determination of entitlement after error", BRACKET]}),
    "asp2.pdf": (59, {11: ["4 " + LATE], 12: ["5 " + DEADLINE, "in accordance with section 40"],
                      15: ["8 New determination of entitlement during appeal", BRACKET]}),
    "12-passed.pdf": (128, {54: ["22G Special measures under section 22F", SUPPORT],
                            78: ["an order is made under section 59(1)(a)(i)"]}),
    "asp12.pdf": (129, {56: ["22G Special measures under section 22F", "(6) The supporter"],
                        57: [SUPPORT], 80: ["an order is made under section 94(2)(a)(i)"]}),
}
for act, (bill, pages) in NOTICES.items():
    COVERAGE[f"{act:02}-notice.pdf"] = (pages, {1: [
        f"Printing changes after the Bill as passed (SP Bill {bill}B)",
        "prior to Royal Assent",
        "Printing changes will not be made that would alter the legal effect of the Bill.",
    ]})
COVERAGE["02-notice.pdf"][1][1].extend(
    ["7 11 25 Cross-heading changed", "7 11 26 Section title changed"])
COVERAGE["03-notice.pdf"][1][1].append("38 24 21 Update cross-reference to subsection (4)(a)")
COVERAGE["04-notice.pdf"][1][1].extend(
    ["2ZB 3 35", "(2)(b)(iii) or (iv)", "2ZC 4 29", "(2)(b)(ii)"])
COVERAGE["08-notice.pdf"][1][1].extend([
    "Section 8 5 35", "“subsection (4)(b)” changed to “subsection (6)”",
    "Section 8 6 35", "“subsection (8)” changed to “subsection (9)”",
])
COVERAGE["11-notice.pdf"][1][1].extend(
    ["7 3 23 “(see subsection (2))” added", "14 10 35 Reference to paragraph (b) added"])
COVERAGE["11-notice.pdf"][1][2] = ["Schedule 1 34 19 Cross-reference updated to refer to paragraph (a)"]
COVERAGE["12-notice.pdf"][1][2] = ["60A 70 21 Cross-reference updated to section 59(2)(a)(i)"]


def compact(text):
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", text)).casefold()


def check_markers(name, page, text):
    for fragment in COVERAGE[name][1][page]:
        require(compact(fragment) in compact(text), f"{name}, PDF page {page}, check {fragment!r}")


def replay(pdfs):
    import pypdf
    import pypdfium2 as pdfium

    require(set(pdfs) == set(COVERAGE), "Unexpected set of print controls")
    for name, (count, wanted) in COVERAGE.items():
        data = pdfs[name]
        with pypdf.PdfReader(BytesIO(data)) as a, pdfium.PdfDocument(data) as b:
            require(len(a.pages) == len(b) == count, f"Page count for {name}")
            for page in wanted:
                check_markers(name, page, a.pages[page-1].extract_text())
                sheet = b[page-1]
                text = sheet.get_textpage()
                try:
                    check_markers(name, page, text.get_text_range())
                finally:
                    text.close()
                    sheet.close()
    return {"pypdf": pypdf.__version__, "pypdfium2": str(pdfium.PYPDFIUM_INFO),
            "pdfium": str(pdfium.PDFIUM_INFO)}
