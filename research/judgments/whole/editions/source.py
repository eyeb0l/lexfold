"""Read only the two recorded editions. Keep words and page images out of the projection."""
from __future__ import annotations

from bisect import bisect_right
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import pairwise
from pathlib import Path
import re
import sys
import unicodedata

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "locations"))
try:
    import locate
finally:
    sys.path.pop(0)

require = locate.require
# Only ordinary p elements compete. A few markers have no following space.
AUTHOR = re.compile(r"^(?:lord|lady|sir) ", re.I)
RUN = re.compile(r"[^\W_]+")
FOUR = re.compile(r"(?<!\d)(?:1[0-9]{3}|20[0-9]{2})(?!\d)")
LABEL = re.compile(r"(?:[1-9][0-9]?|[iv]+|[abc])")


def letters(text):
    """Keep the case of the letters. Accept compatibility forms, including ligatures."""
    return "".join(RUN.findall(unicodedata.normalize("NFKC", text)))


def fingerprint(text):
    return sha256(text.encode("utf-8")).hexdigest()


def sequence(lines, kinds):
    """Take the latest of the longest consecutive runs starting with 1, retaining ties."""
    starts = []
    eligible = defaultdict(list)
    for block, (value, kind) in enumerate(zip(lines, kinds, strict=True), 1):
        if kind == "p" and (match := locate.MARKER.match(value)):
            n = int(match[1])
            eligible[n].append(block)
            if n == len(starts) + 1:
                starts.append(block)
    require(starts, "No main numbered sequence")
    later = [len(lines) + 1]
    for n in range(len(starts), 0, -1):
        later.append(max(i for i in eligible[n] if i < later[-1]))
    later.reverse()
    choices = [[n, a, b] for n, (a, b) in enumerate(zip(starts, later[:-1], strict=True), 1)
               if a != b]
    return later, choices


def blocks(lines, starts):
    """Start at the first opinion. Exclude front matter and contents lists."""
    authors = [i for i, line in enumerate(lines[:starts[0] - 1], 1) if AUTHOR.match(line)]
    require(len(authors) == 1, "Check opening opinion heading")
    first = authors[0]
    return first, letters(" ".join(lines[first - 1:starts[0] - 1]))


def pdf_lines(pages, citation):
    """Keep physical page numbers on every retained line, including table continuations."""
    rows = []
    for page, value in enumerate(pages, 1):
        rule = locate.BARE if citation == "[2024] UKSC 26" and page >= 3 else locate.FOLIO
        value = value.replace("\r\n", "\n").replace("\r", "\n")
        require(len(rule.findall(value)) <= 1, f"Repeated folio on page {page}")
        for line in rule.sub("", value).splitlines():
            if line.strip():
                rows.append((page, line))
    return rows


def pdf_starts(rows, first, lines, starts):
    """Resolve every PDF marker independently of the earlier selections and page numbers."""
    candidates = defaultdict(list)
    parts = []
    offset = count = 0
    for i, (_, line) in enumerate(rows):
        if match := locate.MARKER.match(line):
            n = int(match[1])
            candidates[n].append((i, offset))
            if n == count + 1:
                count += 1
        parts.append(letters(line))
        offset += len(parts[-1])
    require(count == len(starts) - 1, "Review PDF sequence length")
    stream = "".join(parts)
    chosen, changed = [], []
    for n, b in enumerate(starts[:-1], 1):
        opening = letters(lines[b - 1])[:40]
        matches = [(i, pos) for i, pos in candidates[n] if stream.startswith(opening, pos)]
        if not matches:
            require(len(candidates[n]) == 1, f"Review PDF start [{n}]")
            matches = candidates[n]
            changed.append(n)
        require(len(matches) == 1, f"Tied PDF starts [{n}]")
        i, pos = matches[0]
        if n == 1:
            observed_heading = stream[pos - len(first):pos]
            require(first and observed_heading.casefold() == first.casefold(),
                    "Opening opinion heading mismatch")
        require(not chosen or chosen[-1] < i, "PDF paragraphs out of order")
        chosen.append(i)
    return chosen + [len(rows)], changed, observed_heading


def index(values):
    """Return an alphanumeric stream and one starting offset per original block or line."""
    offsets, parts = [], []
    size = 0
    for value in values:
        offsets.append(size)
        parts.append(letters(value))
        size += len(parts[-1])
    return "".join(parts), offsets


def edges(left, right):
    """Maximal common prefix then maximal non-overlapping common suffix."""
    stop = min(len(left), len(right))
    lead = 0
    while lead < stop and left[lead] == right[lead]:
        lead += 1
    tail = 0
    while lead + tail < stop and left[-1 - tail] == right[-1 - tail]:
        tail += 1
    return lead, tail


