"""Compare each full-title excerpt with the legislative body of the dated page."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
DATA = ROOT / "data"
EVIDENCE = HERE / "evidence"
sys.path[:0] = [str(ROOT / "tests"), str(HERE.parent)]
from pinpoints import LEG, provision_id, require, serial
from title_marks import paths
from record import html

MANIFEST = "bf4b2cec284727b33bec0437c0e47d5633aebcface2e7735b93ee5fb714b57a3"
DATE = "2025-01-01"
IGNORED = {
    "LegAnnotations", "LegCommentaryLink", "LegExtentRestriction", "LegChangeDelimiter",
    "LegFootnotes", "LegFootnote", "LegFootnoteRef", "LegFootnotesContainer", "LegMarginNoteRef",
    "eniw", "LegCommentaryItem", "LegAnnotationsGroupHeading",
}


def digest(data):
    return sha256(data).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def compact(text):
    return "".join(text.split())


def ranges(text, excerpt):
    """Keep the start of the title itself. Several excerpts can cover the same words."""
    before, title, after = map(compact, excerpt)
    before = before.removeprefix("…")
    after = after.removesuffix("…")
    needle = before + title + after
    require(title and needle, "Empty title")
    offset = 0
    while (start := text.find(needle, offset)) >= 0:
        yield (start, start + len(before), start + len(needle))
        offset = start + 1


class Body:
    """Build offsets in the text, ignoring notes but preserving their tails."""
    def __init__(self, root, parent):
        self.nodes = []
        self.words = []
        self.footnotes = []
        self.warnings = []
        self.parent = parent
        self.offset = 0
        self.walk(root)
        self.text = "".join(self.words)

    def add(self, text):
        if text:
            part = compact(text)
            if part:
                self.words.append(part)
                self.offset += len(part)

    def walk(self, node):
        classes = node.get("class", "").split()
        if IGNORED.intersection(classes):
            return
        start = self.offset
        label = node.get("id", "")
        # A renumbered rule may retain its former number in a child ID.
        # The Companies Act also drops a chapter from some child IDs.
        if label.startswith(self.parent.partition("-")[0] + "-"):
            self.nodes.append((label, self.offset))
        self.add(node.text)
        for child in node:
            tail = child.tail or ""
            if ("LegFootnoteRef" in child.get("class","").split()
                    and self.words and self.words[-1].endswith("(") and tail.startswith(")")):
                # Only remove a pair of brackets proven to enclose a note marker.
                self.words[-1] = self.words[-1][:-1]
                self.offset -= 1
                self.footnotes.append(self.offset)
                tail = tail[1:]
            self.walk(child)
            self.add(tail)
        if "LegBlockNotYetInForce" in classes:
            heading, = [el for el in node if "LegBlockNotYetInForceHeading" in el.get("class","").split()]
            self.warnings.append((start,self.offset," ".join("".join(heading.itertext()).split())))

    def runs(self, label):
        """Stop at a different numbered marker outside the labelled subtree."""
        for index, (key, start) in enumerate(self.nodes):
            if key != label:
                continue
            if index and self.nodes[index-1] == (key, start):
                continue
            stop = next((at for sibling, at in self.nodes[index+1:]
                         if at > start and not sibling.startswith(label + "-")), len(self.text))
            yield start, stop

    def compare(self, hit):
        all_matches = list(ranges(self.text, hit["snippet"]))
        windows = list(self.runs(hit["anchor"]))
        local = [(left,mid,end) for left,mid,end in all_matches
                 if any(start <= left and end <= stop for start,stop in windows)]
        count = self.text.count(compact(hit["snippet"][1]))
        if local:
            status = "pin"
        elif all_matches:
            status = "elsewhere" if windows else "body"
        else:
            status = "title" if count else "absent"
        candidates = local or all_matches
        signals = sorted({warning for opening,closing,warning in self.warnings
                          for _,pos,_ in candidates if opening<=pos<closing})
        return dict(match=status, excerpts=len(all_matches), within=len(local),
                    markers=len(windows), titles=count,
                    positions=[mid for _,mid,_ in candidates],
                    warnings=signals,
                    notes=any(left < p < end for left,_,end in candidates for p in self.footnotes))


def candidate_text(receipt, directory=EVIDENCE):
    file = ROOT/receipt["shared"] if "shared" in receipt else directory/receipt["file"]
    require(file.resolve().is_relative_to(ROOT), "File outside the publication")
    raw = gzip.decompress(file.read_bytes())
    require(digest(raw)==receipt["sha256"], "A page changed " + receipt["url"])
    return raw


def snippet(raw):
    root = ET.fromstring(raw)
    sections = [x for x in root.iter() if x.get("id")=="viewLegSnippet"]
    require(len(sections)==1, "Check the legislative body")
    return sections[0]


def join(passages):
    groups = defaultdict(list)
    for number, hit in enumerate(passages, 1):
        groups[LEG+hit["origin"]+"/"+DATE].append((number,hit))
    return groups


def pair(readings, data):
    """Allocate distinct positions even when two excerpts contain the same title."""
    assigned = {}
    def allocate(n, seen):
        for pos in readings[n]["positions"]:
            if pos in seen:
                continue
            seen.add(pos)
            if pos not in assigned or allocate(assigned[pos],seen):
                assigned[pos]=n
                return True
        return False
    for n in data:
        if readings[n]["positions"]:
            require(allocate(n,set()), "Two XML mentions claimed the same printed words")
    return {n:pos for pos,n in assigned.items()}


def document(raw, url):
    """Check the dated alternate rather than trusting an undated canonical alone."""
    root = ET.fromstring(raw)
    head = root.find("{*}head")
    links = [(el.get("rel"),urljoin(url,el.get("href"))) for el in head.findall("{*}link")]
    require(("alternate",url+"/data.xml") in links,"Dated XML link " + url)
    canonical, = [href for key,href in links if key=="canonical"]
    expected = url.rsplit("/",1)[0]
    if canonical != expected:
        path = urlsplit(url).path
        require(path.startswith(("/nia/","/nisi/")) and canonical==expected.replace("/ni","",1),
                "Unexpected canonical variant " + url)
    matches = [n for n in root.iter() if n.get("id")=="viewLegSnippet"]
    require(len(matches)==1,"Legislative text on "+url)
    return matches[0], canonical==expected


def history(entry):
    def when(receipt):
        stamp = datetime.fromisoformat(receipt["observed"])
        require(stamp.utcoffset()==timezone.utc.utcoffset(None), "Observation needs UTC")
        return stamp
    attempts = entry.get("attempts",[])
    require(entry["http"]==200 and when(entry).date().isoformat()=="2026-12-13", "Access check")
    if not attempts:
        return "earlier"
    require(attempts[-1]==dict(http=200,observed=entry["observed"])
            and all(r["http"] in (0,500,502) for r in attempts[:-1])
            and all(when(x)<when(y) for x,y in zip(attempts,attempts[1:])), "Retrieval order")
    return " ".join(str(row["http"]) if row["http"] else "timeout" for row in attempts)


def graph(src, marks, flags, records):
    """Rebuild every pair, holding the publisher's tagged references constant."""
    sample = {(e["source"],e["target"]):e["methods"] for e in records if e["inSample"]}
    citations = {k for k,v in sample.items() if "Citation" in v}
    pairs = [(h["source"],h["target"]) for h in src]
    require(set(pairs)=={k for k,v in sample.items() if "SampleTitle" in v}
            and set(pairs)|citations==set(sample),"Scope of title search")
    baseline = paths(sample)
    def change(removed):
        reduced = citations | {key for i,key in enumerate(pairs,1) if i not in removed}
        updated = paths(reduced)
        require(updated.keys() <= baseline.keys(),"New path appeared")
        delta = Counter(len(v)-len(baseline[k]) for k,v in updated.items())
        require(min(delta,default=0)>=0, "Unexpected shortcut")
        return dict(mentions=len(src)-len(removed), direct=len(reduced), reachable=len(updated),
                    lost=len(baseline)-len(updated), longer=len(updated)-delta[0],
                    extra={str(n):v for n,v in sorted(delta.items()) if n>0},
                    removed=[dict(source=s,target=t,instead=updated.get((s,t)))
                             for s,t in sorted(sample.keys()-reduced)])
    absent = {n for n,f in flags.items() if f["match"]=="absent"}
    ended = {n for n,f in flags.items() if f.get("past")}
    future = {n for n,f in flags.items() if f.get("future")}
    prospective = {n for n,h in enumerate(src,1) if h["prospective"]}
    no_marker = {n for n,f in flags.items() if f["match"]!="pin"}
    hidden = absent | {n for n,f in flags.items() if f["warnings"]}
    groups = {"all":set(), "html":absent, "markers":no_marker, "unflagged":hidden, "end":ended,
              "either_end":ended|future,"inline":marks,"prospective":prospective,
              "html_inline":absent|marks,"html_status":absent|prospective,
              "html_inline_status":absent|marks|prospective}
    return {k:change(v) for k,v in groups.items()}


