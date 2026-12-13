"""Replay five selected passages in three Lords prints and one as-enacted Act."""
import argparse
from collections import defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
STORE = HERE / "evidence"
ANNUAL = HERE.parent / "evidence"
ACT = "ukpga/2025/21/enacted"
API = "https://bills-api.parliament.uk/api/v1/"
PRINTS = {
    41: ("5901041.xml", 56544, 5216, "as introduced", "2024-10-24", "2024-10-24T11:45:04Z"),
    59: ("5901059.html", 57769, 5630, "as amended in Committee", "2025-01-16", None),
    82: ("5901082.xml", 59797, 6230, "as amended on Report", "2025-03-17", "2025-03-18T15:39:41Z"),
}
AKN = "{http://docs.oasis-open.org/legaldocml/ns/akn/3.0}"
UK = "{https://www.legislation.gov.uk/namespaces/UK-AKN}"
CLML = "{http://www.legislation.gov.uk/namespaces/legislation}"
BOARD = "_267adf13-4294-4b5c-9448-22f38d161793"
PANEL = "_9bb314e7-2ec5-4129-b263-eb34f6237504"


def check(condition, message):
    if not condition:
        raise ValueError(message)


def read(path, sha):
    data = path.read_bytes()
    if path.suffix == ".gz":
        data = gzip.decompress(data)
    check(hashlib.sha256(data).hexdigest() == sha, f"digest mismatch for {path.name}")
    return data


def words(node):
    return " ".join("".join(node.itertext()).split())


def address(path, act=False):
    """Encode ONLY the clause and Schedule paths in the transcription."""
    start, *rest = path.split("/")
    if start.startswith("s"):
        native = ("section-" if act else "sec_") + start[1:]
        prefix = "subsec"
    else:
        native = ("schedule-" if act else "sched_") + start
        if rest:
            native += ("-paragraph-" if act else "__para_") + rest.pop(0)
        prefix = "subpara"
    for part in rest:
        step = prefix if part.isdigit() else "para"
        native += ("-" if act else f"__{step}_") + part
    return native


def move(path, stage):
    """Two observed renumberings, applied on both sides of a reference."""
    if stage in (41, 59):
        return path
    fields = path.split("/")
    if len(fields) >= 2 and fields[0] == "2":
        fields[1] = {"16": "17", "29": "31"}.get(fields[1], fields[1])
    return "/".join(fields)


def edition(stage, data):
    if stage == 59:
        # The retained HTML sections are balanced. Only the void br needs closing.
        return ET.fromstring(b"<sections>" + data.replace(b"<br>", b"<br/>") + b"</sections>")
    return ET.fromstring(data)


def timeline(stage, root, catalogue, record):
    if stage == "Act":
        check(root.tag == CLML + "Legislation" and root.get("DocumentURI") ==
              "http://www.legislation.gov.uk/" + ACT, "unexpected Act")
        check(root.findtext(".//{*}title") == "Football Governance Act 2025", "unexpected title")
        assent = root.find(".//{*}EnactmentDate").get("Date")
        check(assent == "2025-07-21", "unexpected assent date")
        return {"title": "Football Governance Act 2025", "royal_assent": assent}
    name, publication, doc, stage_name, date, stamp = PRINTS[stage]
    pub = next(p for p in catalogue if p["id"] == publication)
    item = next(f for f in pub["files"] if f["id"] == doc)
    check(pub["title"] == f"HL Bill {stage} ({stage_name})" and pub["house"] == "Lords"
          and pub["displayDate"] == date + "T00:00:00", "unexpected print or display date")
    check(item["filename"] == name and item["contentLength"] == record["original_bytes"]
          and record["url"] == API + f"Publications/{publication}/Documents/{doc}/Download"
          and "https://bills-api.parliament.uk" + item["downloadUrl"] == record["url"],
          "catalogue and archive disagree")
    if stamp:
        check(root.tag == AKN + "akomaNtoso", "unexpected XML format")
        for key, value in (("varProjectId", "UK001023"), ("varStageVersion", stage_name),
                           ("varBillTitle", "Football Governance Bill [HL]")):
            check(root.find(f".//*[@eId='{key}']").get("showAs").lower() == value.lower(), "Bill identity")
        dates = [x.get("date") for x in root.iter(AKN + "FRBRdate") if x.get("name") == "published"]
        check(dates == [stamp] * 3, "XML publication date")
    return {"title": pub["title"], "catalogue_date": date, "xml_published": stamp}


