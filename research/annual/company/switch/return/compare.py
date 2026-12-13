"""Compare printed field definitions and assertions in two local HMRC publications."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile

ARCHIVES = {
    994: "504c9dc643195bb5b9ab25a86b9cff59c6312de36ade035be01ca848d0b81bed",
    995: "50dbf54731dcb4b67d5965037aab7ffc64ff829528cf3c6d3cc91d61244b4984",
}
FIELDS = ("VideoGamesExpenditureCredit", "VGECclaim",
          "QualifyingExpenditureOnWhichVGECisClaimedInThisAccountingPeriod")
BOX = re.compile(r"\[P(?:35|45|85|90)[ABCD]?\]")


def read(path, version):
    raw = Path(path).read_bytes()
    if sha256(raw).hexdigest() != ARCHIVES[version]:
        raise ValueError(f"Expected HMRC v1.{version} archive")
    name = f"HMRC-CT-2014-v1-{version}/CT-2014-v1-{version}"
    with ZipFile(BytesIO(raw)) as archive:
        schema = ET.fromstring(archive.read(name + ".xsd"))
        rules = ET.fromstring(archive.read(name + ".sch"))
    types = ("CTwholePoundStructure", "CTpoundPenceStructure",
             "IRnonNegativeWholeUnitsMonetaryStructure", "CT_IRnonNegativeWholeUnitsMonetaryType",
             "CT_IRnonNegativeDecimalType", "CT_IRnonNegativeMonetaryStructure",
             "CT_IRnonNegativeMonetaryType", "CT_IRdecimalType")
    definitions = []
    for key in FIELDS + types:
        item, = schema.findall(f".//*[@name='{key}']")
        definitions.append(ET.tostring(item))
    codes = {d.get("id"): d.text for d in rules.findall(".//{*}diagnostic")}
    selected = []
    for rule in rules.findall(".//{*}rule"):
        context = rule.attrib["context"]
        for a in rule.findall("{*}assert"):
            test = a.attrib["test"]
            if BOX.search(a.text or "") or any(k in context or k in test for k in FIELDS):
                code = codes[a.attrib["diagnostics"].split()[0]]
                selected.append((code, a.attrib["id"], context.split("/ct:CreativeIndustries/")[-1], test))
    return definitions, selected


def main(first, second):
    one, two = read(first, 994), read(second, 995)
    if one != two or len(one[1]) != 13:
        raise ValueError("Field or rule comparison changed")
    print("error", "assertion", "context_below_CreativeIndustries", "test", sep="\t")
    for row in one[1]:
        print(*row, sep="\t")


if __name__ == "__main__":
    main(*sys.argv[1:])
