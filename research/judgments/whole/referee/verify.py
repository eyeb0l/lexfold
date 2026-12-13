"""Replay the selection and compare the editorial register with the sealed readings."""

import argparse
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
WHOLE = HERE.parent
SEAL = "8b07d49938773feebaac460e93547143f8ea43d7dd8ef9651e2638416489c934"
ARMS = {"web": "observed", "paper": "editions"}

# One-based PDF viewer pages checked against the private editions.
# Each key is a page, each value gives the paragraphs linked to it.
# Gatwick [61](iii) is on page 19, one page after the paragraph starts.
PAGES = {
    "[2024] UKSC 28": {21: [53], 22: [54], 28: [77, 78], 29: [79, 80],
                       30: [81], 43: [127], 46: [137, 138], 49: [149]},
    "[2024] UKSC 40": {17: [53], 21: [69], 30: [95], 32: [102], 34: [106, 107],
                       41: [125], 44: [132], 45: [136], 46: [139], 52: [162]},
    "[2024] UKSC 43": {5: [14], 6: [17], 7: [21], 16: [59, 60], 17: [62],
                       18: [66], 19: [75], 20: [76, 80], 22: [85], 26: [100]},
    "[2025] UKSC 11": {20: [70, 71], 23: [82], 24: [83, 84, 85, 86], 25: [88]},
    "[2025] UKSC 15": {32: [93, 94], 33: [98], 50: [156], 51: [157, 158, 159],
                       52: [160], 58: [181], 61: [183], 66: [203]},
    "[2025] UKSC 30": {43: [150], 44: [153, 154, 155], 46: [159, 161, 162],
                       69: [249, 250, 251]},
    "[2025] UKSC 33": {20: [52], 65: [198, 199], 66: [201, 202], 67: [204],
                       68: [207], 71: [217], 72: [220, 222], 73: [224, 225, 226],
                       110: [339]},
    "[2025] UKSC 43": {22: [72], 23: [73], 25: [78, 79], 26: [81, 82], 27: [84],
                       30: [94], 31: [96], 32: [98, 99], 39: [121]},
    "[2025] UKSC 48": {29: [97], 30: [99], 31: [101, 102, 103], 32: [104],
                       44: [147], 45: [149, 151], 46: [152, 153], 51: [168]},
    "[2025] UKSC 49": {10: [21], 18: [47], 19: [51], 20: [54], 21: [58, 59],
                       22: [62], 23: [63, 65, 66]},
    "[2026] UKSC 11": {12: [34], 13: [38], 15: [45], 18: [61, 63], 19: [64],
                       21: [75], 22: [76, 78], 23: [82], 24: [84]},
    "[2026] UKSC 14": {12: [35], 16: [50, 51, 52], 19: [61, 62], 24: [81],
                       31: [105, 106], 48: [161]},
}

# Separate primary checks, outside the sealed reading exercise.
ADDITIONAL = {
    "[2024] UKSC 43": "https://caselaw.nationalarchives.gov.uk/ewhc/fam/2020/1134",
    "[2025] UKSC 11": "https://www.judiciaryni.uk/files/judiciaryni/decisions/"
                      "Hartlands%20%28NI%29%20Limited%27s%20Application.pdf#page=39",
    "[2025] UKSC 15": "https://caselaw.nationalarchives.gov.uk/ewhc/fam/2010/16",
    "[2025] UKSC 30": "https://supremecourt.uk/uploads/uksc_2013_0022_judgment_298efa52dc.pdf#page=34",
    "[2025] UKSC 48": "https://www.catribunal.org.uk/sites/cat/files/2023-02/"
                      "2023.02.17_1382_Final%20Ruling%20%28Strike%20out%29%20%5B2023%5D%20CAT%209.pdf#page=8",
    "[2025] UKSC 49": "https://tribunalsdecisions.service.gov.uk/utiac/2023-ukut-00115",
    "[2026] UKSC 11": "https://www.bailii.org/ew/cases/EWHC/QB/2017/2114.html",
}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def checked_bytes(path, digest):
    raw = path.read_bytes()
    check(sha256(raw).hexdigest() == digest, f"Digest mismatch for {path}")
    return raw


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        check(key not in result, f"Duplicate JSON key {key}")
        result[key] = value
    return result


def read_results(path=HERE / "results.json"):
    return json.loads(path.read_bytes(), object_pairs_hook=unique_keys)


def selection(web, paper):
    if web["answer"] != paper["answer"]:
        return "different"
    if web["answer"] == "open":
        return "both open"
    if web["answer"] == "yes" and set(web["pin"]).isdisjoint(paper["pin"]):
        return "disjoint yes"
    return None


