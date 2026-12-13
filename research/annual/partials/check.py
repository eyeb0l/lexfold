"""Test partial-paragraph labels independently of the InternalLink audit.

The default replay is offline and uses the standard library. --pdf also checks
the printed words with two PDF engines and compares their physical positions.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
import re
from typing import NamedTuple
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
HOST = "https://www.legislation.gov.uk/"
L = "{http://www.legislation.gov.uk/namespaces/legislation}"
H = "{http://www.w3.org/1999/xhtml}"
IDENT = "{http://purl.org/dc/elements/1.1/}identifier"
ORIGINAL = {"ukpga": 36, "asp": 15, "nia": 6, "asc": 5}
ADDITIONS = {"ukla": 2, "ukcm": 4}
# Digests cover the URL, observed date, response status and digest of each file.
LOCKS = {
    "../evidence": "7ef6dfcc0d19727e6b8590c769b278efcd9b557dc0edeb223cf0b0c57faafbc6",
    "../primary/evidence": "83fa58a4ca6a9596d8e6388d00df3256db7d16c082d069cd6c958e95bf1ebd00",
    "../rendered": "f6e05451cbdeaad72dedea14471bebf799b95d24943bc07ef0c437ada049d004",
    "evidence": "d84b4e48ebf4cf3e4f1d2cac2fa6216d97137b31e261446761cfa56404e4da15",
    "styles": "bbfc761f0a17755e66eff4b36349f533356204f400a33d98148c8441b68f46d4",
}
ACTS = {"asp": "asp/2025/15", "ukpga": "ukpga/2025/33"}
SECTIONS = {"asp-s8": "8", "asp-s9": "9", "asp-s26": "26", "ukpga-s50": "50"}
ORDINARY = {"asp2-s8": "asp/2025/2/section/8", "ukpga8-s27": "ukpga/2025/8/section/27"}
STYLES = ["SPOlegislation.css", "legislation.css", "primarylegislation.css", "legislationOverwrites.css"]
ALLOWED_TAGS = {H+k for k in ("a", "div", "p", "span", "strong", "h3", "h4", "h5", "h6")}
ALLOWED_ATTRIBUTES = {"class", "id", "title", "href", "rel"}


class Case(NamedTuple):
    section: str
    source: str  # Nearest id-bearing ancestor of the amendment
    partial: str
    first_id: str
    left: str
    label: str
    after: str
    printed: tuple[int, str] | None = None  # File page including covers, then the observed line


CASES = [
    Case("asp-s8", "section-8-2-a", "p10002", "p10002", "after paragraph (d) insert", ",",
         "the effects of natural capital markets", (43, "same line")),
    Case("asp-s9", "section-9-2", "p10002", "p10002", "section 8(2) of this Act) insert", ",",
         "the relationship between scale and concentrations", (43, "same line")),
    Case("asp-s26", "section-26-2-e", "p10012", "p10012", "in subsection (11), after paragraph (b) insert", ", and",
         "explain, in that notification", (78, "same line")),
    Case("ukpga-s50", "p06226", "p10007", "p10007n1", "In subsection (4), for “warranted” there is to be substituted",
         "warranted—", "because the court has been notified", (69, "later line")),
    Case("ukpga-s50", "p06337", "p10007", "p10007n2", "in paragraph (b), for “warranted” there is to be substituted",
         "warranted—", "because the court has been notified", (70, "later line")),
    Case("asp2-s8", "section-8-2-b", "p10001", "p10001", "after sub-paragraph (ii) insert",
         "or", "under section 49A"),
    Case("ukpga8-s27", "section-27-1-c", "p10001", "p10001", "at the end, insert",
         ";", "the submission of a film"),
]
TYPO = "in the words before paragaph (a)"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def address(name):
    if name in ORDINARY:
        return HOST + ORDINARY[name] + "/enacted"
    return HOST + ACTS[name.split("-")[0]] + f"/section/{SECTIONS[name]}/enacted"


def expected_files():
    for name in SECTIONS:
        yield name + ".html", address(name)
        yield name + ".xml", address(name) + "/data.xml"
    for prefix, act in ACTS.items():
        yield prefix + ".pdf", HOST + act + "/pdfs/" + prefix + "_202500" + act[-2:] + "_en.pdf"


def manifest(directory):
    raw = (HERE / directory / "manifest.json").read_bytes()
    require(sha256(raw).hexdigest() == LOCKS[directory], "Check manifest " + directory)
    return json.loads(raw)


def read(directory, receipt, filename, url):
    require(receipt["url"] == url and receipt["http"] == 200 and not receipt.get("failure")
            and receipt["file"] == filename + ".gz" and Path(filename).name == filename
            and datetime.fromisoformat(receipt["observed"]).utcoffset() is not None, "Check receipt " + url)
    raw = gzip.decompress((HERE / directory / receipt["file"]).read_bytes())
    require(sha256(raw).hexdigest() == receipt["sha256"], "Changed bytes " + url)
    return raw


def collection(directory, sizes):
    log = manifest(directory)
    expected = [f"{s}/2025/{i}/enacted" + suffix for s, n in sizes.items() for i in range(1, n+1)
                for suffix in (("", "/welsh") if s == "asc" else ("",))]
    older = {"asp/2010/15/enacted"} if directory == "../evidence" else set()
    require(set(log) == set(expected) | older, "Different annual coverage")
    for key in expected:
        raw = read(directory, log[key], key.replace("/", "-") + ".xml", HOST + key + "/data.xml")
        root = ET.fromstring(raw)
        uri = HOST.replace("https:", "http:") + key
        require(root.tag == L+"Legislation" and root.get("DocumentURI") == root.findtext(".//"+IDENT) == uri,
                "Wrong text " + key)
        yield key, root


def fold(text):
    return " ".join(text.split())


def words(node):
    return fold("".join(node.itertext()))


def inspect(root, counts=None):
    """Count the same token separately within its amendment and its document."""
    primary, = root.findall(L + "Primary")
    require(len(primary.findall(L+"Body")) == 1, "Expected exactly one body")
    parents = {node: p for p in root.iter() for node in p}
    ids = Counter(el.get("id") for el in root.iter() if el.get("id"))
    rows = []
    blocks = [b for area in primary if area.tag in {L+"Body", L+"Schedules"}
              for b in area.iter(L+"BlockAmendment")]
    for index, block in enumerate(blocks, 1):
        parent = parents[block]
        place = list(parent).index(block)
        follows_text = place > 0 and parent[place-1].tag == L+"Text"
        first_child_text = len(block) > 0 and block[0].tag == L+"Text"
        marks = block.get("PartialRefs")
        if counts is not None:
            counts[marks is not None, follows_text, first_child_text] += 1
        if marks is None:
            require(not (follows_text and first_child_text), "Unmarked candidate for a run-on")
            continue
        # This restriction is checked on these observations. The schema allows lists.
        require(len(marks.split()) == 1 and follows_text and words(parent[place-1]), "Check the partial group")
        token, = marks.split()
        part = next(block.iter(L+"Text"), None)
        require(part is not None and part.get("id"), "No first Text identifier")
        if not first_child_text:
            require(block[0].tag == L+"P2para" and len(block[0]) and block[0][0] is part,
                    "Unexpected wrapper")
        source = parent
        while not source.get("id") and source in parents:
            source = parents[source]
        require(source.get("id"), "No source id")
        rows.append(dict(block=index, source=source.get("id"), partial=token,
                         document_matches=ids[token],
                         local_matches=sum(el.get("id") == token for el in block.iter()),
                         first_text_id=part.get("id"), first_child_text=first_child_text))
    return len(blocks), rows


def shape(node):
    return (node.tag, node.attrib, fold(node.text or ""), [
        (shape(c), fold(c.tail or "")) for c in node
    ])


def fragment(raw, url, whole, number):
    root = ET.fromstring(raw)
    require(root.get("DocumentURI") == whole.get("DocumentURI") and
            root.findtext(".//"+IDENT) == url.replace("https:", "http:"), "Wrong section edition")
    here, = root.findall(f".//{L}P1[@id='section-{number}']")
    there, = whole.findall(f".//{L}P1[@id='section-{number}']")
    require(shape(here) == shape(there), "Section differs from whole Act")
    return root


def article(raw, url):
    doc = ET.fromstring(raw)
    links = [el.get("href") for el in doc.iter(H+"link")
             if el.get("rel") == "alternate" and el.get("type") == "application/xml"]
    require(links == ["/" + url.removeprefix(HOST) + "/data.xml"], "Incorrect HTML counterpart")
    body, = doc.findall(f".//{H}div[@id='viewLegContents']/{H}div[@id='viewLegSnippet']")
    require("LegSnippet" in body.get("class", "").split(), "Missing legislation snippet")
    return body


def check_opening(root, case):
    """Tie a numbered location, its instruction and the opening words together."""
    provision, = root.findall(f".//*[@id='{case.source}']")
    parent, = [p for p in provision.iter() if p.find(f"{L}BlockAmendment[@PartialRefs]") is not None]
    block, = parent.findall(f"{L}BlockAmendment[@PartialRefs]")
    index = list(parent).index(block)
    part = next(block.iter(L+"Text"))
    require(index and parent[index-1].tag == L+"Text" and words(parent[index-1]).endswith(case.left)
            and block.get("PartialRefs") == case.partial and part.get("id") == case.first_id
            and words(part) == case.label and case.after in words(block)[:70],
            "Different XML opening at " + case.source)


def inspect_html(body, section):
    cases = [case for case in CASES if case.section == section]
    paragraphs = list(body.iter(H+"p"))
    runs = [el for el in body.iter(H+"span") if "LegRunOnAmendment" in el.get("class", "").split()]
    linked = {node for link in body.iter(H+"a") if link.get("href") for node in link.iter()}
    require(cases and len(runs) == sum(c.section != "asp-s26" for c in cases), "Unexpected number of run-on spans")
    result = []
    for _, source, _, _, left, label, after, printed in cases:
        pos, = [i for i, p in enumerate(paragraphs) if left in words(p)]
        src, = [i for i, p in enumerate(paragraphs) if p.find(f".//*[@id='{source}']") is not None]
        # The two insertions within Schedule A2 have no nearer id in the XML.
        require(pos-src == {"p06226": 10, "p06337": 7}.get(source, 0), "Wrong HTML provision")
        lead = words(paragraphs[pos])
        if section == "asp-s26":
            opening = paragraphs[pos+1]
            require(src == pos and lead.endswith(left) and opening.get("id") == "p10012"
                    and words(opening) == "“"+label, "Changed separate paragraph")
            next_pos = pos+2
            placement = "separate paragraph"
        else:
            opening, = [el for el in paragraphs[pos].iter(H+"span") if el in runs]
            require(words(opening) == "“"+label and lead.endswith(left+" “"+label), "Changed run-on words")
            next_pos = pos+1
            placement = "inside instruction"
        require(linked.isdisjoint(opening.iter()), "The opening includes a hyperlink")
        require(after in words(paragraphs[next_pos]), "Wrong words after the opening")
        record = dict(source=source, html=placement, opening=label)
        if printed is not None:
            # Frozen readings for the standard-library replay. --pdf remeasures them.
            record.update(pdf_page=printed[0], print=printed[1])
        result.append(record)
    return result


def printed_line(text, left, label, source):
    def find(term, start=0):
        search = text.search(term, index=start, match_case=True)
        try:
            location = search.get_next()
            require(location and (start or not search.get_next()), "Check PDF occurrence at " + source)
            return location
        finally:
            search.close()

    end = sum(find(left))
    start, length = find("“" + label, end)
    require(start > end and text.get_text_range(end, start-end).isspace(), "PDF gap at " + source)
    previous = text.get_charbox(end-1, loose=True)
    quote = text.get_charbox(start, loose=True)
    last = text.get_charbox(start+length-1, loose=True)
    require(abs(quote[1] - last[1]) < 1, "Opening splits across lines at " + source)
    if abs(previous[1] - quote[1]) < 1 and previous[2] < quote[0]:
        return "same line"
    require(quote[3] < previous[1], "Indeterminate PDF position at " + source)
    return "later line"


def verify_pdf(files):
    import pypdf
    import pypdfium2 as pdfium

    positions = {}
    for name in ACTS:
        raw = files[name+".pdf"]
        first = pypdf.PdfReader(io.BytesIO(raw))
        second = pdfium.PdfDocument(raw)
        try:
            require(len(first.pages) == len(second) == {"asp": 159, "ukpga": 101}[name], "Wrong PDF")
            for section, source, _, _, left, label, after, printed in CASES:
                if printed is None or not section.startswith(name+"-"):
                    continue
                number = printed[0]
                page = second[number-1]
                text = page.get_textpage()
                try:
                    for content in (first.pages[number-1].extract_text(), text.get_text_bounded()):
                        normal = fold(content)
                        start = left+" “"+label
                        require(normal.count(start) == 1 and after in normal.split(start)[1][:65],
                                "Different PDF text at " + source)
                    positions[source] = printed_line(text, left, label, source)
                finally:
                    text.close()
                    page.close()
            if name == "ukpga":
                page = second[67]
                text = page.get_textpage()
                try:
                    require(all(fold(t).count(TYPO) == 1 for t in
                                (first.pages[67].extract_text(), text.get_text_bounded())), "Check PDF p. 68")
                finally:
                    text.close()
                    page.close()
        finally:
            second.close()
    return positions


def inputs():
    log = manifest("evidence")
    urls = dict(expected_files())
    require(set(log) == set(urls), "Wrong section controls")
    files = {name: read("evidence", log[name], name, url) for name, url in urls.items()}
    rendered = manifest("../rendered")
    for name, path in ORDINARY.items():
        filename = path.replace("/", "-") + "-enacted.html"
        files[name+".html"] = read("../rendered", rendered[filename], filename, address(name))
    return files


def styles():
    log = manifest("styles")
    require(set(log) == set(STYLES), "Different stylesheet list")
    output = {}
    for name in STYLES:
        text = read("styles", log[name], name, HOST+"styles/"+name).decode("utf-8-sig")
        require("Crown copyright" in text[:280] and "Open Government Licence v3.0" in text[:280] and "@import" not in text
                and "</style" not in text.lower(), "Inspect stylesheet " + name)
        output[name] = text
    return output


def fragments():
    """Build inert HTML in memory. Do not serve or follow any source URLs."""
    sheets = styles()
    files = inputs()
    output = {}
    for name in [*SECTIONS, *ORDINARY]:
        raw = files[name+".html"]
        body = article(raw, address(name))
        inspect_html(body, name)
        names = re.findall(r'@import "/styles/([A-Za-z]+[.]css)";', raw.decode())
        require(names == (STYLES if name.startswith("asp") else STYLES[1:]), "Different stylesheet order")
        for el in body.iter():
            require(el.tag in ALLOWED_TAGS and set(el.attrib) <= ALLOWED_ATTRIBUTES, "Unexpected HTML")
            el.tag = el.tag.removeprefix(H)
            el.attrib.pop("href", None)
        body.tail = None
        text = ET.tostring(body, encoding="unicode", method="html")
        output[name] = dict(html='<div id="viewLegContents">'+text+'</div>',
                            styles=names, cases=[dict(source=c.source, left=c.left, label=c.label)
                                                 for c in CASES if c.section == name])
    return dict(sheets=sheets, pages=output)


def census():
    """Preserve every mark and keep the whole documents needed for cross-checks."""
    all_docs = []
    shapes = Counter()
    selected = {}
    wanted = {whole_key(name) for name in [*SECTIONS, *ORDINARY]}
    for folder, sizes in [("../evidence", ORIGINAL), ("../primary/evidence", ADDITIONS)]:
        for key, root in collection(folder, sizes):
            n, rows = inspect(root, shapes)
            all_docs.append({"key": key, "blocks": n, "rows": rows})
            if key in wanted:
                selected[key] = root
    # Presence of a mark, immediately follows Text, first child is Text.
    require(shapes == {(False, True, False): 2844, (False, False, False): 57,
                       (True, True, True): 207, (True, True, False): 1}, "Check block positions")
    rows = [r for d in all_docs for r in d["rows"]]
    totals = Counter((r["document_matches"], r["local_matches"], r["first_child_text"],
                      r["partial"] == r["first_text_id"]) for r in rows)
    require(totals == {(1, 1, True, True): 203, (2, 1, True, True): 2,
                       (0, 0, True, False): 2, (1, 1, False, True): 1},
            "Recheck the distributions")
    summary = dict(texts=len(all_docs), with_marks=sum(bool(d["rows"]) for d in all_docs),
                   blocks=sum(d["blocks"] for d in all_docs), partial_marks=len(rows))
    require(summary == dict(texts=73, with_marks=31, blocks=3109, partial_marks=208), "Check document counts")
    require(not any(d["rows"] for d in all_docs if d["key"].split("/")[0] in ADDITIONS), "Check extra series")
    return summary, all_docs, selected


def whole_key(name):
    return address(name).removeprefix(HOST).split("/section/")[0] + "/enacted"


def rebuild(pdf=False):
    styles()
    summary, all_docs, selected = census()
    files = inputs()
    examples = {}
    for name in [*SECTIONS, *ORDINARY]:
        url = address(name)
        key = whole_key(name)
        whole = selected[key]
        cases = [c for c in CASES if c.section == name]
        body = article(files[name+".html"], url)
        if name in SECTIONS:
            clip = fragment(files[name+".xml"], url, whole, SECTIONS[name])
            _, marks = inspect(clip)
            require([(r["source"], r["partial"], r["first_text_id"]) for r in marks] ==
                    [(c.source, c.partial, c.first_id) for c in cases], "Different partial in " + name)
            if name == "ukpga-s50":
                require(words(clip).count(TYPO) == words(body).count(TYPO) == 1, "Check the spelling control")
        else:
            comparisons = next(d["rows"] for d in all_docs if d["key"] == key)
            for case in cases:
                row, = [r for r in comparisons if r["source"] == case.source]
                require(row["document_matches"] == row["local_matches"] == 1 and row["first_child_text"],
                        "Check comparison passage")
        for case in cases:
            check_opening(whole, case)
        examples[name] = dict(url=url, checks=inspect_html(body, name))
    if pdf:
        positions = verify_pdf(files)
        require(positions == {r["source"]: r["print"] for sample in examples.values()
                             for r in sample["checks"] if "pdf_page" in r}, "Check PDF positions")
    return dict(scope="Body and Schedules, 2025 primary legislation, both Senedd languages",
                totals=summary, examples=examples, documents=all_docs)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", action="store_true")
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--fragments", action="store_true", help="Feed isolated snippets to layout.cjs")
    args = parser.parse_args()
    if args.write and not args.pdf:
        parser.error("--write requires --pdf")
    answer = rebuild(args.pdf)
    target = HERE / "results.json"
    if args.write:
        target.write_text(json.dumps(answer, ensure_ascii=False, indent=2)+"\n")
    published = json.loads(target.read_bytes())
    require(answer == published, "Published results changed")
    if args.fragments:
        print(json.dumps(fragments()))
    else:
        print(answer["totals"], "XML and HTML" + (" and PDF" if args.pdf else ""))
