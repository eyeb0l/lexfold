"""Compare clause 17 across two prints, two amendment lists and two memoranda."""

import argparse
import json
import re
from hashlib import sha256
from itertools import pairwise
from pathlib import Path
from unicodedata import normalize

HERE = Path(__file__).resolve().parent
NOTICE = ("notice", "marshalled")
PAGES = {
    "bill-introduced": (14, 15),
    "bill-amended": (17, 18),
    "memo-introduced": (7,),
    "memo-amended": (7,),
    "notice": (2, 3),
    "marshalled": (3,),
}
BASE = (
    "https://www.niassembly.gov.uk/globalassets/documents/legislation/bills/"
    "executive-bills/mandate-2022-2027/adult-protection-bill/"
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(text, *, compact=False):
    sep = "" if compact else " "
    return sha256(sep.join(normalize("NFC", text).split()).encode()).hexdigest()


def extract(documents, name, receipt):
    import pypdfium2 as pdfium

    file = documents / (name + ".pdf")
    raw = file.read_bytes()
    require(
        len(raw) == receipt["bytes"] and sha256(raw).hexdigest() == receipt["sha256"],
        "Different PDF for " + name,
    )
    pages = []
    with pdfium.PdfDocument(raw) as doc:
        for number in PAGES[name]:
            page = doc[number - 1]
            text = page.get_textpage()
            try:
                pages.append(text.get_text_bounded().replace("\r", ""))
            finally:
                text.close()
                page.close()
    return "\n".join(pages)


def bill(text, count):
    # Remove the specific folios, running title and marginal line numbers.
    text = re.sub(
        r"(?m)^(?:10 Adult Protection Bill|Adult Protection Bill 11|"
        r"Part 1—Protection of adults at risk of harm) *$",
        "",
        text,
    )
    text = re.sub(r"(?m)^(?:5|10|15|20|25|30|35|40)(?:$| )", "", text)
    text = " ".join(text.split())
    section = text[text.index("17.—(1) ") : text.index("Visits: supplementary")]
    # Each marker includes the first words to avoid splitting cross-references.
    starts = ["(1) Except", "(2) Subsection", "(3) In particular", "(4) Nothing"]
    if count == 6:
        starts += ["(5) In this section", "(6) A reference"]
    else:
        starts += [
            "(5) Nothing",
            "(6) In this section",
            "(7) A reference",
            "(8) In this section",
        ]
    require(
        len(starts) == count and all(section.count(s) == 1 for s in starts),
        "Check subsection markers",
    )
    offsets = [section.index(s) for s in starts] + [len(section)]
    require(offsets == sorted(set(offsets)), "Check subsection ordering")
    result = {}
    for i, (a, b) in enumerate(pairwise(offsets), 1):
        clause = section[a:b].partition(") ")[2]
        # PDFium joins two pairs of adjacent words in both amendment lists.
        result[str(i)] = digest(clause, compact=count == 8 and i in (5, 8))
    return result


def insertions(text, made):
    text = " ".join(text.split())
    found = {}
    for order, line, number in [(6, 10, "4A"), (7, 20, "7")]:
        start = f"Clause 17, Page 11, Line {line} At end insert— ‘({number}) "
        if made:
            start = f"Amendment {order} [Made] " + start
        body, end, _ = text.partition(start)[2].partition("’ Minister of Health")
        require(body and end, "Missing amendment " + str(order))
        found[number] = digest(body, compact=True)
    return found


def memo(text, amended):
    text = " ".join(text.split())
    date = "8 December 2026" if amended else "17 June 2025"
    require(date in text, "Wrong memorandum")
    passage = text.partition("Clause 17: Consent of affected adult ")[2].partition(
        "Clause 18:"
    )[0]
    sentences = [item for item in passage.strip().split(".") if item.strip()]
    require(len(sentences) == (3 if amended else 2), "Check memorandum text")
    return [digest(s + ".") for s in sentences]


def compare(record):
    require(set(record) == set(PAGES), "Six Assembly documents required")
    parts = {}
    for key, row in record.items():
        require(
            row["url"].startswith(BASE)
            and row["url"].endswith(".pdf")
            and row["pages"] == list(PAGES[key])
            and row["observed"].startswith("2026-12-13T")
            and re.fullmatch("[a-f0-9]{64}", row["sha256"]),
            "Check receipt for " + key,
        )
        parts[key] = row["passages"]
        for value in (
            parts[key].values() if isinstance(parts[key], dict) else parts[key]
        ):
            require(re.fullmatch("[a-f0-9]{64}", value), "Invalid digest")
    before = parts["bill-introduced"]
    adopted = parts["marshalled"]
    require(set(before) == set("123456"), "Missing original subsection")
    require(
        set(adopted) == {"4A", "7"} and adopted == parts["notice"],
        "Different amendments",
    )
    expected = {i: before[i] for i in "1234"}
    expected.update(
        {"5": adopted["4A"], "6": before["5"], "7": before["6"], "8": adopted["7"]}
    )
    require(parts["bill-amended"] == expected, "Reconstructed clause differs")
    first, second = parts["memo-introduced"], parts["memo-amended"]
    require(
        len(first) == 2 and len(second) == 3 and second[:2] == first,
        "Check consent summary",
    )


def recover(folder, record):
    for k, row in record.items():
        text = extract(folder, k, row)
        row["pages"] = list(PAGES[k])
        if k in NOTICE:
            row["passages"] = insertions(text, k == "marshalled")
        elif k.startswith("bill-"):
            row["passages"] = bill(text, 8 if k == "bill-amended" else 6)
        else:
            row["passages"] = memo(text, k == "memo-amended")
    return record


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--originals", type=Path, help="Folder containing the six original PDFs"
    )
    args = parser.parse_args()
    raw = (HERE / "observations.json").read_bytes()
    require(
        sha256(raw).hexdigest()
        == "14784611a9611098181082ff61d4c706cc2e42498f4f1c6d7725940c426292a2",
        "Observation changed",
    )
    saved = json.loads(raw)
    compare(saved)
    if args.originals:
        require(recover(args.originals, json.loads(raw)) == saved, "Extraction changed")
    print(
        "Clause 17 verified from",
        "six original PDFs" if args.originals else "recorded signatures",
    )
