"""Collate the passages checked on 20 December. Do not fetch or publish the originals."""
from argparse import ArgumentParser
from difflib import SequenceMatcher
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
DIRECTIONS = ("elm-4", "oak-15", "ash-16")
# Each index extract is identified by the digest of the observed rendering.
# Line numbers apply only to those extracts. Never equate a search response
# with an HTTP response from the publisher, or two renderings with two sources.
LINES = {
    "elm-4": {
        "dr-renewal": {19: 5, 20: (7, 15), 21: 17},
        "dr-point": {28: 13, 29: 15, 30: 17, 31: 19},
        "dr-dismissal": {31: 1, 32: 3, 33: 5, 34: 7, 35: 9},
    },
    "ash-16": {
        "clunis-index": {79: 79, 85: 91, 86: 93, 98: 117, 106: 127},
        "clunis-order": {98: 17, 105: 31, 106: 33, 107: 35},
    },
}
SPEAKERS = {1: "TUCKEY", 20: "KAY", 21: "HENRY"}
ORDER = "order"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def tokens(s):
    # Preserve word boundaries, case, numbers, punctuation and negation.
    return re.findall(r"\w+|[^\w\s]", s)


def fingerprint(s):
    seq = tokens(s)
    require(seq, "No passage to fingerprint")
    return {"tokens": len(seq), "sha256": sha256(" ".join(seq).encode()).hexdigest()}


def unique(pairs):
    obj = dict(pairs)
    require(len(pairs) == len(obj), "Duplicate key")
    return obj


def load(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)


def once(text, marker):
    require(text.count(marker) == 1, "Missing or repeated " + marker)
    return text.split(marker)


class Judgment(HTMLParser):
    """Read sibling prose too, including indented quotations outside cn-paragraph."""

    def __init__(self):
        super().__init__()
        self.sections = 0
        self.inside = False
        self.blocks = {}
        self.number = 0
        self.parts = []
        self.opening = self.parts

    def handle_starttag(self, tag, attrs):
        if tag == "cn-section":
            self.sections += 1
            self.inside = True
        if self.inside and tag == "cn-paragraph":
            key = dict(attrs)["id"]
            require(key == "para-" + str(self.number + 1), "Check " + key)
            self.number += 1
            self.parts = []
            self.blocks[self.number] = self.parts
        if self.inside and tag in ("cn-prose", "h2", "br", "p"):
            self.parts.append(" ")

    def handle_endtag(self, tag):
        if tag == "cn-section":
            self.inside = False

    def handle_data(self, data):
        if self.inside:
            self.parts.append(data)

    def read(self, html, case):
        self.feed(html)
        self.close()
        require(self.sections == 1 and not self.inside, "Check the judgment boundary")
        length = {"oak-15": 21, "elm-4": 35}[case]
        require(self.number == length, "Check the final paragraph")
        out = {}
        for n, bits in self.blocks.items():
            s = "".join(bits).strip()
            label = f"[{n}]"
            require(s.startswith(label), f"Check label {n}")
            out[n] = s[len(label):].strip()
        if case == "oak-15":
            require("".join(self.opening).strip() == "LORD JUSTICE TUCKEY:",
                    "Check the first speaker")
            for n in (20, 21):
                out[n-1], tail = once(out[n-1], f"LORD JUSTICE {SPEAKERS[n]}:")
                require(not tail.strip(), "Check the change of speaker")
            out[21], out[ORDER] = once(out[21], "ORDER")
        if case == "elm-4":
            require(out[1].startswith("Mr Justice Wilson:"), "Check the judge")
            # The site's last paragraph runs into the costs submissions.
            start, _ = once(out[35], "I direct that pursuant")
            out[35] = start.strip()
        return out


class LawCare(HTMLParser):
    """Use the same one-based, non-empty leaf div convention as the earlier reading."""

    def __init__(self):
        super().__init__()
        self.stack = []
        self.sections = 0
        self.blocks = []
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.hidden += 1
        if tag != "div":
            return
        if "entry-content" in dict(attrs).get("class", "").split():
            self.sections += 1
            self.stack.append(None)
        elif self.stack:
            self.stack[-1] = None
            self.stack.append([])

    def handle_data(self, data):
        if not self.hidden and self.stack and self.stack[-1] is not None:
            self.stack[-1].append(data)

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.hidden -= 1
        if self.stack and tag == "div":
            data = self.stack.pop()
            if data and (s := "".join(data).strip()):
                self.blocks.append(s)

    def read(self, html):
        self.feed(html)
        self.close()
        require(self.sections == 1 and not self.hidden and not self.stack and len(self.blocks) == 107,
                "Re-establish the block numbers on this copy")
        out = dict(enumerate(self.blocks, 1))
        require("QBENI 97/0044/E" in " ".join(out[1].split()) and
                " ".join(out[10].split()) == "LORD JUSTICE BELDAM", "Check attribution")
        out[107], credit = once(out[107], "Source:")
        require(credit.strip() == "www.bailii.org", "Check the attribution")
        return out


def transcription(case, body):
    if case == "ash-16":
        return LawCare().read(body)
    return Judgment().read(body, case)


def paragraphs(text, count):
    pairs = re.split(r"^[ \t]*(\d+)\. ", text, flags=re.M)[1:]
    require(pairs[::2] == [str(n) for n in range(1, count+1)], "Incomplete numbering")
    return {n: s.strip() for n, s in enumerate(pairs[1::2], 1)}