def list_labels(values, kinds, paper):
    """Require the whole span to match after inserting only PDF labels before li text."""
    pos, found = 0, []
    for idx, (val, kind) in enumerate(zip(values, kinds, strict=True)):
        text = letters(val)
        if not paper.startswith(text, pos):
            if kind != "li" or not text:
                return []
            widths = [size for size in range(1, 5)
                      if LABEL.fullmatch(paper[pos:pos + size])
                      and paper.startswith(text, pos + size)]
            if len(widths) != 1:
                return []
            size = widths[0]
            found.append([idx, paper[pos:pos + size], pos])
            pos += size
        pos += len(text)
    return found if pos == len(paper) else []


def breaks(values):
    """Map internal alphanumeric offsets to separators, preserving a distinction for a space."""
    text = unicodedata.normalize("NFKC", " ".join(values))
    count = last = 0
    result = {}
    for match in RUN.finditer(text):
        if count:
            result[count] = text[last:match.start()]
        count += match.end() - match.start()
        last = match.end()
    return result


def punctuation(value):
    """Unify typographic dashes and collapse whitespace for the digit-only check."""
    return "".join(value.translate(str.maketrans("‐‑‒–—", "-----")).split()) or (" " if value else "")


def separators(h, p, html, pdfium, pypdf, markers=()):
    """Compare token boundaries inside aligned text. Do not cross a changed interval."""
    if h == p:
        runs = [(0, 0, len(h))]
    else:
        left, right = edges(h, p)
        runs = [(0, 0, left), (len(h) - right, len(p) - right, right)]
    changes, disagreements, numeric, numerals = [], [], [], 0
    for start, pos, size in runs:
        shift = pos - start
        places = set(html) | {i - shift for i in pdfium} | {i - shift for i in pypdf}
        for i in sorted(places):
            if i <= start or i >= start + size or i in markers:
                continue
            k = i + shift
            web, one, two = html.get(i, ""), pdfium.get(k, ""), pypdf.get(k, "")
            if bool(one) != bool(two):
                odd = "pdfium" if bool(web) == bool(two) else "pypdf"
                disagreements.append([i, k, odd, "join" if web else "break"])
                continue
            if bool(web) != bool(one):
                changes.append([i, k, "html" if web else "pdf"])
            if h[i - 1].isdigit() and h[i].isdigit() and punctuation(one) == punctuation(two):
                numerals += 1
                if punctuation(web) != punctuation(one):
                    numeric.append([i, k])
    return changes, disagreements, numeric, numerals


def extent(offsets, size, begin, tail):
    """Enclose the changed interval. For an insertion use the following item if available."""
    end = max(begin, size - tail - 1)
    return [bisect_right(offsets, min(size - 1, pos)) - 1 for pos in (begin, end)]


def figures(n, web, pdfium, pypdf):
    """Compare intact runs before removing spaces, punctuation or generated list labels."""
    seq = [FOUR.findall(unicodedata.normalize("NFKC", " ".join(v)))
           for v in (web, pdfium, pypdf)]
    h, p, q = seq
    if h == p == q:
        return [n, len(h)] if h else None
    odd = "html" if p == q else "pdfium" if h == q else "pypdf" if h == p else "all"
    return [n, len(h), len(p), len(q), odd]


def examples(citation, n, values, html, paper):
    """Check the editorial descriptions of selected changed readings against whole spans."""
    key = citation, n
    if citation == "[2024] UKSC 3" and n in {110, 120}:
        require(html.count("1984Act") == 1 and html.replace("1984Act", "1994Act") == paper,
                "Check section 13 year")
    if key == ("[2025] UKSC 8", 23):
        condition = [v[v.index("where a question"):].rstrip(" -") for v in values
                     if "where a question" in v]
        require(len(condition) == 2 and all(len(v.split()) == 32 for v in condition),
                "Check article 5 conditions")
        first, second = map(letters, condition)
        require(len(first) == 175 and first == second and html.count(first) == 2
                and paper.count(first) == 1 and "".join(html.rsplit(first, 1)) == paper,
                "Check article 5 quotation")
    if key == ("[2025] UKSC 33", 71):
        require(html.count("lawofHongKong") == 1
                and html.replace("lawofHongKong", "lawofNewZealand") == paper,
                "Check the jurisdiction attributed to Reid")
    if citation == "[2026] UKSC 13" and n in {25, 90, 108, 120}:
        require(html.count("para116") == 1 and html.replace("para116", "para117") == paper,
                "Check reference to the legitimation exception")


