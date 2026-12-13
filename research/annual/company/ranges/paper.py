"""Optional independent text extraction from the archived printed Acts."""
from __future__ import annotations

import gzip
from io import BytesIO
import json
import unicodedata

from sources import SITE, captured, digest, read, require


PRINT = [
    ("../../editions", "printed.pdf", "asp/2025/4", {
        18: ["The Scotland Act 1998 is modified by subsections (2) and (3)", "In section 16 (exceptions and relief"]}),
    ("../../blocks/editions", "ukpga_20250036_en.pdf", "ukpga/2025/36", {
        73: ["Act 1992, section 193A is amended in accordance with subsections"],
        97: ["136A Right to statement of trade union rights"],
        122: ["in accordance with subsections (2) and (3)", "236A Detriment on grounds of industrial action"],
        125: ["In section 296", "236A(8)"]}),
    ("../../blocks/editions", "ukpga_20250026_en.pdf", "ukpga/2025/26", {
        112: ["Schedule 14 to the Housing Act 2004", "in accordance with subsections (2) and (4)"],
        114: ["as if made under paragraph 3A"],
        152: ["Section 72 of the Housing Act 2004", "in accordance with subsections (2) to (4)"],
        153: ["it is a defence for them to prove"],
        174: ["Section 212A of the Housing Act 2004", "in accordance with subsections (2) and (3)"],
        175: ["(as the case may be)”.", "Section 237 of the Housing Act 2004", "(as the case may be)."],
        182: ["same extent as the provision amended", "period of two months", "(d) Chapter 3 of Part 4"]}),
    ("../../blocks/editions", "ukpga_20250018_en.pdf", "ukpga/2025/18", {
        166: ["under section 109(6A)", "in subsection (7), for “or (6)”", "(4), (5) or (6A)", "(5), (6) or (6A)"]}),
    ("../../partials/evidence", "asp.pdf", "asp/2025/15", {
        62: ["In section 91 (orders and regulations)", "paragraph 3(3)(b) of schedule 2", "paragraph 6(5) of schedule 2"],
        64: ["such other period specified by the Scottish Ministers by regulations"],
        66: ["The Scottish Ministers may by regulations amend sub-paragraphs (2) and (3)"]}),
    ("../../blocks/limits/evidence", "ukpga_20250031_en.pdf", "ukpga/2025/31", {
        22: ["After subsection (6) (as inserted by subsection (7))"]}),
    ("../../blocks/limits/evidence", "ukpga_20250008_en.pdf", "ukpga/2025/8", {
        223: ["Section 809L", "in accordance with sub-paragraphs to (3) to (8)"]}),
    ("../../blocks/editions", "asp_20250008_en.pdf", "asp/2025/8", {
        44: ["Section 40 of the 1990 Act", "Section 42 of the 1990 Act"],
        45: ["Subsections (4) to (6) are repealed"]}),
]


def folded(text):
    return "".join(unicodedata.normalize("NFKC", text).split())


def inspect(name, body, checks):
    from pypdf import PdfReader
    import pypdfium2

    first = PdfReader(BytesIO(body))
    second = pypdfium2.PdfDocument(body)
    try:
        require(len(first.pages) == len(second), "PDF page count")
        for page, snippets in checks.items():
            for text in (first.pages[page - 1].extract_text(), second[page - 1].get_textpage().get_text_bounded()):
                for words in snippets:
                    require(folded(words) in folded(text), f"{name} file page {page}: {words}")
    finally:
        second.close()


def check_prints(extract=False, originals=None):
    records = []
    for folder, name, key, sample in PRINT:
        family, year, chapter = key.split("/")
        url = SITE + key + f"/pdfs/{family}_{year}{chapter.zfill(4)}_en.pdf"
        body = captured(folder, name, url)
        if extract:
            inspect(name, body, sample)
        records.append(dict(pdf=url, pages=list(sample), sha256=digest(body)))
    archive = json.loads(gzip.decompress(read("../../safeguards/parliament.json.gz")))
    for id_, section, first, last in [("57759", 134, 165, 166), ("61028", 134, 169, 169), ("62274", 133, 171, 172)]:
        item = archive["items"][id_]
        receipt = archive["receipts"][item["url"]]
        sample = {first: ["(as the case may be)”."]}
        sample.setdefault(last, []).append("(as the case may be).")
        if originals is not None:
            body = (originals / receipt["file"]).read_bytes()
            require(digest(body) == receipt["sha256"], "Bill PDF " + id_)
            if extract:
                inspect(receipt["file"], body, sample)
        records.append(dict(pdf=item["url"], title=item["title"], clause=section, pages=list(sample),
                            sha256=receipt["sha256"], full_file="optional"))
    return records
