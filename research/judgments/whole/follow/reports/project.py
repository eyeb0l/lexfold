"""Extract reference numbers and document identities. Keep full reports outside the distribution."""
from contextlib import closing
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re
from urllib.parse import unquote
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
OP = "http://publications.europa.eu/resource/"
CELEX = OP + "celex/"
SWISS = "62015CJ0272"
WORK = "dc604c51-c76d-11e6-a6db-01aa75ed71a1"
RDF = "{http://www.w3.org/1999/02/22-rdf-syntax-ns#}"
CDM = "{http://publications.europa.eu/ontology/cdm#}"
XHTML = "{http://www.w3.org/1999/xhtml}"
AUTHORITY = re.compile(r"EU:C:[0-9]{4}:[0-9]+")
NUMBERS = re.compile(r"[0-9]+")
PARAGRAPHS = (25, 26, 29, 30, 32)
# How many pinpoint numbers follow each ECLI in the two initial reports?
WIDTHS = {25: (), 26: (1, 1, 1, 1), 29: (2, 1, 1), 30: (1, 2, 2), 32: ()}


def require(test, message):
    if not test:
        raise ValueError(message)


def one(values, label):
    values = list(values)
    require(len(values) == 1, f"Expected one {label}, got {len(values)}")
    return values[0]


def clean(text):
    return " ".join(text.split())


def fingerprint(text):
    return sha256(text.encode()).hexdigest()


def fetch(directory, row):
    raw = (directory / row["file"]).read_bytes()
    require(sha256(raw).hexdigest() == row["sha256"] and len(raw) == row["bytes"], "Response changed " + row["url"])
    return raw


def expressions(raw):
    root = ET.fromstring(raw)
    work = one((n for n in root if n.get(RDF+"about") == CELEX+SWISS), "CELEX work")
    prefix = CELEX + SWISS + "."
    links = [n.attrib[RDF+"resource"] for n in work.findall(CDM+"work_has_expression")]
    require(all(link.startswith(prefix) and re.fullmatch("[A-Z]{3}", link[len(prefix):]) for link in links)
            and len(set(links)) == len(links), "Unexpected language expression")
    return sorted(link[len(prefix):] for link in links)


def check_pdf_identity(raw, entry):
    report = entry["pdf"]
    root = ET.fromstring(raw)
    kind = "pdfa1a" if entry["work"] in (SWISS, "62020CJ0709") else "pdf"
    target = CELEX + entry["work"] + "." + entry["language"]
    manifest = one((node for node in root if node.find(CDM+"manifestation_type") is not None), "PDF metadata")
    require(manifest.findtext(CDM+"manifestation_type") == kind and
            manifest.find(CDM+"manifestation_manifests_expression").get(RDF+"resource") == target,
            "Wrong publication or language")
    item = one(root.iter(CDM+"manifestation_has_item"), "PDF file").attrib[RDF+"resource"]
    require(item.replace("http:", "https:") == report["url"] and
            entry["metadata"]["url"] == report["url"].removesuffix("DOC_1") + "rdf/object/full", "Wrong file")


def extract_numbers(point, text):
    """Read the printed identifier, then numbers following it. Never infer them from hrefs."""
    cases = AUTHORITY.findall(text)
    passages = AUTHORITY.split(text)
    require(len(cases) == len(WIDTHS[point]), f"Judgment count at [{point}]")
    pins = []
    for passage, width in zip(passages[1:], WIDTHS[point]):
        values = NUMBERS.findall(passage)[:width]
        require(len(values) == width, f"Short pinpoint at [{point}]")
        pins.append([int(i) for i in values])
    numbers = NUMBERS.findall(passages[0])
    first = int(numbers[0]) if point != 26 and numbers else None
    return dict(first=first, cases=cases, pins=pins)