def compare(article, streams, case):
    lines, kinds = article.lines, article.kinds
    starts, ties = sequence(lines, kinds)
    first, heading = blocks(lines, starts)
    citation = case["html"]["citation"]
    data = dict(citation=citation, html=case["html"]["sha256"], pdf=case["pdf"]["sha256"],
                heading=[first, len(heading), fingerprint(heading)], ties=ties, passages=[],
                differences=[], boundaries=[], engine_splits=[], digit_checks=0, digit_changes=[],
                figures=[])
    pages1, pages2 = (pdf_lines(pages, citation) for pages in streams)
    a, changed, lead1 = pdf_starts(pages1, heading, lines, starts)
    z, other, lead2 = pdf_starts(pages2, heading, lines, starts)
    require(changed == other and lead1 == lead2, f"PDF opening disagreement in {citation}")
    data["heading"].append(fingerprint(lead1))
    data["openings"] = changed
    for n, ((b, end), (i, j), (u, v)) in enumerate(zip(pairwise(starts), pairwise(a),
                                                         pairwise(z), strict=True), 1):
        values = lines[b - 1:end - 1]
        one = [line for _, line in pages1[i:j]]
        two = [line for _, line in pages2[u:v]]
        h, html_at = index(values)
        p, page_at = index(one)
        q, second_at = index(two)
        page_map = [page for page, _ in pages1[i:j]]
        second_map = [page for page, _ in pages2[u:v]]
        require(p == q and page_map[0] == second_map[0] and page_map[-1] == second_map[-1],
                f"Different PDF readings in {citation} [{n}]")
        require(h.startswith(str(n)) and p.startswith(str(n)), "Invalid number")
        examples(citation, n, values, h, p)
        if numbers := figures(n, values, one, two):
            data["figures"].append(numbers)
        record = [b, page_map[0], page_map[-1], len(h), fingerprint(h)]
        data["passages"].append(record)
        markers = set()
        if h != p:
            record.extend([len(p), fingerprint(p)])
            lead, tail = edges(h, p)
            if n in changed:
                require(tail >= 32, f"Inadequate support for changed opening [{n}]")
            blocks_used = [b + pos for pos in extent(html_at, len(h), lead, tail)]
            pages_used = [page_map[pos] for pos in extent(page_at, len(p), lead, tail)]
            other_pages = [second_map[pos] for pos in extent(second_at, len(q), lead, tail)]
            require(pages_used == other_pages, "PDF discrepancy on different pages")
            note = dict(n=n, edges=[lead, tail], blocks=blocks_used, pages=pages_used)
            # Include both sides of a gap between blocks when only the PDF has letters there.
            if lead + tail == len(h) and lead in html_at and lead:
                note["blocks"][0] = b + bisect_right(html_at, lead - 1) - 1
            labels = list_labels(values, kinds[b - 1:end - 1], p)
            if labels:
                transformed = values.copy()
                note["labels"] = []
                for idx, label, pos in labels:
                    markers.update((pos, pos + len(label)))
                    page = page_map[bisect_right(page_at, pos) - 1]
                    require(page == second_map[bisect_right(second_at, pos) - 1], "List page")
                    note["labels"].append([b + idx, page, label])
                    transformed[idx] = label + " " + transformed[idx]
                note["blocks"] = [note["labels"][i][0] for i in (0, -1)]
                note["pages"] = [note["labels"][i][1] for i in (0, -1)]
                values = transformed
                h, html_at = index(values)
                require(h == p, "List labels failed to reconcile")
            elif Counter(h) == Counter(p):
                note["same_inventory"] = True
            data["differences"].append(note)
        gaps, splits, digits, checked = separators(h, p, breaks(values), breaks(one), breaks(two), markers)
        if len(record) == 5:
            words = [RUN.findall(unicodedata.normalize("NFKC", " ".join(text)))
                     for text in (values, one, two)]
            require((words[0] == words[1] == words[2]) == (not gaps and not splits),
                    "Token and separator checks disagree")
        for key, positions in (("boundaries", gaps), ("engine_splits", splits)):
            for off, at, *detail in positions:
                block = b + bisect_right(html_at, off) - 1
                page = page_map[bisect_right(page_at, at) - 1]
                require(page == second_map[bisect_right(second_at, at) - 1], "Break page")
                data[key].append([n, block, page, off, *detail])
        data["digit_checks"] += checked
        data["digit_changes"].extend([n, *item] for item in digits)
    return data


def extract(root, case, locations, expected):
    """Re-run the earlier three-way opening check before testing complete passages."""
    web = locate.original(root / "observed", case["html"])
    paper = locate.original(root / "editions", case["pdf"])
    article = locate.Article()
    article.feed(web.decode("utf-8"))
    article.close()
    meta = locate.html_stream(web, case)
    streams = list(locate.pdf_readers(paper))
    observed = [locate.pdf_stream(pages, case, meta[-1]) for pages in streams]
    require(locations.serialise(case, (*meta, *observed)) == expected,
            "Earlier locations not recovered")
    return compare(article, streams, case)