class Passage:
    def __init__(self, root, stage):
        self.stage = stage
        self.act = stage == "Act"
        self.html = stage == 59
        self.identifier = "id" if self.act or self.html else "eId"
        self.guid = "data-guid" if self.html else "GUID"
        self.link = CLML + "InternalLink" if self.act else "a" if self.html else AKN + "ref"
        self.parents = {x: y for y in root.iter() for x in y}
        self.index = defaultdict(list)
        self.guids = defaultdict(list)
        for node in root.iter():
            if node.get(self.identifier):
                self.index[node.get(self.identifier)].append(node)
            if node.get(self.guid):
                self.guids[node.get(self.guid)].append(node)

    def find(self, path):
        native = address(move(path, self.stage), self.act)
        nodes = self.index.get(native, [])
        check(len(nodes) == 1, f"missing or duplicate address {native}")
        node = nodes[0]
        check(self.act or self.guids.get(node.get(self.guid)) == [node], f"missing or duplicate GUID {native}")
        number = words(node[0].find("./span[@class='num']") if self.html else node[0])
        parts = move(path, self.stage).split("/")
        if len(parts) == 1 and not path.startswith("s"):
            check(re.match(rf"^Schedule {parts[0]}(?: |$)", number), f"Schedule label at {native}")
        else:
            check(number.strip("()") == parts[-1].removeprefix("s"), f"printed number at {native}")
        if "/" in path:
            parent = self.find(path.rsplit("/", 1)[0])
            ancestor = self.parents.get(node)
            while ancestor is not None and ancestor is not parent:
                ancestor = self.parents.get(ancestor)
            check(ancestor is parent, f"wrong enclosing provision at {native}")
        return node

    def trace(self, link, row):
        source, label, target = row
        origin = self.find(source)
        destination = self.find(target)
        host = self.parents[link]
        while not host.get(self.identifier) or host.get(self.identifier).endswith(("__intro", "__wrapup")):
            host = self.parents[host]
        check(host is origin and words(link) == label, f"source or label at {source}")
        native = destination.get(self.identifier)
        if self.act:
            check(link.get("Ref") == native, f"Act target at {source}")
            for key in ("IdURI", "DocumentURI"):
                check(link.get(key) and link.get(key) == destination.get(key), f"{key} at {source}")
        else:
            check(link.get("href") == "#" + native, f"Bill target at {source}")
            tag = self.parents[link] if self.html else link
            check(not self.html or tag.tag == "cite", "expected a citation")
            check(tag.get("class") == "valid", f"class at {source}")
            check(tag.get("data-uk-targetguid" if self.html else UK + "targetGuid") ==
                  destination.get(self.guid), f"target GUID at {source}")
        return [origin.get(self.identifier), words(link), native]

    def controls(self):
        for key, text in (
            ("2/16/1", "a member of the Board"), ("2/29/1", "a member of a committee of the Expert Panel"),
            ("2/16/5", "subsequent meetings of the Board or the committee of the Board"),
            ("2/29/5", "subsequent meetings of the committee of the Expert Panel"),
            ("s45/3", "the period of 10 years"), ("s46/3", "the period of 5 years"),
            ("9/7/2", "any of the following provisions of Schedule 7"),
            ("9/2/2", "A censure statement is a statement"),
            ("7/2/2", "A club also commits a relevant infringement"),
            ("7/2/2/g", "an urgent direction under section 79"),
        ):
            check(text in words(self.find(key)), f"context at {key}")
        for letter in "cdg":
            self.find("7/2/2/" + letter)
            if letter != "g":
                self.find("9/2/2/" + letter)
        check(address("9/2/2/g", self.act) not in self.index, "unexpected Schedule 9 (g)")
        if not self.act:
            check(self.find("2/16").get(self.guid) == BOARD and self.find("2/29").get(self.guid) == PANEL,
                  "the two Schedule 2 paragraphs changed identities")

    def inspect(self, blocks):
        self.controls()
        rows, identities = [], {}
        for key, entries in blocks.items():
            links = list(self.find(key).iter(self.link))
            check(len(links) == len(entries), f"fragment count at {key}")
            for link, row in zip(links, entries, strict=True):
                rows.append(self.trace(link, row))
                if not self.act:
                    for path in (key, row[0], row[2]):
                        identities[path] = self.find(path).get(self.guid)
        return rows, identities