def selected(whole=WHOLE):
    seals = json.loads(checked_bytes(whole / "seals.json", SEAL))
    checked_bytes(whole / "protocol.md", seals["protocol"])
    found = {}
    for year, count in ((2024, 43), (2025, 49), (2026, 38)):
        citations = [f"[{year}] UKSC {n}" for n in range(1, count + 1)]
        registers = {}
        for arm in ARMS:
            name = f"{arm}{year}"
            for part in ("answers", "manifest"):
                digest = seals["readings"][name][part]
                table = json.loads(checked_bytes(whole / name / f"{part}.json", digest))
                check([r["citation"] for r in table] == citations, f"{name} {part} coverage")
                registers[arm, part] = table
        for i, citation in enumerate(citations):
            originals = {arm: registers[arm, "answers"][i] for arm in ARMS}
            group = selection(**originals)
            if group:
                sources = {arm: registers[arm, "manifest"][i] for arm in ARMS}
                check(len({Path(m["file"]).stem for m in sources.values()}) == 1,
                      f"{citation} mismatched editions")
                found[citation] = (group, originals, sources)
    check(found.keys() == PAGES.keys(), "Selection differs from checked pinpoints")
    return found


class Paragraphs(HTMLParser):
    def __init__(self):
        super().__init__()
        self.numbers = set()
        self.parts = None

    def handle_starttag(self, tag, attrs):
        if tag == "p":
            self.parts = []

    def handle_data(self, data):
        if self.parts is not None:
            self.parts.append(data)

    def handle_endtag(self, tag):
        if tag == "p" and self.parts is not None:
            match = re.match(r"\s*(\d+)\.\s", "".join(self.parts))
            if match:
                self.numbers.add(int(match[1]))
            self.parts = None


def check_archives(court, sources, pins, citation):
    for arm, directory in ARMS.items():
        source = sources[arm]
        raw = checked_bytes(court / directory / source["file"], source["sha256"])
        if arm == "web":
            parser = Paragraphs()
            parser.feed(raw.decode("utf-8"))
            parser.close()
            missing = set(pins) - parser.numbers
            check(not missing, f"{citation} absent HTML paragraphs {sorted(missing)}")


def verify(rows, court=None, whole=WHOLE):
    cases = selected(whole)
    check(isinstance(rows, list) and [r["citation"] for r in rows] == list(cases),
          "Expected the selected citations once each in citation order")
    for row in rows:
        c = row["citation"]
        group, originals, sources = cases[c]
        check(row["selection"] == group, f"{c} wrong group")
        for arm, original in originals.items():
            check(json.dumps(row[arm], sort_keys=True) == json.dumps(original, sort_keys=True),
                  f"{c} changed {arm} record")
        check(row["answer"] in ("yes", "open", "none"), f"{c} invalid answer")
        for field in ("case", "support", "authority", "reason", "doubt", "overlap"):
            check(isinstance(row[field], str) and row[field].strip(), f"{c} missing {field}")
        pdf = sources["paper"]["url"]
        links = [{"pin": pins, "url": f"{pdf}#page={page}"} for page, pins in PAGES[c].items()]
        pins = [p for link in links for p in link["pin"]]
        check(row["pin"] == pins and row["links"] == links, f"{c} incorrect pinpoints or PDF links")
        check(row["html"] == sources["web"]["url"] and row["additional"] == ADDITIONAL.get(c),
              f"{c} incorrect source link")
        if court:
            check_archives(court, sources, pins, c)


def check_report(rows, report):
    lines = [line for line in report.splitlines() if line.startswith("| [")]
    check(len(lines) == len(rows), "Report coverage")
    for row, line in zip(rows, lines):
        c = row["citation"]
        readings = f'{row["web"]["answer"]} / {row["paper"]["answer"]}'
        check(line.startswith(f'| {c} | {readings} | {row["answer"]} | '),
              f"{c} report classification")
        links = re.findall(r"\[([^\]]+)\]\(([^)]+)\)", line)
        pages = {n: entry["url"] for entry in row["links"] for n in entry["pin"]}
        destinations = [url for _, url in links]
        check(any(url in pages.values() for url in destinations), f"{c} missing Court link")
        if row["additional"]:
            check(row["additional"] in destinations, f"{c} missing additional link")
        for label, url in links:
            if url != row["additional"]:
                number = re.search(r"¶(\d+)$", label)
                check(number and pages.get(int(number[1])) == url, f"{c} report pinpoint")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--court", type=Path, help="also check observed/ HTML and editions/ PDFs")
    args = parser.parse_args()
    rows = read_results()
    verify(rows, args.court)
    check_report(rows, (HERE / "README.md").read_text(encoding="utf-8"))
    print(f"Verified {len(rows)} editorial records against 130 sealed pairs."
          + (" Checked 24 archived originals." if args.court else ""))
