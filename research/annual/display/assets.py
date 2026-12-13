"""Optional published-site replay. Store scripts and styles outside the release."""
from __future__ import annotations

import argparse
import gzip
import json
from pathlib import Path
import re
import time
from urllib.parse import urljoin, urlsplit

from capture_html import HERE, SITE, require, acquire, FOLDER, remaining, existing, selection, load_json


def documents():
    existing_pages=existing()
    names=remaining()
    first=load_json(FOLDER/"manifest.json")
    replacements=load_json(HERE/"retry/manifest.json")
    require(first.keys()==names.keys() and {n for n,r in first.items() if "failure" in r}==replacements.keys(),
            "Check page and retry lists")
    for f,url in names.items():
        if f in replacements:
            row,directory=replacements[f],HERE/"retry"
        else:
            row,directory=first[f],FOLDER
        require(row["http"]==200 and url==row["url"] and first[f]["url"]==url,"Missing HTML for "+f)
        existing_pages[url]=(directory,row)
    require(existing_pages.keys()==selection().keys(),"Incomplete set of pages")
    from audit import read_bytes
    for url,(directory,r) in sorted(existing_pages.items()):
        name=url.removeprefix(SITE).replace("/","-")+".html.gz"
        yield url,directory,r,read_bytes(directory,r,url,name)


def includes(data,url):
    for path in re.findall(r'@import\s+(?:url\()?["\']?([a-zA-Z0-9_./-]+\.css)',data):
        yield urljoin(url,path)


def requested():
    resources=set()
    for url,_,_,raw in documents():
        data=raw.decode()
        # Screen presentation in modern browsers.
        resources.update(urljoin(url,p) for p in re.findall(r'<script [^>]*src="([^"]+)',data))
        resources.update(urljoin(url,p) for p in re.findall(r'<link [^>]*href="([^"]+\.css)"',data))
        resources.update(includes(data,url))
    return {url for url in resources if "/IE/" not in url and not url.endswith("/print.css")}


def names(urls):
    result={}
    for u in sorted(urls):
        address=urlsplit(u)
        require(u.startswith(SITE) and re.fullmatch(r"/(?:scripts|styles)/[\w.\-/]+\.(?:css|js)",address.path)
                and not address.query and not address.fragment and ".." not in address.path,"Review "+u)
        name=address.path[1:].replace("/","-")
        require(name not in result,"Name collides")
        result[name]=u
    return result


def collect(folder):
    require(not folder.is_relative_to(HERE.parents[2]),"Use a temporary folder outside the checkout")
    resources=requested()
    while True:
        index=names(resources)
        if (folder/"manifest.json").exists():
            book=load_json(folder/"manifest.json")
            if not set(book)<=index.keys():
                index.update({k:r["url"] for k,r in book.items()})
        acquire(folder,index,purpose="Check navigation in UK legislation, scripts and styles")
        book=load_json(folder/"manifest.json")
        for name,r in book.items():
            if name.endswith(".css") and "file" in r:
                data=gzip.decompress((folder/r["file"]).read_bytes()).decode("utf-8","replace")
                resources.update(includes(data,r["url"]))
        resources={url for url in resources if "/IE/" not in url and not url.endswith("/print.css")}
        if resources<=set(index.values()):
            return


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination",type=Path)
    collect(parser.parse_args().destination.resolve())
