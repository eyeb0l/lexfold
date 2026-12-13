"""Private PDF read. Keep glyph positions and short numbers, never case text."""
from __future__ import annotations

from contextlib import closing
import ctypes
from hashlib import sha256
import re

import pypdfium2 as pdf
import pypdfium2.raw as raw

NUMBER = re.compile(r"(?<![0-9])([1-9][0-9]{0,2})\.(?![0-9])")
LABEL = re.compile(r"(?m)^[ \t]*(?:(Page)[ \t]+)?([1-9][0-9]{0,2})[ \t]*\r?$")


def point(page, index):
    x, y = ctypes.c_double(), ctypes.c_double()
    if not raw.FPDFText_GetCharOrigin(page, index, x, y):
        raise ValueError("Missing glyph origin")
    return round(x.value * 10), round(y.value * 10)


def glyphs(page):
    """One Python position per PDFium character, including inferred white space."""
    text = page.get_text_range()
    n = page.count_chars()
    if len(text) != n:
        return "".join(chr(raw.FPDFText_GetUnicode(page, i)) for i in range(n))
    return text


def visible(page, glyph, digits, bitmap, transform):
    """Check the raster for dark ink in each corresponding digit box."""
    pixels = memoryview(bitmap.buffer).cast("B")
    for offset, digit in enumerate(digits):
        i = glyph + offset
        if raw.FPDFText_GetUnicode(page, i) != ord(digit):
            raise ValueError("Digit and glyph indices do not agree")
        l, b, r, t = page.get_charbox(i)
        x0, y0 = transform.to_bitmap(l, t)
        x1, y1 = transform.to_bitmap(r, b)
        if not (0 <= x0 < x1 <= bitmap.width and 0 <= y0 < y1 <= bitmap.height):
            raise ValueError("Glyph outside image")
        if not any(min(pixels[y * bitmap.stride + x0:y * bitmap.stride + x1]) < 128
                   for y in range(y0, y1)):
            raise ValueError("Check visibility of number")


def read_page(page, chars):
    text = glyphs(chars)
    labels, markers = [], []
    selected = []
    for m in LABEL.finditer(text):
        x, y = point(chars, m.start(2))
        if y <= 1100:
            labels.append([int(m[2]), x, y, int(bool(m[1]))])
            selected.append((m.start(2), m[2]))
    for m in NUMBER.finditer(text):
        x, y = point(chars, m.start())
        if x > 1000:
            continue
        k = m.end()
        while k < len(text) and text[k].isspace():
            k += 1
        u, v = point(chars, k) if k < len(text) else (-1, -1)
        markers.append([int(m[1]), x, y, u, v, raw.FPDFText_GetFontWeight(chars, m.start())])
        selected.append((m.start(), m[1]))
    if selected:
        with closing(page.render(scale=2, grayscale=True)) as bitmap:
            transform = bitmap.get_posconv(page)
            for first, digits in selected:
                visible(chars, first, digits, bitmap, transform)
    return [labels, markers]


def extract(directory, receipts):
    records = []
    for citation, row in receipts.items():
        entry = row["document"]
        data = (directory / "editions" / entry["file"]).read_bytes()
        digest = sha256(data).hexdigest()
        if digest != entry["sha256"]:
            raise ValueError(f"Wrong PDF digest for {citation}")
        with closing(pdf.PdfDocument(data)) as doc:
            pages = []
            for number in range(len(doc)):
                with closing(doc[number]) as page, closing(page.get_textpage()) as text:
                    try:
                        pages.append(read_page(page, text))
                    except ValueError as exc:
                        raise ValueError(f"{citation} p {number + 1}: {exc}") from exc
        records.append(dict(citation=citation, sha256=digest, pages=pages))
    return dict(engine=str(pdf.PDFIUM_INFO), library=str(pdf.PYPDFIUM_INFO), records=records)
