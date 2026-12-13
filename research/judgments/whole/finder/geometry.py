"""Read projected number positions and recover all competing starts."""
from __future__ import annotations


def require(condition, message):
    if not condition:
        raise ValueError(message)


def folio(labels):
    """Only admit an actual number in the footer. Never substitute the page index."""
    if not labels:
        return None
    require(len(labels) == 1, "More than one footer")
    number, x, y, prefix = labels[0]
    require(all(type(i) is int for i in labels[0]) and 1 <= number < 1000
            and 2700 <= x <= 3500 and 200 <= y <= 1100 and prefix in (0, 1), "Invalid folio")
    return number


def candidates(pages):
    """Retain repeated labels, including those on the same baseline."""
    markers = []
    for p, (_, rows) in enumerate(pages, 1):
        previous = None
        for row in rows:
            n, x, y, u, v, weight = row
            require(all(type(i) is int for i in row) and 1 <= n < 1000
                    and 0 <= x <= 1000 and 0 <= y <= 8500 and 0 <= weight <= 1000
                    and ((u, v) == (-1, -1) or (0 <= u <= 6000 and 0 <= v <= 8500)), "Bad marker")
            require(previous is None or previous < (-y, x), "Unordered or repeated marker")
            previous = (-y, x)
            markers.append((p, *row))
    return markers


def layout(marker, inset=160):
    _, _, x, y, u, v, _ = marker
    return 580 <= x <= 740 and abs(y - v) <= 5 and inset <= u - x <= 450


def options(markers):
    """All occurrences extendible to a longest ordered 1, 2, ... run, with gaps allowed."""
    first, last = [], []
    for i, m in enumerate(markers):
        if m[1] == len(first) + 1:
            first.append(i)
    for i in range(len(markers) - 1, -1, -1):
        if markers[i][1] == len(first) - len(last):
            last.append(i)
    for n, (a, b) in enumerate(zip(first, reversed(last), strict=True), 1):
        yield [m for m in markers[a:b + 1] if m[1] == n]


def page_only(matches):
    pages = {m[0] for m in matches}
    require(len(pages) == 1, "Missing or competing start pages")
    return pages.pop()
