"""Project the fields needed for the notice checks, without addresses or contacts."""
from datetime import date
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.parse import unquote
from xml.etree import ElementTree as ET
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
API = "https://www.find-tender.service.gov.uk/api/1.0/ocdsReleasePackages/"
CUTOFF = "?limit=100&updatedTo=2026-12-01T23:59:59"
ZIP_BASE = "https://cdp-sirsi-production-fts-471112843276.s3.eu-west-2.amazonaws.com/Harvester/"
CATALOGUE = "https://ckan.publishing.service.gov.uk/api/3/action/package_show?id=uk-public-procurement-notices-"
PROCESSES = {"0446dd": None, "034083": {"057690-2025", "080117-2025"},
             "0397a1": {"024186-2023", "000595-2026"}}
EAST = "0446dd"
HULL = "034083"
NHS = "0397a1"
OGL = "http://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/"


def require(test, error):
    if not test:
        raise ValueError(error)


def digest(raw):
    return sha256(raw).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def one(rows, name):
    rows = list(rows)
    require(len(rows) == 1, f"{name} expected once, got {len(rows)}")
    return rows[0]


def words(node, path):
    child = one(node.findall(path), path)
    return " ".join(" ".join(child.itertext()).split())


def number(key):
    serial, year = key.split("-")
    return year + "/S 000-" + serial


def xml_value(node):
    if node.find("TEXT") is not None:
        require([e.tag for e in node] == ["TEXT"] and len(node.find("TEXT")), "Correction text")
        return dict(text="\n".join(p.text for p in node.findall("TEXT/P")))
    require([e.tag for e in node] in (["DATE"], ["DATE", "TIME"]), "Correction date")
    return dict(date=words(node, "DATE"), **({"time": words(node, "TIME")} if node.find("TIME") is not None else {}))


def currency(node, path):
    element = one(node.findall(path), path)
    require(element.get("CURRENCY") == "GBP", "Currency of " + path)
    return element.text


def project_xml(key, raw):
    root = ET.fromstring(raw)
    dialect = re.fullmatch(r"\{http://enotice.service.gov.uk/resource/schema/(ted|UK)/R2.0.9/publication\}TED_EXPORT", root.tag)
    require(dialect and root.get("DOC_ID") == key, "Wrong notice or vocabulary " + key)
    for node in root.iter():
        node.tag = node.tag.rsplit("}", 1)[-1]
    require(words(root, "CODED_DATA_SECTION/NOTICE_DATA/NO_DOC_OJS") == number(key), "Publication number")
    form = one((n for n in root.find("FORM_SECTION") if n.tag != "NOTICE_UUID"), "notice form")
    kind = form.get("FORM")
    require(kind in ("F02", "F03", "F14") and form.tag == kind + "_2014" and form.get("LG") == "EN"
            and form.get("CATEGORY") == "ORIGINAL", "Unexpected form")
    result = dict(sha256=digest(raw), dialect=dialect[1], form=kind,
                  published=date.fromisoformat(words(root, "CODED_DATA_SECTION/REF_OJS/DATE_PUB")).isoformat(),
                  buyer=words(form, "CONTRACTING_BODY/ADDRESS_CONTRACTING_BODY/OFFICIALNAME"),
                  title=words(form, "OBJECT_CONTRACT/TITLE"))
    if kind == "F14":
        result["target"] = words(form, "COMPLEMENTARY_INFO/NOTICE_NUMBER_OJ")
        changes = one(form.findall("CHANGES"), key)
        change = one(changes.findall("CHANGE"), "individual change")
        where = one(change.findall("WHERE"), "WHERE")
        require([n.tag for n in changes] in (["CHANGE"], ["CHANGE", "INFO_ADD"])
                and [n.tag for n in change] == ["WHERE", "OLD_VALUE", "NEW_VALUE"]
                and {e.tag for e in where} <= {"SECTION", "LABEL", "LOT_NO"}, "Unexamined change")
        result["change"] = dict(section=words(where, "SECTION"), lot=where.findtext("LOT_NO"),
                                label=where.findtext("LABEL"),
                                old=xml_value(change.find("OLD_VALUE")), new=xml_value(change.find("NEW_VALUE")),
                                note=words(changes, "INFO_ADD") if changes.find("INFO_ADD") is not None else None)
        block = one(re.findall(rb"<CHANGES>.*?</CHANGES>", raw, flags=re.S), "CHANGES block")
        result["change_xml_sha256"] = digest(block)
    if kind == "F02":
        result["closing"] = [words(form, "PROCEDURE/DATE_RECEIPT_TENDERS"),
                             words(form, "PROCEDURE/TIME_RECEIPT_TENDERS")]
        if key == "024186-2023":
            duration = one(form.findall("OBJECT_CONTRACT/OBJECT_DESCR/DURATION"), "DPS duration")
            result["duration"] = [duration.text, duration.get("TYPE")]
            result["dated_end"] = form.findtext("OBJECT_CONTRACT/OBJECT_DESCR/DATE_END")
    if kind == "F03":
        result["procurement_gbp"] = currency(form, "OBJECT_CONTRACT/VAL_TOTAL")
        result["objects"] = [dict(lot=n.findtext("LOT_NO"), title=n.findtext("TITLE/P"))
                             for n in form.findall("OBJECT_CONTRACT/OBJECT_DESCR")]
        result["awards"] = [dict(lot=n.findtext("LOT_NO"), contract=words(n, "CONTRACT_NO"),
                                 title=n.findtext("TITLE/P"),
                                 estimate_gbp=currency(n, "AWARDED_CONTRACT/VALUES/VAL_ESTIMATED_TOTAL"),
                                 total_gbp=currency(n, "AWARDED_CONTRACT/VALUES/VAL_TOTAL"))
                            for n in form.findall("AWARD_CONTRACT")]
    return result


