"""Passage-level comparisons. The retained Court observations contain no reasons or images."""
from __future__ import annotations

from difflib import SequenceMatcher
from hashlib import sha256
from itertools import pairwise
from pathlib import Path
from xml.etree import ElementTree as ET
import gzip
import re
import subprocess
import sys
import unicodedata

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from locations.verify import canonical, cohort, load, require
finally:
    sys.path.pop(0)

MANIFEST = "e8aaaa4a5b76405489b5e11212ef15f08c05dfad1b381988b16f508ab44a2c05"
# The limb starts at the letter (b) or the number (4), including the label.
# Counts and SHA-256 refer to the comparison alphabet, not to words or bytes of the PDF.
LIMBS = {
    "1963": (298, "2524dd20056aa801acc33db4bb9121ff133dd2660def55d3d9b0a2f3644224d0"),
    "1978": (367, "d4b0170211c6b805a6b5c53098f912674a5e38361056231cf76a99d8fad3eb07"),
    "1980": (355, "b2ace5c4b2eace17b4242853eb2e5f7f6060554dc926d980fb69ed8eadab576c"),
}
CUTS = {
    "old": ("1.pdf", 7, "1963", [590, 968, 1887, 1295]),
    "northern": ("2.pdf", 8, "1978", [365, 330, 1342, 797]),
    "replacement": ("2.pdf", 9, "1978", [601, 410, 1586, 871]),
    "current": ("3.pdf", 7, "1980", [311, 1506, 1556, 1884]),
}
OLD_PDF = "b650fed6c4da026a837bb56795186e9749b259f966e0c3eccb97675bf0169c41"
CITE = "[2025] UKSC 21"


def stream(text):
    """Compare words and numerals without treating line-end hyphens as differences."""
    return re.sub("[^a-z0-9]", "", unicodedata.normalize("NFKC", text).lower())


def seal(text):
    return sha256(text.encode()).hexdigest()


def packet(directory):
    result = {}
    manifest = load(directory / "manifest.json", MANIFEST)
    for name, row in manifest.items():
        require(row["url"] == row["effective"] and row["http"] == 200
                and row["chain"] == [{k: row[k] for k in ("url", "http", "observed")}]
                and row["file"] == name + ".gz", "Unexpected response")
        data = gzip.decompress((directory / row["file"]).read_bytes())
        require(sha256(data).hexdigest() == row["sha256"], "Digest mismatch for " + name)
        result[name] = data
    return manifest, result


def subsection(body, name):
    page = ET.fromstring(body)
    holder, = [p for p in page.iter() if any(k.get("id") == name for k in p)]
    require(holder.tag == "{http://www.w3.org/1999/xhtml}p", "Wrong scope for " + name)
    return stream("".join(holder.itertext()))


def texts(bodies, old):
    """Cross-check the replacement from the shared start and the later operative words."""
    new = subsection(bodies["4.html"], "section-10-4")
    prefix = "bifinanycasenotfallingwithintheprecedingparagraph"
    earlier = "4ifinanycasenotwithinsubsection3above"
    require(old.startswith(prefix) and new.startswith(earlier), "Opening changed")
    change = prefix + new.removeprefix(earlier)
    result = {"1963": old, "1978": change, "1980": new}
    for key, value in result.items():
        require((len(value), seal(value)) == LIMBS[key], "Different words " + key)
    require("inbonafidesettlementorcompromise" in subsection(bodies["5.html"], "section-1-4"),
            "Missing compromise condition")
    return result


def compare(reference, observed):
    """Record also substitutions in readings that do not match."""
    changes = [[i, j, observed[k:l]] for tag, i, j, k, l in
               SequenceMatcher(None, reference, observed, autojunk=False).get_opcodes() if tag != "equal"]
    return dict(length=len(observed), sha256=seal(observed), changes=changes)


def pixels(data, physical, box, scale):
    """A grey PGM at a nominated resolution. Avoid an image codec dependency."""
    import pypdfium2 as pdf
    with pdf.PdfDocument(data) as doc:
        page = doc[physical-1]
        bitmap = page.render(scale=scale, grayscale=True)
        require(bitmap.n_channels == 1, "Expected one channel")
        a, b, c, d = (round(v*scale/4) for v in box)
        require(0 <= a < c <= bitmap.width and 0 <= b < d <= bitmap.height, "Outside page")
        raw = bytes(bitmap.buffer)
        strips = [raw[n*bitmap.stride+a:n*bitmap.stride+c] for n in range(b, d)]
    return b"P5\n%d %d\n255\n" % (c-a, d-b) + b"".join(strips)