def compare(blocks, data, metadata, catalogue):
    check(list(blocks) == ["2/16", "2/29", "s45/3", "s46/3", "9/7/2"] and
          [len(group) for group in blocks.values()] == [10, 10, 3, 3, 25], "passage selection")
    check(catalogue["billId"] == 3832 and len(catalogue["publications"]) == 3, "catalogue selection")
    editions = []
    for stage in (*PRINTS, "Act"):
        root = edition(stage, data[stage])
        info = timeline(stage, root, catalogue["publications"], metadata[stage])
        rows, ids = Passage(root, stage).inspect(blocks)
        if stage == 41:
            identities = ids
        elif stage != "Act":
            check(ids == identities, "provision GUIDs changed between prints")
        check([r[1:] for r in rows[:10]] == [r[1:] for r in rows[10:20]], "Schedule 2 sequences")
        editions.append({**info, "source": metadata[stage], "fragments": rows})
    return {
        "scope": "Five selected passages. Each row is a marked fragment, including repetitions. No error rate is estimated.",
        "columns": ["numbered source id", "label", "destination id"],
        "bill_guid_key": "HL Bill 41 addresses. s45/3 is clause 45(3). 2/16/7/b is Schedule 2 paragraph 16(7)(b). The same GUIDs occur in the Committee and Report prints after allowing for renumbering.",
        "bill_guids": identities,
        "controls": {
            "schedule_2": "For each print, the Board and Expert Panel passages have the same ten label and destination pairs. The first seven destinations are at or within the Expert Panel paragraph.",
            "schedule_9_paragraph_7_2": "The introduction names Schedule 7. In (b) and (d) the linked fragments divide between Schedules 9 and 7. The other five items stay within Schedule 7.",
            "paragraph_2_2_children": {"Schedule 7": ["c", "d", "g"], "Schedule 9": ["c", "d"], "tested": ["c", "d", "g"]},
            "clauses_45_and_46": "Both references to this section in subsection (3) target 45. The two preceding references to (2)(b) stay in their respective clauses.",
        },
        "editions": editions,
    }


def sources():
    manifest = json.loads((STORE / "manifest.json").read_bytes())
    check(set(manifest) == {"bill.json", *(v[0] for v in PRINTS.values())}, "source selection")
    check(manifest["bill.json"]["url"] == API + "Bills/3832/Publications", "catalogue URL")
    metadata, data = {}, {}
    for stage, (name, *_) in PRINTS.items():
        item = manifest[name]
        check(item["extract"] == name + ".gz", "extract name")
        data[stage] = read(STORE / item["extract"], item["extract_sha256"])
        metadata[stage] = item
    catalogue = json.loads(read(STORE / "catalogue.json", manifest["bill.json"]["extract_sha256"]))
    act = json.loads((ANNUAL / "manifest.json").read_bytes())[ACT]
    check(act["url"] == "https://www.legislation.gov.uk/" + ACT + "/data.xml"
          and act["http"] == 200 and act["file"] == "ukpga-2025-21-enacted.xml.gz", "Act record")
    data["Act"] = read(ANNUAL / act["file"], act["sha256"])
    metadata["Act"] = act
    return data, metadata, catalogue, manifest["bill.json"]


def replay():
    data, metadata, catalogue, record = sources()
    initial = (HERE / "transcription.json").read_bytes()
    result = compare(json.loads(initial)["blocks"], data, metadata, catalogue)
    return {
        "credit": "Contains Parliamentary information licensed under the Open Parliament Licence v3.0.",
        "licence": "https://www.parliament.uk/site-information/copyright/open-parliament-licence/",
        "act_credit": "Contains public sector information licensed under the Open Government Licence v3.0.",
        "act_licence": "https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/",
        "catalogue": record,
        "transcription_sha256": hashlib.sha256(initial).hexdigest(),
        **result,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true", help="replace the derived results")
    args = parser.parse_args()
    path = HERE / "results.json"
    result = replay()
    if args.record:
        path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    else:
        check(result == json.loads(path.read_bytes()), "recorded results changed")
    print("Checked 51 link fragments in each of three Lords prints and the Act.")
