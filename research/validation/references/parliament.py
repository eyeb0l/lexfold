"""Read Parliament’s series of published XML Bill texts and the individual amendment."""
from __future__ import annotations

from argparse import ArgumentParser
from datetime import datetime, timezone
import gzip
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import time
from urllib.parse import urlparse
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
SOURCE = HERE/"parliament"
API = "https://bills-api.parliament.uk"
PUBLICATIONS = API+"/api/v1/Bills/3929/Publications"
AMENDMENT = API+"/api/v1/Bills/3929/Stages/20214/Amendments/10027795"
EXPECTED = [58202,59863,60806,62877,63460,63525]
TITLES = [
    "Bill 173 as introduced",
    "Bill 205 after Commons committee",
    "HL Bill 101 from the Commons",
    "HL Bill 136 after Lords committee",
    "HL Bill 146 after Lords report",
    "Bill 332, Lords amendments",
]
YEARS = ("1995", "2010")


def require(ok, why):
    if not ok:
        raise ValueError(why)


def editions(index):
    require(index["billId"]==3929,"Bill identifier")
    docs=[]
    for row in index["publications"]:
        if row["publicationType"]["name"]!="Bill":
            continue
        links=[e["url"] for e in row["links"] if e["url"].endswith(".xml")]
        links.extend(API+e["downloadUrl"] for e in row["files"] if e["contentType"]=="text/xml")
        if links:
            require(len(links)==1 and urlparse(links[0]).scheme=="https" and
                    urlparse(links[0]).netloc in ("bills-api.parliament.uk","publications.parliament.uk"),
                    "Review XML edition URLs")
            docs.append(dict(issued=row["displayDate"][:10],id=row["id"],url=links[0]))
    docs.sort(key=lambda r:r["issued"])
    require([r["id"] for r in docs]==EXPECTED, "The parliamentary publication list has changed")
    return docs


def observe(folder):
    folder.mkdir(parents=True,exist_ok=True)
    listing=folder/"manifest.json"
    log=json.loads(listing.read_text()) if listing.exists() else {}
    restricted = {urlparse(r["url"]).hostname for r in log.values() if r["http"] in (403,429)}
    def fetch(id, url):
        file = folder/(id+".gz")
        if id in log:
            require(log[id]["url"]==url, "Unrelated receipt")
            if log[id]["http"]!=200:
                return None
            return gzip.decompress(file.read_bytes())
        if urlparse(url).hostname in restricted:
            log[id]=dict(url=url,file=None,http=None,failure="No further request after publisher restriction")
            listing.write_text(json.dumps(log,indent=2,sort_keys=True)+"\n")
            return None
        if log:
            time.sleep(2)
        result = subprocess.run(["curl","--silent","--show-error","--location","--max-redirs","3",
            "--max-time","65","--max-filesize","12000000","--proto","=https","--user-agent",
            "LexfoldResearch/1.0 (Publications and legislative cross-references)","--write-out",
            "\n%{http_code}",url],capture_output=True,check=True)
        stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
        raw,_,status=result.stdout.rpartition(b"\n")
        if status!=b"200":
            if status in (b"403",b"429"):
                restricted.add(urlparse(url).hostname)
            log[id]=dict(url=url,observed=stamp,file=None,http=int(status),failure="HTTP "+status.decode())
            listing.write_text(json.dumps(log,indent=2,sort_keys=True)+"\n")
            return None
        if id.endswith(".xml"):
            ET.fromstring(raw)
        else:
            json.loads(raw)
        file.write_bytes(gzip.compress(raw,mtime=0))
        log[id]=dict(url=url,file=file.name,http=200,observed=stamp,sha256=sha256(raw).hexdigest())
        listing.write_text(json.dumps(log,indent=2,sort_keys=True)+"\n")
        print(id,len(raw),flush=True)
        return raw

    publications=json.loads(fetch("publications.json",PUBLICATIONS))
    fetch("amendment.json",AMENDMENT)
    for row in editions(publications):
        fetch(str(row["id"])+".xml",row["url"])


def documents(folder=SOURCE):
    manifest=json.loads((folder/"manifest.json").read_text())
    require(set(manifest)=={"publications.json","amendment.json"}|{f"{k}.xml" for k in EXPECTED},
            "Missing or extra Bill material")
    def read(id,url):
        record=manifest[id]
        require(record["file"]==id+".gz" and record["http"]==200 and record["url"]==url,
                "Publication receipt differs")
        require(datetime.fromisoformat(record["observed"]).tzinfo is not None, "Missing timezone")
        raw=gzip.decompress((folder/record["file"]).read_bytes())
        require(sha256(raw).hexdigest()==record["sha256"],"Digest mismatch "+id)
        return raw

    docs=editions(json.loads(read("publications.json",PUBLICATIONS)))
    amendment=json.loads(read("amendment.json",AMENDMENT))
    require((amendment["billId"],amendment["billStageId"],amendment["amendmentId"],
             amendment["clause"],amendment["marshalledListText"],amendment["decision"])==
            (3929,20214,10027795,43,"40","Agreed"), "Check amendment")
    lines=" ".join(l["text"] for l in amendment["amendmentLines"])
    require(all("Criminal Procedure (Scotland) Act "+y in lines for y in YEARS), "References in amendment 40")
    for entry,title in zip(docs,TITLES,strict=True):
        receipt=manifest[str(entry["id"])+".xml"]
        if receipt["http"]!=200:
            require(receipt["url"]==entry["url"] and "failure" in receipt and not receipt.get("file")
                    and "sha256" not in receipt,"Contradictory receipt")
            entry.update(title=title,mentions=None,target=None,failure=receipt["failure"])
            continue
        raw=read(str(entry["id"])+".xml",entry["url"])
        root=ET.fromstring(raw)
        text=" ".join("".join(root.itertext()).split())
        entry.update(title=title,mentions={y:text.count("Criminal Procedure (Scotland) Act "+y) for y in YEARS},
                     target=text.count("210A(10)"))
    return docs


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--fetch",type=Path)
    args=parser.parse_args()
    if args.fetch:
        if args.fetch.resolve()==SOURCE.resolve():
            parser.error("Please use a new folder")
        observe(args.fetch.resolve())
    for item in documents(args.fetch or SOURCE):
        print(item["id"],item["issued"],item["mentions"],item["target"])