def difference(src, flags, records):
    """Two selections can be the same size but lead readers to different Acts."""
    tagged = {(e["source"],e["target"]) for e in records if e["inSample"] and "Citation" in e["methods"]}
    def reached(selection):
        direct = tagged | {(src[n-1]["source"],src[n-1]["target"]) for n in selection}
        return selection, direct, set(paths(direct))
    pinned = reached({n for n,f in flags.items() if f["match"]=="pin"})
    unflagged = reached({n for n,f in flags.items() if f["match"]!="absent" and not f["warnings"]})
    names = ("mentions","direct","reachable")
    return {name:dict(common=len(a&b),only_markers=len(a-b),only_unflagged=len(b-a))
            for name,a,b in zip(names,pinned,unflagged,strict=True)}


def candidates():
    cutoff = json.loads(gzip.decompress((DATA/"corpus.json.gz").read_bytes()))
    require(cutoff["cutoff"]==DATE and not cutoff["missing"], "Corpus date or coverage")
    entries = defaultdict(list)
    for source in cutoff["records"]:
        for p1 in source["provisions"]:
            entries[p1["uri"]].append(p1)
    return entries


def timings(entries):
    # A P1 URI can have multiple territorial readings. Test whether any
    # carries each flag and keep the full corpus for the separate interval audit.
    return (sorted({e["versionEnd"] for e in entries if e["versionEnd"] and e["versionEnd"]<=DATE}),
            sorted({e["versionStart"] for e in entries if (e["versionStart"] or "")>DATE}))