def batchelor(text):
    body, order = once(text, "\nORDER: ")
    require(order.rstrip().endswith("(Order does not form part of approved judgment)"),
            "Check the order boundary")
    out = paragraphs(re.sub(r"^> ", "", body, flags=re.M), 21)
    for n, who in SPEAKERS.items():
        speaker = f"LORD JUSTICE {who}:"
        require(out[n].startswith(speaker), "Check attribution at " + str(n))
        out[n] = out[n][len(speaker):].strip()
    out[ORDER] = order
    return out


def extract_lines(body, locator):
    start, end = locator if isinstance(locator, tuple) else (locator, locator)
    lines = body.splitlines()
    require(0 < start <= end <= len(lines), "Check line numbers")
    selected = " ".join(line.lstrip("> ") for line in lines[start-1:end])
    return re.sub(r"</?sup>", "", selected)


def compare_passages(case, read):
    left = transcription(case, read(case))
    extracts = {name: {n: extract_lines(read(name), loc) for n, loc in refs.items()}
                for name, refs in LINES.get(case, {}).items()}
    if case == "oak-15":
        extracts["index-batch"] = batchelor(read("index-batch"))
    rows = {}
    for name, entries in extracts.items():
        for n, right in entries.items():
            require(tokens(left[n]) == tokens(right), f"Check {case} {n} against {name}")
            row = rows.setdefault(str(n), dict(**fingerprint(left[n]), witnesses=[]))
            row["witnesses"].append(name)
    return rows


def mooyer(read):
    copies = [paragraphs(read(name), 16) for name in ("index-mooyer", "index-mooyer-exa")]
    a, b = copies
    rows = {str(n): [fingerprint(v[n]) for v in copies] for n in a}
    require({n for n in a if tokens(a[n]) != tokens(b[n])} == {4, 9, 10}, "Recheck Mooyer gaps")
    # There is a gap after a comma in the first rendering. Check its limits
    # on both sides without silently splicing the two renderings together.
    x, tail = once(a[4], "The Jurisdiction Issue")
    y, tail2 = once(b[4], "The Jurisdiction Issue")
    require(tokens(x) == tokens(y)[:len(tokens(x))] and x.rstrip().endswith(",")
            and not tail.strip() and not tail2.strip()
            and all(case in y for case in ("Datafin", "Wachmann", "Aga Khan")),
            "Check the list of authorities")
    for n in (9, 10):
        require(len(tokens(a[n])) > len(tokens(b[n])), "Check the shorter extracts")
    return rows


def collate(read):
    return {"ash-1": mooyer(read), **{case: compare_passages(case, read) for case in DIRECTIONS}}


# Physical pages count the cover. The opening few words locate the quotation
# within those pages. No use is made of text quoted elsewhere in the file.
QUOTATIONS = (
    ("2026-2", 24, 25, "In the present case the plaintiff has", "ash-16", 79),
    ("2026-2", 25, 25, "In the present case we consider", "ash-16", 85),
    ("clunis-ecthr", 7, 7, "In the present case we consider", "ash-16", 85),
    ("clunis-ecthr", 8, 8, "In our view the wording of the section is not apposite", "ash-16", 98),
    ("2024-7", 22, 22, "The question therefore in my judgment", "elm-4", 30),
    ("2026-38", 15, 15, "If one asks the simple question", "oak-15", 18),
)


def differences(a, b):
    # Give offsets and lengths, never dump excerpts into the research download.
    matcher = SequenceMatcher(None, tokens(a), tokens(b), autojunk=False)
    return [[op, i, j, k, end] for op, i, j, k, end in matcher.get_opcodes() if op != "equal"]


def quotations(directory, read):
    import pypdf
    result = []
    for name, first, last, start, case, n in QUOTATIONS:
        with pypdf.PdfReader(directory / name) as pdf:
            pages = "\f".join(p.extract_text() for p in pdf.pages[first-1:last])
        _, tail = once(pages, start)
        require("”" in tail, "Check quotation end")
        text = re.sub(r"\f\s*Page \d+\s*", " ", start + tail.split("”", 1)[0])
        comparison = transcription(case, read(case))[n]
        result.append({"later": name, "sheets": [first, last], "earlier": case,
                       "block": n, **fingerprint(text), "changes": differences(comparison, text)})
    return result


def check_transcription(case, body, expected):
    blocks = transcription(case, body)
    for key, record in expected.items():
        label = key if key == ORDER else int(key)
        require(fingerprint(blocks[label]).items() <= record.items(), f"Check {case} {label}")


def check_passage(case, block, text, reference):
    row = reference[case][block]
    if case == "ash-1":
        return [label for label, item in zip(("first", "second"), row)
                if fingerprint(text) == item]
    return ["transcription"] if fingerprint(text).items() <= row.items() else []


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=("ash-1", *DIRECTIONS))
    parser.add_argument("file", type=Path, help="UTF-8 HTML transcription or one plain-text passage")
    parser.add_argument("--block", help="Compare just this numbered passage or 'order' as plain text")
    args = parser.parse_args()
    evidence = load(HERE / "comparisons.json")["passages"]
    body = args.file.read_text(encoding="utf-8")
    if args.block:
        if args.block not in evidence[args.case]:
            parser.error("No comparison recorded for this passage")
        matches = check_passage(args.case, args.block, body, evidence)
        if not matches:
            parser.exit(1, "Different text. Compare the editions before relying on this passage.\n")
        print("Token sequence matches", ", ".join(matches))
    else:
        if args.case == "ash-1":
            parser.error("Mooyer requires --block and a single numbered passage")
        check_transcription(args.case, body, evidence[args.case])
        print("All recorded passages match on this copy. No check of provenance or of other passages.")


if __name__ == "__main__":
    main()
