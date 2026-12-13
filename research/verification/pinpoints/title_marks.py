"""Replay title matches at the character level, preserving inline Repeal markup."""
from collections import Counter, defaultdict, deque
import re

from pinpoints import LEG, require

X = "{http://www.legislation.gov.uk/namespaces/legislation}"
LEVELS = {X + "P" + str(i) for i in range(1, 8)}
SKIP = {X + n for n in ("BlockAmendment", "BlockExtract", "Versions", "Metadata",
                        "ExplanatoryNotes", "Commentaries", "Footnotes")}


def enter(node, marks):
    if node.tag == X + "Repeal" or (marks and node.tag in {X + "Addition", X + "Substitution"}):
        return marks + (node,)
    return marks


def pieces(node, marks=()):
    """The tail after a change inherits the enclosing context."""
    marks = enter(node, marks)
    if node.text:
        yield node.text, marks
    for child in node:
        if child.tag not in {X + "Text", X + "BlockAmendment", X + "BlockExtract"}:
            yield from pieces(child, marks)
        if child.tail:
            yield child.tail, marks


def covering(chunks, hit):
    """Require a uniform answer for every non-space character in the title."""
    if not any(marks for _, marks in chunks):
        return ()
    offset = len("".join(hit.string[:hit.start()].split()))
    size = len("".join(hit[0].split()))
    chars = [marks for data, marks in chunks for c in data if not c.isspace()]
    scope = set(chars[offset:offset + size])
    require(len(scope) == 1, "Review a partly marked title " + hit[0])
    marks, = scope
    require(sum(n.tag == X + "Repeal" for n in marks) <= 1, "Review nested marks on " + hit[0])
    return marks


class TitleEvidence:
    def __init__(self, hits, instruments):
        self.wanted = defaultdict(Counter)
        for row in hits:
            self.wanted[row["source"]][row["origin"], row["anchor"], row["target"], row["snippet"][1]] += 1
        self.titles = {r["title"].removeprefix("The ").lower(): k for k, r in instruments.items()}
        require(len(self.titles) == len(instruments), "Ambiguous sample titles")
        self.pattern = re.compile(r"(?<!\w)(?:" + "|".join(
            re.escape(t) for t in sorted(self.titles, key=len, reverse=True)) + r")(?!\w)", re.I)
        self.notes = {}

    def check(self, key, root, parents):
        wanted = self.wanted[key]
        origins = {origin for origin, *_ in wanted}
        seen = Counter()
        for p1 in root.iter(X + "P1"):
            origin = p1.get("IdURI", "").partition("/id/")[2]
            if origin not in origins:
                continue
            for node in p1.iter(X + "Text"):
                path = [node]
                while path[-1] in parents:
                    path.append(parents[path[-1]])
                if any(n.tag in SKIP for n in path) or next(n for n in path if n.tag == X + "P1") is not p1:
                    continue
                enclosing = ()
                for ancestor in reversed(path[1:]):
                    enclosing = enter(ancestor, enclosing)
                chunks = list(pieces(node, enclosing))
                line = " ".join("".join(data for data, _ in chunks).split())
                for hit in self.pattern.finditer(line):
                    target = self.titles[hit[0].lower()]
                    if target == key:
                        continue
                    marker = next(n.get("id") for n in path if n.tag in LEVELS and n.get("id"))
                    seen[origin, marker, target, hit[0]] += 1
                    marks = covering(chunks, hit)
                    if not marks:
                        continue
                    change, *inner = marks
                    ref = change.get("CommentaryRef")
                    note, = root.findall(f".//{X}Commentary[@id='{ref}']")
                    url = LEG + origin + "/2025-01-01#" + marker
                    require(url not in self.notes, "Disambiguate multiple marked titles at " + url)
                    sub = change.get("SubstitutionRef")
                    linked = bool(sub and any(n.tag == X + "Addition" and n.get("ChangeId") == sub and
                                              n.get("CommentaryRef") == ref for n in inner))
                    changes = [dict(kind=n.tag.removeprefix(X), change_id=n.get("ChangeId"),
                                    commentary_id=n.get("CommentaryRef")) for n in inner]
                    self.notes[url] = dict(title=hit[0], target=target, commentary_id=ref,
                                           commentary=" ".join("".join(note.itertext()).split()),
                                           retain_text=change.get("RetainText"),
                                           extent=change.get("Extent"), substitution=sub,
                                           replacement_match=linked, inner_changes=changes)
                    if linked:
                        # The incoming words can span several elements with the same ChangeId.
                        sections = ["".join(n.itertext()) for n in node.iter(X + "Addition")
                                    if n.get("ChangeId") == sub and n.get("CommentaryRef") == ref]
                        self.notes[url]["replacement_words"] = " ".join(" ".join(sections).split())
        require(seen == wanted, f"Review the title boundaries in {key}: {wanted-seen}, {seen-wanted}")


def paths(pairs):
    """One deterministic shortest path per reachable ordered pair, excluding self."""
    edges = defaultdict(list)
    for source, target in sorted(pairs):
        edges[source].append(target)
    found = {}
    for start in sorted(edges):
        queue = deque([[start]])
        visited = {start}
        while queue:
            trail = queue.popleft()
            for target in edges.get(trail[-1], ()):
                if target not in visited:
                    visited.add(target)
                    found[start, target] = trail + [target]
                    queue.append(found[start, target])
    return found


def sensitivity(hits, notes, graph):
    sample = {(row["source"], row["target"]): row["methods"] for row in graph if row["inSample"]}
    tagged = {pair for pair, methods in sample.items() if "Citation" in methods}
    by_url = defaultdict(list)
    for row in hits:
        by_url[LEG + row["origin"] + "/2025-01-01#" + row["anchor"]].append(row)
    for url, note in notes.items():
        row, = by_url[url]
        require(row["target"] == note["target"] and row["snippet"][1] == note["title"]
                and not row["prospective"] and not row["status"], "Revisit the marked passage " + url)
    def excluding_marked(unless=None):
        return [row for url, group in by_url.items() if url not in notes or (unless and notes[url][unless])
                for row in group]

    def pairs(rows):
        return {(r["source"], r["target"]) for r in rows}

    require(pairs(hits) == {pair for pair, methods in sample.items() if "SampleTitle" in methods}
            and pairs(hits) | tagged == sample.keys(), "Review the sampled graph")

    def compare(before, after):
        original, reduced = pairs(before) | tagged, pairs(after) | tagged
        baseline, alternate = paths(original), paths(reduced)
        changes = Counter(len(path) - len(baseline[pair]) for pair, path in alternate.items())
        require(all(delta >= 0 for delta in changes), "A shortest path unexpectedly shortened")
        return dict(hits=[len(before), len(after)], direct=[len(original), len(reduced)],
                    reachable=[len(baseline), len(alternate)], longer=len(alternate) - changes[0],
                    extra_steps={str(k): n for k, n in changes.items() if k},
                    removed=[dict(source=s, target=t, replacement=alternate.get((s, t)))
                             for s, t in sorted(original - reduced)])

    keep = excluding_marked()
    return dict(marked=len(notes), instruments=len({by_url[url][0]["source"] for url in notes}),
                all=compare(hits, keep),
                keeping_linked_additions=compare(hits, excluding_marked("replacement_match")),
                keeping_inner_changes=compare(hits, excluding_marked("inner_changes")),
                excluding_prospective=compare([r for r in hits if not r["prospective"]],
                                              [r for r in keep if not r["prospective"]]))
