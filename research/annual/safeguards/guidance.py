"""Two short checks of the department's guides. Store the observations without the pages."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
from html import unescape
import json
from pathlib import Path
import re
import subprocess

from bill_trace import check, HERE, serialise, text

BASE="https://www.gov.uk/government/publications/"
KEYS=["guide-to-the-renters-rights-act","investigatory-powers-guidance-for-renters-rights-act-2025"]
TITLES=["Guide to the Renters’ Rights Act","Investigatory powers guidance for Renters’ Rights Act 2025"]
RESULT=HERE/"guidance.json"
MARKS=["enforcement-and-investigatory-powers","asking-any-person-for-information"]
UPDATES=["2025-11-06","2026-05-08"]


def location(key):
    return BASE+key+"/"+key


def probe(html,i):
    match,=re.findall(r'<meta name="govuk:public-updated-at" content="([^"]+)"',html)
    check(match[:10]==UPDATES[i],"Review the new publication date")
    marker='<h2 id="'+MARKS[i]+'">'
    check(html.count(marker)==1,"Check the section heading")
    area=html.split(marker,1)[1].split("<h2 ",1)[0]
    body=text(unescape(re.sub(r"<[^>]+>","",area)))
    if not i:
        check("These powers are modelled on existing powers available for local trading standards" in body,
              "Check the account of the powers")
        return dict(updated=match,heading=MARKS[i],trading_standards=True)
    check("must comply with the Investigatory Powers Act 2016" in body and "Chapter 9" not in body
          and "Chapter 1 of Part 9" not in body and "Part 9" not in body,"Review the guidance on the IPA")
    sentence,=re.findall(r"The limitations on the use of information provided under ([^\n]*?) of the Renters",area)
    links=re.findall(r'href="https://www.legislation.gov.uk/ukpga/2025/26/section/(\d+)">section (\d+)</a>',sentence)
    check(links==[("116","116"),("117","117")],"Check the reference under limitations")
    return dict(updated=match,heading=MARKS[i],ipa=True,part9=False,
                provided_under=int(links[0][0]),limits=int(links[1][0]))


def collect(out):
    out.mkdir(parents=True,exist_ok=True)
    for key in KEYS:
        url=location(key)
        page,metadata=subprocess.check_output(["curl","--silent","--show-error","--max-time","48",
            "--max-filesize","2500000","--proto","=https","--user-agent","LexfoldResearch/1.0 (housing notices)",
            "--write-out","\n%{json}",url]).rsplit(b"\n",1)
        status=json.loads(metadata)
        check(status["http_code"]==200 and status["url_effective"]==url,"Guide unavailable")
        with (out/(key+".html")).open("xb") as f:
            f.write(page)
        with (out/(key+".json")).open("xb") as f:
            f.write(serialise(dict(http=200,final=url,curl_exit=0)))


def project(folder):
    out=[]
    for i,key in enumerate(KEYS):
        meta=json.loads((folder/(key+".json")).read_bytes())
        page=folder/(key+".html")
        url=location(key)
        check(meta==dict(http=200,curl_exit=0,final=url),"Check the response")
        raw=page.read_bytes()
        observed=datetime.fromtimestamp(page.stat().st_mtime,timezone.utc).isoformat(timespec="seconds")
        out.append(dict(http=200,observed=observed,url=url,sha256=sha256(raw).hexdigest(),title=TITLES[i],
                        **probe(raw.decode(),i)))
    return out


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("--fetch",action="store_true")
    parser.add_argument("--record",action="store_true")
    args=parser.parse_args()
    if args.fetch:
        collect(args.folder)
    rows=project(args.folder)
    if args.record:
        RESULT.write_bytes(serialise(rows))
    for was,now in zip(json.loads(RESULT.read_bytes()),rows,strict=True):
        for field in ("sha256","observed"):
            was.pop(field)
            now.pop(field)
        check(was==now,"Check the two readings again")
    print("Both guide passages agree")