def project_release(release):
    tender = release["tender"]
    result = dict(ocid=release["ocid"], released=release["date"], tags=release["tag"],
                  buyer=release["buyer"]["name"].strip(), title=tender["title"].strip())
    if "amendments" in tender:
        amendment = one(tender["amendments"], "amendment")
        result["change"] = one(amendment["unstructuredChanges"], "change")
        result["note"] = amendment.get("description")
    if "contracts" in release:
        result["contracts"] = []
        for record in release["contracts"]:
            value = record["value"]
            require(value["currency"] == "GBP", "Contract currency")
            award = one((a for a in release["awards"] if a["id"] == record["awardID"]), "contract award")
            result["contracts"].append(dict(title=award.get("title"), gbp=str(Decimal(str(value["amount"]))),
                                            lots=award.get("relatedLots")))
    if "lots" in tender:
        result["lots"] = [dict(id=n["id"], title=n.get("title")) for n in tender["lots"]]
    if "tenderPeriod" in tender:
        result["tender_end"] = tender["tenderPeriod"]["endDate"]
    if release["id"] == "024186-2023":
        lot = one(tender["lots"], "DPS")
        result["period"] = lot["contractPeriod"]
    return result


def content(directory, info):
    raw = (directory / info["file"]).read_bytes()
    require(digest(raw) == info["sha256"] and len(raw) == info["bytes"], "Different response " + info["url"])
    return raw


def extract(directory, manifest):
    """Read the listed downloads in place. Only selected notice XML is decompressed."""
    processes, releases, originals = {}, {}, {}
    for page in ("manual", "policy", "releases"):
        content(directory, manifest[page])
    for code, wanted in PROCESSES.items():
        entry = manifest["packages"][code]
        package = json.loads(content(directory, entry))
        ocid = "ocds-h6vhtk-" + code
        require(package["uri"] == entry["url"] == API + ocid + CUTOFF and not package.get("links", {}).get("next")
                and package["publisher"]["name"] == "Cabinet Office"
                and package["license"] == OGL and package["version"] == "1.1", "Package boundary")
        ids = []
        for release in package["releases"]:
            key = release["id"]
            require(key not in ids and release["ocid"] == ocid, "Repeated release or wrong procurement")
            ids.append(key)
            if wanted is None or key in wanted:
                require(key not in releases, "ID collision across the selected processes")
                single = manifest["notices"][key]
                notice = json.loads(content(directory, single))
                require(notice["uri"] == single["url"] == API + key + CUTOFF
                        and notice["license"] == OGL and notice["publisher"] == package["publisher"]
                        and notice["releases"] == [release], "Individual release differs from process " + key)
                releases[key] = project_release(release)
        processes[code] = dict(count=len(ids), selected=sorted(k for k in ids if wanted is None or k in wanted))
    for day, entry in manifest["archives"].items():
        catalogue = manifest["catalogues"][entry["catalogue"]]
        listing = json.loads(content(directory, catalogue))["result"]
        require(CATALOGUE + entry["catalogue"] == catalogue["url"] and
                listing["name"] == "uk-public-procurement-notices-" + entry["catalogue"], "Month")
        one((row for row in listing["resources"] if row["url"] == entry["url"]), day)
        require(entry["url"].startswith(ZIP_BASE+day[:7]+"/")
                and unquote(entry["url"]).endswith(".zip"), "Archive URL")
        content(directory, entry)
        with ZipFile(directory / entry["file"]) as archive:
            for item in archive.infolist():
                filename = Path(item.filename)
                key = filename.stem
                if filename.suffix != ".xml" or key not in releases:
                    continue
                require(key not in originals and item.file_size < 1_000_000, "Duplicate or large XML")
                originals[key] = project_xml(key, archive.read(item))
                require(originals[key]["published"] == day, "Publication differs from daily archive")
    require(originals.keys() == releases.keys(), "Unpaired exports")
    return dict(processes=processes, records={key: dict(xml=originals[key], ocds=releases[key])
                                            for key in sorted(releases)})
