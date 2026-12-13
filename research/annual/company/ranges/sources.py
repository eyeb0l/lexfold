"""Read the archived enacted legislation, without consulting any destination."""
from __future__ import annotations

import csv
from datetime import datetime
import gzip
from hashlib import sha256
import json
from pathlib import Path
from xml.etree import ElementTree as ET


HERE = Path(__file__).resolve().parent
LEG = "{http://www.legislation.gov.uk/namespaces/legislation}"
SITE = "https://www.legislation.gov.uk/"
HTTP = SITE.replace("https:", "http:")
SURVEY = "../../display/outward/survey.json.gz"
MANIFESTS = ["../../evidence/manifest.json", "../../primary/evidence/manifest.json"]
SEALS = {
    "protocol.md": "1808eacc229c8e69cca92fd3fc53644e4b4b9fe3d54921f5b6e714389cc2f7af",
    "readings.tsv": "9258fc48aa45e52c3dce4d4b5c92154e60c4538b2eaa090dd4c00ad0796c3385",
    "../protocol.md": "6ad4d4ea575393b670a2bd930ed11c6bd692e3146f87ce40707e6d8a33019757",
    SURVEY: "867ff8c72578b46bc1fb0d8411aa42af22f8f5e166c3a432b57bc84a3962f0ea",
    "../../display/outward/film.json": "50e155ecf91b7c9630b7cde23184f5e5bec061ff4d82ebad7e1aa44825d94d12",
    MANIFESTS[0]: "7ef6dfcc0d19727e6b8590c769b278efcd9b557dc0edeb223cf0b0c57faafbc6",
    MANIFESTS[1]: "83fa58a4ca6a9596d8e6388d00df3256db7d16c082d069cd6c958e95bf1ebd00",
    "inline.md": "9e566b891bae5bca1c1d2697b10b4e06aecf867c72f8b26a1df8ffca0e2757be",
    "inline-readings.tsv": "8d05462d8c7574102db2d64fe0b87f362e212ae38737bd540edf1c13ab274064",
    "local.json": "16544a1ec6acd31c98d0e7724c42f30e2d15c5cc8487c609e29856211d337f05",
    "../../display/alignment.json.gz": "5beb6b9d8d26a054ce78d28a1662ef4cfeffb1f4d1a3529e3849f5dd195b7979",
    "../../display/outward/local.json": "5782f8bddc5b9a4a23728ba4eeed30342ddb45eae14b7f5afcda829199e5c07e",
    "../../results.json": "fb7741ba3a81ba2ba1e079f82dce14b049db49021b5aa787948e2d12772cbaac",
    "../../blocks/results.json": "dc1d73aabf2e0b90bcffbc84b4f99aad093b7e4aeceb3a85a0f91629e19fedcb",
    "../../blocks/limits/comparisons.json": "456360796df33d93de724d7ff43ba29b60d6ed5470c0dc61ea692769728a0446",
    "controls/manifest.json": "7812355642f62f4eb986402611a2e8c76e811d2c1675b7c07998dae2545a0f72",
    "inforce/manifest.json": "2249926b5d0f1ffe8c95bc71cdf8194a2e7bd51e34d17ae6187e1c82a86a5dec",
    "delivery/manifest.json": "c6e9510d0dbec4aeb6be2c7e1b8229749b7cfd1da7fceca4c43c08f863614aa1",
    "receiving/manifest.json": "874a6b4624aaa284bd7c29e2236e2c41a1753df5107ea832dc86319d0106c9b7",
    "notices/manifest.json": "9c23f2f1bad3dc160e35c28d19a790f31a6f0952ade9ba90427e311c1dbfa2c0",
    "anchors/manifest.json": "72a51e57f16e0d61787739247637959c7c88bd7573b72a30055cb93ea7a88083",
    "bills/manifest.json": "186a6876a2a079300389920719468c235834f72cd16476e2cebffa9282790240",
    "../parliament/manifest.json": "57f7e158703b72226da0052fe473424ce28f93fb4e38f59cd9d7583089030d68",
    "../../rendered/manifest.json": "f6e05451cbdeaad72dedea14471bebf799b95d24943bc07ef0c437ada049d004",
    "../../blocks/editions/manifest.json": "744e18fa3bc8d5b70575a83a2576680e2f42400d862abb8176d1fa4128258093",
    "../../blocks/limits/evidence/manifest.json": "b6dd94124f2e6d802d0576c4202ec0a62958e28f54b611c94acd86d485174062",
    "../../editions/manifest.json": "9ab26e670fc31be157ba0ef9b5357d5b2b18a9ef54e5d4c334cf196e8c183aa3",
    "../../partials/evidence/manifest.json": "d84b4e48ebf4cf3e4f1d2cac2fa6216d97137b31e261446761cfa56404e4da15",
    "../../blocks/whole/manifest.json": "fd60f4e34a1f0ba7c9c6a9dda2de6e11681a81bea2b7e18dfa99034f6126926e",
    "../../display/evidence/manifest.json": "d1be7222211717f3f212a673cf85ed182b87f1a6b01b7bfb56614b7483cbc81c",
}
OUT = {LEG + "Citation", LEG + "ExternalLink"}
BLOCK = {LEG + "BlockAmendment", LEG + "BlockExtract"}
PARA = {LEG + "P" + str(i) for i in range(1, 8)}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(data):
    return sha256(data).hexdigest()


