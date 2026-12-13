"""Pair XML observations with actual anchor spans on dated publisher pages."""
from __future__ import annotations

from collections import Counter
from html.parser import HTMLParser
import re
from urllib.parse import urlsplit

from audit import HERE, SITE, load_json, read_bytes, require
from editions import DATES, PATH, URLS
from rendered import FOLDER, provision, urls


def compact(text):
    return re.sub(r"\s+", "", text)


class PrintedLinks(HTMLParser):
    """Count characters, omitting whitespace, within the legislation's HTML.

    Keep empty href, missing markup, and working-looking anchors distinct.
    Formatting spans inside a link are common in inserted text.
    """
    def __init__(self, raw, url):
        super().__init__()
        self.url = url
        self.ids = {}
        self.xml = []
        self.current = None
        self.anchors = {}
        self.text = ""
        self.body = False
        self.feed(raw.decode("utf-8"))
        self.close()
        require(self.body and self.current is None, "Incomplete reading page " + url)
        require(self.xml == [urlsplit(url).path+"/data.xml"], "Reading page has the wrong XML edition " + url)

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        identity = attributes.get("id", "")
        if identity == "viewLegContents":
            require(not self.body, "More than one legislation body in " + self.url)
            self.body = True
        if not self.body:
            if (tag == "link" and attributes.get("rel") == "alternate"
                    and attributes.get("type") == "application/xml"):
                self.xml.append(attributes.get("href"))
            return
        if identity:
            self.ids.setdefault(identity, []).append(len(self.text))
        if tag == "a" and "href" in attributes:
            require(self.current is None, "Nested anchors")
            self.current = (len(self.text), attributes)

    def handle_data(self, data):
        if self.body:
            self.text += compact(data)

    def handle_endtag(self, tag):
        if tag == "a" and self.current is not None:
            start, attrs = self.current
            self.anchors[start, len(self.text)] = attrs
            self.current = None

    def locate(self, row):
        """Find the text first, without looking at the link destination."""
        positions = self.ids.get(row["source"]["id"], [])
        # Nested number spans can repeat an ID at the same character offset.
        # Accept one start position and report the raw multiplicity separately.
        require(len(set(positions)) == 1, f"Source anchor {row['source']['id']} in {self.url}")
        # The anchor is often a span around a printed number. Its closing
        # tag precedes the provision's text. Stop at the next unrelated
        # provision instead, ignoring subordinate numbers and layout spans.
        identity = row["source"]["id"]
        limit = min((pos for mark, offsets in self.ids.items()
                     if mark.startswith(("section-", "schedule-"))
                     and not mark.startswith(identity+"-")
                     for pos in offsets if pos>positions[0]), default=len(self.text))
        left = compact(row["left"])[-48:]
        right = compact(row["right"])[:48]
        token = compact(row["label"])
        candidates = [m.start() + len(left) for m in re.finditer(
            re.escape(left + token + right), self.text)
            if positions[0] <= m.start() + len(left)
            and m.start() + len(left) + len(token) <= limit]
        require(len(candidates) == 1, f"Check context for {row['index']} in {self.url}")
        return candidates[0], candidates[0]+len(token)

    def link(self, row, start, end, date):
        require(self.text[start:end] == compact(row["label"]), "Different label")
        target = self.anchors.get((start,end))
        if target is None:
            # A differently sized link spanning this text would need review.
            require(not any(x < end and y > start for x,y in self.anchors), "Overlapping anchor")
            return {"status": "plain"}
        href = target["href"]
        if not href:
            return {"status": "empty", "href": ""}
        if href.startswith("#"):
            require(href == "#" + row["ref"] and len(self.ids.get(href[1:], [])) == 1,
                    "Missing or different fragment in " + self.url)
        else:
            dest = row["target"]["address"]
            require(bool(dest) and href == urlsplit(dest).path.removesuffix("/enacted") + "/" + date,
                    "Different public path in " + self.url)
        return {"status": "same", "href": href, "title": target.get("title","")}

    def compare(self, row, date, previous=None):
        require(date in DATES and urlsplit(self.url).path.endswith("/"+date),
                "Comparison date disagrees with the page " + self.url)
        start,end=self.locate(row)
        hit=self.link(row,start,end,date)
        if previous:
            left=start-len(compact(previous["label"]))
            hit["preceding"]=self.link(previous,left,start,date)
        return dict(hit, source=self.url+"#"+row["source"]["id"],
                    source_ids=len(self.ids[row["source"]["id"]]))


def matched_pages(summary, records):
    pages={}
    receipts=[]
    for folder, expected in [(FOLDER,urls(summary)), (PATH,URLS)]:
        manifest=load_json(folder/"manifest.json")
        require(set(manifest)==set(expected), "Check HTML coverage")
        for file,url in expected.items():
            if not file.endswith(".html"):
                continue
            receipt=manifest[file]
            pages[url]=PrintedLinks(read_bytes(folder,receipt,url,file+".gz"),url)
            receipts.append(dict(receipt, file=str((folder/receipt["file"]).relative_to(HERE))))
    counts={}
    for date in DATES:
        scores=Counter()
        pair_counts=Counter()
        for event in summary["flags"]:
            url=provision(event)+"/"+date
            before=None
            if "pair" in event["issues"]:
                before=records[event["key"]][event["pair"]["previous"]-1]
            view=pages[url].compare(event,date,before)
            if before:
                event["preceding"]={"index":before["index"],"label":before["label"],
                                    "ref":before["ref"],"address":before["target"]["address"]}
                pair_counts[view["preceding"]["status"]+" / "+view["status"]]+=1
            event.setdefault("html", {})[date]=view
            scores[view["status"]]+=1
        counts[date]={"focus":dict(scores),"pairs":dict(pair_counts)}
    # A third, similar provision was never flagged. Use the same live-page
    # comparison as for the two disagreements, in both editions.
    witnesses=[]
    for section in ("3","4","5"):
        group="section-"+section+"-2-c-i"
        key="asp/2025/4/enacted"
        rows=[r for r in records[key] if r["source"]["id"]==group]
        require(len(rows)==(4 if section=="4" else 3),"Wrong number of Scottish terms")
        for r in rows:
            for date in DATES:
                url=SITE+"asp/2025/4/section/"+section+"/"+date
                result=pages[url].compare(r,date)
                require(result["status"]=="same", "Scottish link no longer matches")
                witnesses.append(dict(section=section,edition=date,label=r["label"],**result))
    return {"pages":sorted(receipts,key=lambda r:r["url"]), "counts":counts, "scottish_links":witnesses}
