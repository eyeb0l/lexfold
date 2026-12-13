"""Page-specific readings of the as-made instruments and explanatory memoranda."""
import gzip
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

# Independent of the CLML parser. Keep case, punctuation and the two different dashes.
READINGS = {
    "made": {
        1: ["come into force on 1st April 2024.",
            "not later than the date on which the claim is made or amended by the company"],
        2: ["Step 1 of section 117CA, Part 14A", "Additional information to be provided in relation to creative claims"],
        3: ["Details of claim(s) (a) type or types of relief claimed, and (b) number of productions claimed per relief type.",
            "Complete for every individual production (a) name of production,",
            "(d) full relief and/or credit computation expenditure breakdown."],
        4: ["(iii) whether a touring rate is being claimed. (h) for expenditure credits, Film Tax Relief, "
            "High-End Television Tax Relief, Children’s Television Tax Relief and Video Games Tax Relief. "
            "(i) British Film Institute certificate reference number, (ii) British Film Institute certificate(s), "
            "and (iii) reason why the production name does not match the name on the certificate, where applicable.",
            "Per relief type – cultural"],
        5: ["Per relief type – for each strand", "At company level for claims including the Audio-visual",
            "The amount given by Step 4 of section 1179CA"]
    },
    "first": {
        1: ["come into force on 15th April 2025.", "Act 2009(b) on or after 15th April 2025."],
        2: ["(c) in sub-paragraph (b), for “section 117CA” substitute “section 1179CA”;",
            "Exhibition Tax Relief”, for “.” substitute “; and”; (e) after sub-paragraph (b) insert “; and",
            "(ii) after paragraph (g)(iii) insert “, and (iv) touring information,",
            "(f) in paragraph (h)— (i) for “expenditure credits, Film Tax Relief, High-End Television Tax Relief, "
            "Children’s Television Relief and Video Games Tax Relief.” substitute “films, television programmes and video games:”;"],
        3: ["(ii) omit the “and” at the end of sub-paragraph (ii); (iii) omit sub-paragraph (iii); "
            "(g) after paragraph (h) insert the following new paragraphs—",
            "(j) for productions subject to a claim under Parts 15 to 15E", "(k) for Certified low-budget films:"],
        4: ["(a) “Per relief type - cultural", "(b) “Per relief type - for each strand"]
    },
    "second": {
        1: ["come into force on 1st April 2026.", "Act 2009(b) on or after 6th April 2026."],
        2: ["(a) for the purpose of a claim under Parts 14A to 15B", "(b) for the purpose of a claim under Parts 15C to 15E",
            "(aa) where a claim relates to 11 or more productions, the 10 productions",
            "(ii) intends to make a claim for relief under Part 13"],
        3: ["(a) in paragraphs (e), (f), and (g), at the end of the opening text and before “:”,",
            "(b) in paragraph (j), for “15E” substitute “15B, or each of the highest value productions "
            "subject to a claim under Parts 15C to 15E”.",
            "(4) Omit the entry relating to the topic “At company level for claims including the Audio-visual "
            "Expenditure Credit and/or Video Games Expenditure Credit”."]
    },
    "memorandum24": {
        2: ["improved processing of claims and risk assessment.",
            "The introduction of the online form collates the majority of information"],
        3: ["available for optional completion from 19 February 2024"]
    },
    "memorandum25": {
        2: ["The new version will ask for the same information per production, and automatically "
            "calculate combined totals for customers."],
        4: ["Regulation 6(3)(f)(i) amends Table 1 of the 2024 regulations, which was reported by "
            "the Select Committee on Statutory Instruments for defective drafting and failure to define terms."]
    },
    "memorandum26": {
        2: ["As of 6 April 2026, a new supplementary page was added to the CT600 Company Tax Return (the CT600P).",
            "some new information items to help HMRC risk assess claims.",
            "companies only need to provide full details of up to ten productions,"]
    },
}


def check_page(engine, name, number, content):
    compact = "".join(content.split())
    for phrase in READINGS[name][number]:
        if compact.count("".join(phrase.split())) != 1:
            raise ValueError(f"{engine} {name} p {number} expected one occurrence of {phrase!r}")


def verify_print(pdfs):
    import pypdf
    import pypdfium2

    folder = Path(__file__).resolve().parents[1] / "electronic" / "evidence"
    records = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    counts = [0, 0]
    for name, pages in READINGS.items():
        memo = name.startswith("memorandum")
        if memo:
            record = records[name + ".pdf"]
            raw = gzip.decompress((folder / (name + ".pdf.gz")).read_bytes())
            if record["http"] != 200 or sha256(raw).hexdigest() != record["sha256"]:
                raise ValueError(name + " checksum or HTTP status")
        else:
            raw = pdfs[name]
        reader = pypdf.PdfReader(BytesIO(raw))
        with pypdfium2.PdfDocument(raw) as document:
            for number, phrases in pages.items():
                check_page("pypdf", name, number, reader.pages[number - 1].extract_text())
                page = document[number - 1]
                layer = page.get_textpage()
                try:
                    check_page("PDFium", name, number, layer.get_text_bounded())
                finally:
                    layer.close()
                    page.close()
                counts[int(memo)] += len(phrases)
    print(f"{counts[0]} instrument and {counts[1]} memorandum passages in each engine. "
          f"pypdf {pypdf.__version__}, pypdfium2 {pypdfium2.PYPDFIUM_INFO}.")