def read(path):
    content = (HERE / path).read_bytes()
    if path in SEALS:
        require(digest(content) == SEALS[path], "Review " + path)
    return content


def words(node):
    return " ".join("".join(node.itertext()).split())


def number(node):
    numeral = node.find(LEG + "Pnumber")
    return words(numeral) if numeral is not None else ""


def ancestors(node, parents):
    while node in parents:
        node = parents[node]
        yield node


def readings():
    rows = list(csv.DictReader(read("readings.tsv").decode().splitlines(), delimiter="\t"))
    table = {(r["edition"], r["address"]): r for r in rows}
    require(len(table) == len(rows) == 181, "Duplicate or missing reading")
    return table


def documents(*, raw=False):
    for path in SEALS:
        read(path)
    corpus = json.loads(gzip.decompress(read(SURVEY)))
    by_key = {d["key"]: d for d in corpus}
    require(len(corpus) == len(by_key) == 73, "Different editions")
    for source in MANIFESTS:
        entries = json.loads(read(source))
        for key, receipt in entries.items():
            if key == "asp/2010/15/enacted":  # Earlier comparator in the shared archive
                continue
            page = by_key.pop(key)
            require(receipt["url"] == SITE + key + "/data.xml" and receipt["http"] == 200
                    and receipt["file"] == key.replace("/", "-") + ".xml.gz"
                    and datetime.fromisoformat(receipt["observed"]).utcoffset() is not None, key)
            body = gzip.decompress(((HERE / source).parent / receipt["file"]).read_bytes())
            require(digest(body) == page["xml"] == receipt["sha256"], "Check " + key)
            root = ET.fromstring(body)
            dc = "{http://purl.org/dc/elements/1.1/}"
            require(root.tag == LEG + "Legislation" and root.get("DocumentURI") == HTTP + key
                    and root.findtext(".//" + dc + "identifier") == HTTP + key, key + " identity")
            yield (page, root, body) if raw else (page, root)
    require(not by_key, "Unmatched editions")


def captured(folder, name, url):
    receipt = json.loads(read(folder + "/manifest.json"))[name]
    require(receipt["url"] == receipt.get("effective", url) == url and receipt["http"] == 200
            and receipt["file"] == name + ".gz"
            and datetime.fromisoformat(receipt["observed"]).utcoffset() is not None, "Receipt for " + name)
    body = gzip.decompress((HERE / folder / receipt["file"]).read_bytes())
    require(digest(body) == receipt["sha256"], "Digest for " + name)
    return body


def single(root, identifier, attr="id"):
    result = [n for n in root.iter() if n.get(attr) == identifier]
    require(len(result) == 1, "Expected a single " + identifier)
    return result[0]