def recognise(pgm):
    run = subprocess.run(["tesseract", "stdin", "stdout", "-l", "eng", "--psm", "6"],
                         input=pgm, capture_output=True, check=True)
    return stream(run.stdout.decode())


def scans(bodies):
    groups = {}
    version = subprocess.check_output(["tesseract", "--version"], text=True).splitlines()[0]
    targets = {}
    for key, (name, page, era, box) in CUTS.items():
        readings = {}
        for scale in (3, 4, 5):
            pgm = pixels(bodies[name], page, box, scale)
            actual = recognise(pgm)
            if key == "old" and scale == 3:
                targets = texts(bodies, actual)
            readings[str(scale)] = dict(image=sha256(pgm).hexdigest(), **compare(targets[era], actual))
        groups[key] = dict(file=name, page=page, era=era, box=box, readings=readings)
    return dict(engine=version, passages=groups)


def embedded(bodies):
    import pypdfium2 as pdf
    observed = {}
    for key, (name, page, era, _) in CUTS.items():
        with pdf.PdfDocument(bodies[name]) as doc:
            lines = stream(doc[page-1].get_textpage().get_text_bounded())
        if key == "old":
            require(not lines, "Check the 1963 scan")
            observed[key] = dict(page_letters=0, letter_match=False)
            continue
        start, end = ("4ifinanycase", "thepaymentistobemade") if era == "1980" else (
            "bifinanycase", "thepaymentistobemade")
        a = lines.index(start)
        b = lines.index(end, a) + len(end)
        result = lines[a:b]
        observed[key] = dict(page_letters=len(lines), start=a, length=b-a, sha256=seal(result),
                             letter_match=(len(result), seal(result)) == LIMBS[era])
    return observed


def sections(root):
    sys.path.insert(0, str(HERE.parent))
    try:
        from editions import source
    finally:
        sys.path.pop(0)
    case, = (c for c in cohort() if c["html"]["citation"] == CITE)
    article = source.locate.Article()
    text = source.locate.original(root / "observed", case["html"]).decode()
    article.feed(text)
    article.close()
    starts, _ = source.sequence(article.lines, article.kinds)
    data = source.locate.original(root / "editions", case["pdf"])
    passages = {str(n): stream(" ".join(article.lines[a-1:b-1]))
                for n, (a, b) in enumerate(pairwise(starts), 1)}
    return passages, data


def pdf_pages(data):
    import pypdfium2 as pdf
    with pdf.PdfDocument(data) as doc:
        return [(" ".join(unicodedata.normalize("NFKC", page.get_textpage().get_text_bounded()).split()))
                for page in doc]


def find_text(index, targets):
    matches = {year: {} for year in targets}
    for year, text in targets.items():
        for key, value in index.items():
            if text in value:
                matches[year][key] = value.index(text)
                require(value.count(text) == 1, "Repeated limb within location")
    return matches


def compare_copies(current, alternate):
    require(len(current) == len(alternate) == 89, "Check Court copies")
    return [[i, seal(a), seal(b)] for i, (a, b) in enumerate(zip(current, alternate, strict=True), 1)
            if a != b]


def court(root, extra, bodies):
    web, pdf = sections(root)
    other = extra.read_bytes()
    require(sha256(other).hexdigest() == OLD_PDF, "Different second Court PDF")
    current, alternate = map(pdf_pages, (pdf, other))
    offset = web["249"].index("bifinanycase")
    original = web["249"][offset:offset+LIMBS["1963"][0]]
    targets = texts(bodies, original)
    copies = {}
    for name, pages in (("current", current), ("other", alternate)):
        lines = {str(i): stream(t) for i, t in enumerate(pages, 1)}
        copies[name] = dict(matches=find_text(lines, targets), page77=seal(pages[76]),
                            references=lines["77"].count("para228above"))
    return dict(html=find_text(web, targets), references=web["264"].count("para228above"),
                pdf_sha256=sha256(pdf).hexdigest(), other_sha256=OLD_PDF,
                pages=copies, changed=compare_copies(current, alternate))