def xhtml(raw):
    root = ET.fromstring(raw)
    require(root.tag == XHTML+"html" and root.findtext(XHTML+"head/"+XHTML+"title") == SWISS, "Case identity")
    rows = {}
    for number in PARAGRAPHS:
        key = "point" + str(number)
        middle = one(root.findall(f".//*[@id='{key}']"), "paragraph " + key)
        row = one((tr for tr in root.iter(XHTML+"tr") if middle in tr.iter()), "table row")
        require(len(row) == 2 and middle in row[0].iter() and middle.text == str(number), "Printed marker " + key)
        text = clean("".join(row[1].itertext()))
        figures = extract_numbers(number, text)
        targets, links = [], []
        for a in row[1].iter(XHTML+"a"):
            target = unquote(a.attrib["href"])
            require(target.startswith(OP+"ecli/ECLI:"), "Unexpected internal or non-ECLI link")
            owner, _, marker = target.removeprefix(OP+"ecli/ECLI:").partition("#")
            require(AUTHORITY.fullmatch(owner), "Authority identifier")
            label = clean("".join(a.itertext()))
            if marker:
                require(re.fullmatch("point[0-9]+", marker) and NUMBERS.findall(label) == [marker[5:]],
                        "Different number and fragment")
                links.append([owner, int(marker[5:])])
            else:
                targets.append(owner)
                if len(targets) % 2 == 0:
                    require(label == owner, "Printed ECLI differs from its link")
        require(targets == [auth for auth in figures["cases"] for _ in range(2)],
                "Case-number and ECLI links do not match the printed sequence")
        if number in (29, 30, 32):
            # No anchor in the internal direction. The first digits precede the first case link.
            paragraph = row[1].find(XHTML+"p")
            prefix = paragraph.text or ""
            for child in paragraph:
                if child.tag == XHTML+"a":
                    break
                require(child.tag == XHTML+"span" and child.find(".//"+XHTML+"a") is None, "First link")
                prefix += "".join(child.itertext()) + (child.tail or "")
            digit = NUMBERS.search(prefix)
            require(digit and int(digit[0]) == figures["first"], "Internal number position")
        rows[str(number)] = dict(figures, links=links, text_sha256=fingerprint(text))
    return rows


def pdf_text(raw):
    import pypdf
    import pypdfium2
    n = len(pypdf.PdfReader(BytesIO(raw)).pages)
    with closing(pypdfium2.PdfDocument(raw)) as doc:
        require(n == len(doc) and n > 0, "PDF lengths differ")
        pages = []
        for i in range(n):
            with closing(doc[i]) as page, closing(page.get_textpage()) as tp:
                pages.append(tp.get_text_bounded().replace("\r", "").replace("\x02", ""))
    return pages


def swiss_pages(pages):
    joined = "\n".join(pages)
    markers, start = {}, 0
    for number in range(25, 34):
        match = re.compile(rf"(?m)^{number}(?=\s)").search(joined, start)
        require(match is not None, f"PDF paragraph [{number}]")
        markers[number] = match.start()
        start = match.end()
    rows = {}
    for number in PARAGRAPHS:
        where = markers[number]
        page = next(i for i in range(1, len(pages)+1) if where < len("\n".join(pages[:i])))
        text = clean(joined[where+2:markers[number+1]])
        # Ignore the report's own imprint when a paragraph straddles a page break.
        figures = extract_numbers(number, text.replace("ECLI:EU:C:2016:993", ""))
        rows[str(number)] = dict(figures, page=page, text_sha256=fingerprint(text))
    return rows


def other_pages(key, pages):
    # Deliberately local controls for the case in question. In the 1982 reports
    # [27] continues on the following page. Only its opening here is tested.
    checks = {
        "FAZ": {16: (9, "the way in which the activities are carried out", "Carpaneto"),
                17: (9, "special legal regime", "private economic operators"),
                21: (10, "paragraphs 16 and 17 above", "private economic operators")},
        "CG": {62: (13, "status of citizen of the Union", "fundamental status"),
               88: (17, "paragraph 62 of the present judgment", "provisions of the Charter")},
        "FAUST-ENG": {25: (17, "no general principle", "automatic consequence"),
                      26: (17, "applicant finally claims", "legitimate expectation"),
                      27: (17, "complaint must also be rejected", "margin of discretion")},
        "FAUST-DEU": {25: (17, "keinen allgemeinen Grundsatz", "zwangsläufige Folge"),
                      26: (17, "Klägerin macht", "Vertrauensschutzes"),
                      27: (17, "Rüge ist zurückzuweisen", "Ermessensspielraum")},
    }
    result = {}
    for number, (page, *needles) in checks[key].items():
        on_page = pages[page-1]
        start = one(re.finditer(rf"(?m)^{number} ", on_page), f"{key} [{number}]")
        text = clean(re.split(rf"(?m)^{number+1} ", on_page[start.end():])[0])
        require(all(n in text for n in needles), f"Passage {key} [{number}]")
        result[str(number)] = dict(page=page, text_sha256=fingerprint(text))
    return result


def extract(directory, manifest):
    languages = expressions(fetch(directory, manifest["work"]))
    rows = {}
    for key, entry in manifest["reports"].items():
        check_pdf_identity(fetch(directory, entry["metadata"]), entry)
        pages = pdf_text(fetch(directory, entry["pdf"]))
        facts = dict(pages=len(pages))
        if entry["work"] == SWISS:
            facts["xhtml"] = xhtml(fetch(directory, entry["xhtml"]))
            facts["pdf"] = swiss_pages(pages)
        else:
            facts["pdf"] = other_pages(key, pages)
        rows[key] = facts
    return dict(languages=languages, reports=rows)