def annotation(node):
    notes=[" ".join("".join(n.itertext()).split()) for n in node.iter()
           if "LegCommentaryText" in n.get("class","").split()]
    related=[s for s in notes if "repealed" in s]
    require(related, "Inspect the dots and the note")
    return related


def study():
    require(digest((EVIDENCE/"manifest.json").read_bytes())==MANIFEST,"Page register changed")
    source = read(EVIDENCE/"manifest.json")
    passages = read(DATA/"passages.json")["passages"]
    groups = join(passages)
    require(len(source)==len(groups) and {r["url"] for r in source.values()}==set(groups),
            "Check all and only the linked pages")
    require({s["file"] for s in source.values() if "file" in s}=={f.name for f in EVIDENCE.glob("*.gz")},
            "Check page archive inventory")
    entries = candidates()
    repeal = read(HERE.parent/"repeals.json")
    counts = Counter()
    markers = Counter()
    unmatched = []
    traces = Counter()
    by_series = defaultdict(Counter)
    findings = {}
    marked = set()
    for key,receipt in source.items():
        url = receipt["url"]
        traces[history(receipt)]+=1
        require(receipt.get("file",key+".gz")==key+".gz" and url.endswith("/"+DATE),"Page identity")
        raw = candidate_text(receipt)
        page,canonical = document(raw,url)
        series = url.removeprefix(LEG).split("/",1)[0]
        by_series[series]["pages"]+=1
        by_series[series]["canonical_differs"]+=int(not canonical)
        body = Body(page,provision_id(url))
        ids = []
        statuses, _ = html(raw,{h["anchor"] for _,h in groups[url]},True)
        for number,hit in groups[url]:
            data = body.compare(hit)
            label = hit["anchor"]
            point = url+"#"+label
            status = statuses[label]
            data.update(file=key,marker=status,anchor=label,title=hit["snippet"][1])
            require((data["markers"]==0)==(status=="missing"),"Unexpected marker " + point)
            require(data["match"] in {"pin","body","absent"},"Inspect title or excerpt "+point)
            if data["match"]=="absent":
                require(status=="missing" and re.fullmatch(r"[0-9]*[.]{3,}",body.text),"Review absence " + point)
                data["notes_on_page"]=annotation(page)
                unmatched.append(number)
            require(hit["origin"] in entries,"Missing P1 "+point)
            ends,starts=timings(entries[hit["origin"]])
            if ends:
                data["past"]=ends
            if starts:
                data["future"]=starts
            if hit["prospective"]:
                data["prospective"]=True
            expected = ["Valid from " + datetime.fromisoformat(s).strftime("%d/%m/%Y") for s in starts]
            if hit["prospective"]:
                expected.append("Prospective")
            require(data["warnings"]==expected,"Compare the displayed label and the XML at "+point)
            if point in repeal and repeal[point]["target"]==hit["target"] and repeal[point]["title"]==data["title"]:
                data["inline"]=True
                marked.add(number)
            counts[data["match"]]+=1
            markers[status]+=1
            ids.append(number)
            findings[number]=data
        for number,pos in pair(findings,ids).items():
            findings[number]["assigned"]=pos
    require(len(findings)==len(passages) and len(marked)==len(repeal),"Passage counts")
    original = read(DATA/"analysis.json")["graph"]
    impacts = graph(passages,marked,findings,original)
    detail = {name:dict(Counter(r["match"] for r in findings.values() if r.get(name)))
              for name in ["past","future","prospective","inline","notes"]}
    return dict(manifest=MANIFEST,passages=digest((DATA/"passages.json").read_bytes()),
                counts=dict(pages=len(groups),examples=len(findings),words=counts,markers=markers,
                            urls=len({(r["file"],r["anchor"]) for r in findings.values()}),
                            at_least_two=sum(r["excerpts"]>1 for r in findings.values()),
                            at_least_two_within=sum(r["within"]>1 for r in findings.values()),
                            flags=detail,series=by_series,requests=traces),
                absent=sorted(unmatched),graph=impacts,difference=difference(passages,findings,original),
                records=[dict(n=n,**r) for n,r in sorted(findings.items())])


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write",action="store_true")
    args=cli.parse_args()
    report=study()
    data=serial(report)
    target=HERE/"results.json"
    if args.write:
        target.write_bytes(data)
    require(data==target.read_bytes(),"Inspect the HTML comparison")
    print(report["counts"]["examples"],"mentions",report["counts"]["words"])
    print("Graph using the dated HTML:", report["graph"]["html"])


if __name__=="__main__":
    main()
