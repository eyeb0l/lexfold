"""Trace reference codes across an insertion, a receiving Act and an unrelated match."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
import gzip
from html.parser import HTMLParser
from io import StringIO
import json
from pathlib import Path
import re
import sys
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import panel_rules
from observed import BASE, PUBLISHER, act, check, digest, manifest, serial, source, text, unique, words

DATA = HERE.parents[3]/"data"
E = "identifiers/evidence"
L = "{http://www.legislation.gov.uk/namespaces/legislation}"
H = "{http://www.w3.org/1999/xhtml}"
SKIP = {L+t for t in ("Versions", "Commentaries", "Metadata", "ExplanatoryNotes",
                      "Footnotes", "BlockAmendment", "BlockExtract")}
CTA = "ukpga/2009/4"
EA = "ukpga/2002/40"
SA = "ukpga/2020/17"
FS = "ukpga/2000/8"
FS23 = "ukpga/2023/29"
DM = "ukpga/2024/13"
FA = "ukpga/2024/3"
DAY = "2025-01-01"
DATES = (DAY, "2025-03-19", "2025-03-20", "2026-12-01")
ORIGINS = ("schedule-1-paragraph-12-10", "schedule-2-paragraph-5-4")
ROWS = HERE/"links.tsv.gz"
REPORT = HERE/"results.json"


def locator(name, date, where=""):
    return "/".join(filter(None, (name, where, date)))


def edition(key, loc):
    raw = source(E, key, loc)
    record = manifest(E)[key]
    check(record["http"] == 200 and record["effective"] == record["url"], "Unexpected response " + loc)
    return raw


def official(key, loc):
    root = ET.fromstring(edition(key, loc + "/data.xml"))
    check(root.findtext(".//{http://purl.org/dc/elements/1.1/}identifier") ==
          PUBLISHER.replace("https:", "http:")+loc, "Unexpected edition " + loc)
    return root


def archive(row):
    name = row["id"]
    raw = gzip.decompress((DATA/"raw"/(name.replace("/", "-")+".xml.gz")).read_bytes())
    address = PUBLISHER + locator(name, DAY)
    check(digest(raw) == row["sha256"] and row["source"] == address+"/data.xml", "Changed source "+name)
    root = ET.fromstring(raw)
    check(root.get("DocumentURI", "").replace("http:", "https:") == address, "Wrong date "+name)
    return root


def leaders(element, parents):
    while element in parents:
        element = parents[element]
        yield element


def kind(chain):
    # Same exclusions as the graph comparison. Keep all the excluded links here.
    blocked = next((n.tag[len(L):] for n in chain if n.tag in SKIP), None)
    if blocked:
        return blocked
    if any(not n.tag.startswith(L) for n in chain):
        return "foreign-markup"
    nearest = next((n for n in chain if n.tag == L+"P1"), None)
    return "baseline" if nearest is not None and "/id/" in nearest.get("IdURI", "") else "outside-P1"


def inspect(root, name):
    roots = [p for p in root if p.tag in (L+"Primary", L+"Secondary")]
    check(len(roots) == 1, "Review document type "+name)
    ids = Counter(x.get("id") for x in root.iter() if x.get("id"))
    parents = {c:n for n in root.iter() for c in n}
    entries = []
    for rank, node in enumerate(roots[0].iter(L+"InternalLink"), 1):
        chain = list(leaders(node, parents))
        ref = node.get("Ref")
        check(ref and ref == ref.strip(), "Absent or irregular Ref")
        pin = next((n.get("id") for n in chain if n.get("id")), "")
        unit = next((n.get("id", "") for n in chain if n.tag == L+"P1"), "")
        uri = node.get("URI") or node.get("IdURI") or ""
        scope = kind(chain)
        paragraph = next((text(t.find(L+"Pnumber")) for t in chain if t.tag == L+"P1"
                          and t.find(L+"Pnumber") is not None), "")
        context = next((text(t) for t in chain if t.tag == L+"Text"), "")
        entries.append(dict(instrument=name, ordinal=rank, anchor=pin, unit=unit,
                            number=paragraph, sentence_sha256=digest(context.encode()) if context else "",
                            scope=scope, label=text(node), ref=ref, uri=uri, local=ids[ref]))
    return ids, entries


def summary(rows):
    missing = [r for r in rows if not r["local"]]
    return dict(links=len(rows), values=len({(r["instrument"], r["ref"]) for r in rows}),
                instruments=len({r["instrument"] for r in rows}),
                one=sum(r["local"] == 1 for r in rows), several=sum(r["local"] > 1 for r in rows),
                no_id=len(missing), no_id_values=len({(r["instrument"], r["ref"]) for r in missing}),
                affected=len({r["instrument"] for r in missing}),
                unlabelled=sum(not r["label"] for r in rows),
                unique_elsewhere=sum(r["outside"] == 1 for r in missing),
                unique_elsewhere_no_uri=sum(r["outside"] == 1 and not r["uri"] for r in missing),
                outside_counts=dict(Counter(str(r["outside"]) for r in missing)))


def census():
    with (DATA/"instruments.csv").open(newline="") as f:
        sample = list(csv.DictReader(f))
    check(len({r["id"] for r in sample}) == len(sample) == 61, "Incomplete comparison frame")
    hosts = defaultdict(list)
    entries, keep = [], {}
    for row in sample:
        name = row["id"]
        root = archive(row)
        ids, rows = inspect(root, name)
        entries.extend(rows)
        for ref in ids:
            hosts[ref].append(name)
        if name in (CTA, EA, SA, FS, FS23):
            keep[name] = root
    for r in entries:
        other = [k for k in hosts.get(r["ref"], ()) if k != r["instrument"]]
        r.update(outside=len(other), candidates=" ".join(other))
    per_file = {r["id"]:summary([n for n in entries if n["instrument"] == r["id"]]) for r in sample}
    scopes = {k:summary([n for n in entries if n["scope"] == k]) for k in {n["scope"] for n in entries}}
    main = [r for r in entries if r["scope"] == "baseline"]
    check((len(main), sum(not r["uri"] for r in main),
           sum(not r["uri"] and not r["local"] for r in main),
           sum(bool(r["uri"]) and not r["local"] for r in main)) ==
          (5335, 1956, 1463, 35), "Different population from the graph audit")
    report = dict(frame=len(sample), total=summary(entries), scopes=scopes, instruments=per_file,
                  addressed=summary([r for r in entries if r["uri"]]),
                  bare=summary([r for r in entries if not r["uri"]]))
    report["unique_tests"] = foreign_tests(entries, sample, keep)
    return report, keep, entries


def table(entries):
    buf = StringIO()
    output = csv.DictWriter(buf, list(entries[0]), delimiter="\t", lineterminator="\n")
    output.writeheader()
    output.writerows(entries)
    return buf.getvalue().encode("utf-8")


class Page(HTMLParser):
    """Record explicit HTML destinations and reading order, including empty hrefs."""
    def __init__(self, raw):
        super().__init__()
        self.href = None
        self.anchors = []
        self.ids = Counter()
        self.row, self.cell = None, None
        self.rows = []
        self.visible = []
        self.positions = {}
        self.feed(raw.decode())
        self.close()
        check(self.href is None and self.row is None, "Unclosed index")

    def handle_starttag(self, tag, attrs):
        info = dict(attrs)
        for x in {info.get("id"), info.get("name") if tag == "a" else None} - {None, ""}:
            self.ids[x] += 1
            self.positions[x] = len(self.visible)
        if tag == "tr":
            check(self.row is None, "Nested table")
            self.row = dict(id=info.get("id"), cells=[], anchors=[])
        if tag == "td" and self.row is not None:
            self.cell = []
        if tag == "a" and "href" in info:
            check(self.href is None, "Nested link")
            self.href = dict(url=info["href"], title=info.get("title"), label=[],
                             note="LegCommentaryLink" in info.get("class", "").split())

    def handle_data(self, data):
        self.visible.append(data)
        if self.href is not None:
            self.href["label"].append(data)
            if self.href["note"]:
                return
        if self.cell is not None:
            self.cell.append(data)

    def handle_endtag(self, tag):
        if tag == "td" and self.cell is not None:
            self.row["cells"].append(words("".join(self.cell).strip(" []\n\t\r")))
            self.cell = None
        if tag == "tr" and self.row is not None:
            self.rows.append(self.row)
            self.row = None
        if tag == "a" and self.href is not None:
            self.href["label"] = words("".join(self.href["label"])).strip("[]")
            self.anchors.append(self.href)
            if self.row is not None:
                self.row["anchors"].append(self.href)
            self.href = None

    def selected(self, accepts):
        return [link for link in self.anchors if accepts(link["url"])]


def web(n, loc):
    return Page(edition(f"{n}.html", loc))


def linked_rows(node):
    """Require both cell-level and row-level correspondence with each quoted instruction."""
    rows = {}
    for row in node.iter(H+"tr"):
        links = list(row.iter(L+"InternalLink"))
        if not links:
            continue
        cells = row.findall(H+"td")
        check(len(cells) == 2, "Expected pairs of index cells")
        name, reference = map(text, cells)
        check(name not in rows, "Repeated index entry "+name)
        check(links == [a for c in cells for a in c.iter(L+"InternalLink")], "Link outside cell")
        rows[name] = dict(entry=name, wording=reference,
                          links=[(a.get("Ref"), text(a)) for a in links])
    check(sum(len(r["links"]) for r in rows.values()) == len(list(node.iter(L+"InternalLink"))),
          "Other internal links")
    return rows


def empty_anchors(page, entries):
    rows = {}
    for row in page.rows:
        links = [l["label"] for l in row["anchors"] if l["url"] == ""]
        if not links:
            continue
        a,b = row["cells"]
        check(a in entries and a not in rows, "Bad HTML row "+a)
        check(b == entries[a]["wording"] and links == [x for _,x in entries[a]["links"]],
              "Unexpected HTML words "+a)
        rows[a] = row["id"]
    check(set(rows) == set(entries) and len(page.selected(lambda u: u == "")) ==
          sum(len(entry["links"]) for entry in entries.values()), "Other or missing empty hrefs")
    return rows


def numbered(labels):
    """For these two insertions only. A subsection inherits the immediately preceding section."""
    last = None
    for _, label in labels:
        if label == "Part 14A":
            key, last = "part-14A", None
        elif re.fullmatch(r"\d{4}[A-Z]{0,2}", label):
            key = last = "section-" + label
        elif re.fullmatch(r"\(\d+\)", label) and last is not None:
            key = last + "-" + label[1:-1]
            last = None
        else:
            raise ValueError("Unscoped or unexpected index reference "+label)
        yield key


def derive(node, parents):
    """Read the containing section from the original amendment structure, without the label."""
    if node.tag == L+"Part":
        return "part-" + text(node.find(L+"Number")).removeprefix("Part ")
    if node.tag == L+"P1":
        return "section-" + text(node.find(L+"Pnumber"))
    check(node.tag == L+"P2", "Reference at unsupported depth")
    owner = next(s for s in leaders(node, parents) if s.tag == L+"P1")
    return derive(owner, parents) + "-" + text(node.find(L+"Pnumber"))


def put_back(node, parents, inserted, editions, expected):
    prefix = "http://www.legislation.gov.uk/id/" + CTA + "/"
    key = derive(node, parents)
    check(key == expected, "Disagreement between structure and number "+key)
    origins = [t.get("id") for t in leaders(node, parents) if t.tag == L+"P1"]
    check(origins and origins[-1] == inserted, "Wrong parent of the quotation")
    for _, index, ancestry in editions:
        check(node.get("id") not in index, "Original id still visible in the revised Act")
        check(len(index.get(key, ())) == 1, "Expected one equivalent number in the host")
        item = index[key][0]
        check(item.tag == node.tag and derive(item, ancestry) == key, "Receiving provision changed")
        check(item.get("IdURI") == prefix + key.replace("-", "/"), "Other provision identity")
        check(not any(t.tag in SKIP for t in leaders(item, ancestry)), "Editorial or quoted target")
    return key


def lookup(root):
    mapping = defaultdict(list)
    for z in root.iter():
        if z.get("id"):
            mapping[z.get("id")].append(z)
    return root, mapping, {c:t for t in root.iter() for c in t}


def quotations(page, entries):
    found = {}
    for row in page.rows:
        if not row["anchors"] or not row["cells"]:
            continue
        name = row["cells"][0].removeprefix("“")
        if name not in entries:
            continue
        check(name not in found and len(row["cells"]) == 2, "Check the quoted row "+name)
        check(row["cells"][1].rstrip("”;.") == entries[name]["wording"], "Check original index text")
        refs = []
        for link in row["anchors"]:
            url = link["url"]
            check(url.startswith("#"), "Unexpected original href "+url)
            refs.append((url[1:], link["label"].rstrip("”;.")))
        check(refs == entries[name]["links"], "Different destination in original index")
        found[name] = row["id"]
    check(set(found) == set(entries), "Original HTML table incomplete")
    return found


def index_study(archived):
    old = unique(archived, "schedule-4")
    fa, refs, family = lookup(official("6.xml", FA+"/enacted"))
    new = official("5.xml", locator(CTA, DATES[-1]))
    editions = [lookup(archived), lookup(new)]
    entries = linked_rows(old)
    check(entries == linked_rows(unique(new, "schedule-4")), "Later whole Act has a different index sample")
    xmls = [official("7.xml", locator(CTA, DAY, "schedule/4"))] + [
        act("index/evidence", key+".xml", locator(CTA, d, "schedule/4")+"/data.xml")
        for key,d in zip(("prior","assent","index"), DATES[1:], strict=True)]
    pages = {}
    for k,(d,root) in enumerate(zip(DATES, xmls, strict=True), 1):
        check(entries == linked_rows(unique(root, "schedule-4")), "Different linked rows "+d)
        pages[d] = empty_anchors(web(k,locator(CTA,d,"schedule/4")), entries)

    anchors = Counter()
    published = {}
    for number, (pin, node, key) in enumerate(zip(
            ORIGINS, ("schedule-1-paragraph-9", "schedule-2-paragraph-1"), (13,8), strict=True), 1):
        page = web(key, FA+f"/schedule/{number}/enacted")
        added = linked_rows(unique(fa, pin))
        amendment_rows = quotations(page, added)
        for name, row in added.items():
            check(name not in published and entries.get(name) == row, "Missing or changed entry "+name)
            readings = []
            for (ref,label), expected in zip(row["links"], numbered(row["links"]), strict=True):
                check(len(refs[ref]) == 1, "Missing or ambiguous donor id")
                target = refs[ref][0]
                resolved = put_back(target, family, node, editions, expected)
                kind = target.tag[len(L):]
                count = page.ids[ref]
                check(count in (0,1), "Repeated HTML anchor")
                anchors[kind, count] += 1
                readings.append(dict(label=label, code=ref, target=resolved, original_anchor=bool(count)))
            published[name] = dict(entry=name, wording=row["wording"], inserted_by=pin,
                                   original=amendment_rows[name], revised={d:r[name] for d,r in pages.items()},
                                   references=readings)
    check(entries.keys() == published.keys(), "Other amendments in the sample")
    rows = [published[k] for k in entries]
    tokens = [j for r in rows for j in r["references"]]
    return dict(rows=rows, dates=DATES, links=len(tokens), codes=len({t["code"] for t in tokens}),
                targets=len({t["target"] for t in tokens}),
                before={t:{"present":anchors[t,1], "absent":anchors[t,0]} for t,_ in list(anchors)},
                empty_hrefs={d:len(tokens) for d in DATES})


def block(node, parents):
    return next((p for p in leaders(node, parents) if p.tag == L+"BlockAmendment"), None)


def foreign_tests(entries, sample, keep):
    rows = [r for r in entries if r["local"] == 0 and r["outside"] == 1 and not r["uri"]]
    catalog = {r["id"]:r for r in sample}
    observations = []
    for host in sorted({r["candidates"] for r in rows}):
        root = keep[host] if host in keep else archive(catalog[host])
        _, ids, parents = lookup(root)
        quotations = defaultdict(list)
        for link in root.iter(L+"InternalLink"):
            inside = block(link, parents)
            if inside is None:
                continue
            ancestry = list(leaders(link, parents))
            unit = next((n for n in ancestry[:ancestry.index(inside)] if n.tag == L+"P1"), None)
            no = text(unit.find(L+"Pnumber")) if unit is not None and unit.find(L+"Pnumber") is not None else ""
            run = next((text(n) for n in ancestry if n.tag == L+"Text"), "")
            if run:
                quotations[link.get("Ref"), text(link), digest(run.encode())].append((inside, no))
        for item in (x for x in rows if x["candidates"] == host):
            matches = ids[item["ref"]]
            check(len(matches) == 1, "Unique document but repeated id, inspect manually")
            node = matches[0]
            mark = node.find(L+"Pnumber")
            no = text(mark) if mark is not None else ""
            label = re.sub(r"^\(([^()]+)\)$", r"\1", item["label"])
            leaf = bool(no and label == no)
            found = quotations[item["ref"], item["label"], item["sentence_sha256"]]
            here = block(node, parents)
            common = [num for quote, num in found if quote is here]
            owner = [quote for quote,num in found if num and num == item["number"]]
            observations.append(dict(source=item["instrument"], ordinal=item["ordinal"], unit=item["unit"],
                                     ref=item["ref"], label=item["label"], host=host, candidate_number=no,
                                     agrees=leaf, quotations=len(found),
                                     same_block=len(common), same_number=len(owner),
                                     both=sum(quote is here for quote in owner)))
    tests = {}
    for key in ("quotations", "same_block", "same_number", "both"):
        counts = Counter((v["agrees"],min(2,v[key])) for v in observations)
        tests[key] = {outcome:[counts[ok,n] for n in (0,1,2)] for outcome,ok in
                      (("matched",True),("other",False))}
    return dict(count=len(rows), same_label=sum(v["agrees"] for v in observations),
                tests=tests, readings=observations)


def compare_sections(a, b):
    def clauses(node):
        return [(n.tag[len(L):], text(n)) for n in node.iter()
                if n.tag in {L+"Text",L+"Pnumber"}]
    check(clauses(a) == clauses(b), "The ordered clauses or labels no longer match")


def panel_pair(keep, evaluated):
    act23 = official("14.xml", locator(FS23,"enacted","section/46"))
    pages = [web(key, locator(FS23,d,"section/46")) for key,d in
             zip((15,16,24),("enacted",DAY,DATES[-1]),strict=True)]
    for page in pages:
        check([a["url"] for a in page.anchors if a["label"]=="(1)"] == ["#p00168"] * 2,
              "Changed panel destinations")
    result, exclusions = [], []
    for key,no,code,scope,offset in (("1MA","2","p00168","1N to 1QA or 138IA",17),
                                    ("2LA","7","p00169","2M, 2MA or 138JA",18)):
        unit = "section-" + key
        host = unique(keep[FS],unit)
        date_key = "fca.xml" if key=="1MA" else "pra.xml"
        revision = act(panel_rules.FOLDER,date_key,locator(FS,DATES[-1],"section/"+key)+"/data.xml")
        compare_sections(host, unique(revision,unit))
        for root in (keep[FS23],act23):
            frame = unique(root,"section-46-"+no)
            quote, = frame.iter(L+"P1")
            compare_sections(quote,host)
            link, = quote.iter(L+"InternalLink")
            check(link.get("Ref") == "p00168" and text(link) == "(1)", "Panel exception")
            first = unique(root,code)
            check(first in list(quote.iter(L+"P2")) and text(first.find(L+"Pnumber")) == "1",
                  "Wrong subsection")
        head, = unique(host,unit+"-1").iter(L+"Text")
        exception, = unique(host,unit+"-2").iter(L+"Text")
        check(text(head).endswith("sections "+scope+".") and "disqualified" in text(head),
              "Panel list")
        exclusions.append(text(exception))
        for page in pages:
            check(page.ids[code] == 1, "Missing panel anchor")
            at_heading = words("".join(page.visible[page.positions[code]:]))
            check(text(head) in at_heading[:len(text(head))+12], "Different list under the id")
        for n,date in ((offset, DAY), (offset+2, DATES[-1])):
            page = web(n, locator(FS,date,"section/"+key))
            check(words("".join(page.visible)).count(text(exception)) == 1 and
                  not any("(1)" in x["label"] and not x["url"].startswith("/id/") for x in page.anchors),
                  "Exception missing or potentially linked")
        entry, = (x for x in evaluated if x["source"]==FS and x["unit"]==unit)
        check(entry["ref"]=="p00168" and entry["host"] == FS23 and entry["agrees"] and
              entry["quotations"] == 2 and entry["same_number"] == entry["same_block"] == 1 and
              entry["both"] == int(code=="p00168"), "Recheck the near match")
        result.append(dict(section=key, inserted=no, panels=scope, first=code, link=entry["ref"],
                           link_ordinal=entry["ordinal"], agrees=bool(entry["both"])))
    check(len(set(exclusions))==1, "Exceptions differ")
    return dict(entries=result, same_exception=digest(exclusions[0].encode()),
                received_plain=[DAY,DATES[-1]], enacted_links=["enacted",DAY,DATES[-1]])


def redirected(key, loc, effective, fragment):
    m = manifest(E)[key]
    start, end = PUBLISHER+loc, PUBLISHER+effective+"#"+fragment
    check(m["url"] == start and m["effective"] == end and m["http"] == 200 and
          [(t["http"],t["url"]) for t in m["chain"]] == [(303,start),(200,end)], "Redirect "+start)
    raw = gzip.decompress((BASE/E/(key+".gz")).read_bytes())
    check(digest(raw) == m["sha256"] and Page(raw).ids[fragment] == 1, "Missing target "+fragment)
    return m["effective"]


def addresses(keep, entries):
    b = official("9.xml", DM+"/enacted")
    section = unique(keep[EA],"section-126")
    quote = unique(unique(b,"schedule-13-paragraph-1"),"p30658")
    compare_sections(section, quote)
    suffixes = ["7","6","6-a","7-a","7-c"]
    selected = ["section-332-"+t for t in suffixes]
    for x,key,name,date,path in ((section,10,EA,DAY,"section/126"),
                                (quote,11,DM,"enacted","schedule/13/paragraph/1")):
        links = [u for u in x.iter(L+"InternalLink") if u.get("Ref","").startswith("section-332-")]
        check([u.get("Ref") for u in links] == selected, "Unexpected 332 references")
        page = web(key, locator(name,date,path))
        check([(l["url"],l["label"]) for l in page.selected(lambda u:"/section/332/" in u)] ==
              [("/"+locator(name,date,"section/332/"+p.replace("-", "/")),text(link))
               for p,link in zip(suffixes,links,strict=True)], "Links in service text")
    for n in suffixes:
        unique(section,"section-126-"+n)
        unique(b,"section-332-"+n)
    address = unique(section, "section-126-6-b")
    chosen, = address.iter(L+"InternalLink")
    check(text(chosen) == "subsection (7)" and chosen.get("Ref")=="section-332-7",
          "Check the address fallback")
    check("an unincorporated body or association" in text(unique(section,"section-126-7-c")) and
          "a firm that is not a body corporate or a partnership" in text(unique(b,"section-332-7-c")),
          "Address classes")
    other = text(unique(keep[SA],"section-332-7"))
    check("criminal behaviour order" in other and "under the age of 18" in other,
          "Different matter in Sentencing Act")
    case, = (r for r in entries if r["anchor"]=="section-126-6-b" and r["instrument"]==EA)
    check(case["candidates"] == SA and case["local"]==0 and case["ref"]=="section-332-7",
          "Changed silent collision")
    remote = redirected("21.html",locator(DM,"enacted","section/332/7"),
                        locator(DM,"enacted","section/332"),"section-332-7")
    local = redirected("23.html",locator(EA,DAY,"section/126/7"),locator(EA,DAY,"section/126"),"section-126-7")
    missing = manifest(E)["22.html"]
    check(missing["url"] == missing["effective"] == PUBLISHER+locator(EA,DAY,"section/332/7") and
          missing["http"]==404 and len(missing["chain"])==1, "Review 404")
    sentencing = web(12,locator(SA,DAY,"section/332"))
    check(sentencing.ids["section-332-7"]==1, "No Sentencing Act fragment")
    return dict(references=selected, ordinal=case["ordinal"], unrelated=SA, original_link_target=remote,
                alternate=local, received=missing["url"], checked=missing["observed"], http=404)


def focal_links():
    result = {}
    for n,k in enumerate(("1179FI","1179FR","1179DP","1179EA"),25):
        loc = locator(CTA,DAY,"section/"+k)
        page = web(n,loc)
        pin = "section-"+k+("-1" if k == "1179EA" else "")
        check(page.ids[pin] == 1, "Unverified focal link "+k)
        result[k] = PUBLISHER+loc+"#"+pin
    return result


def print_check(enable, panels, keep):
    from observed import pdf_compare
    def same_passages(page):
        compact = re.sub(r"\s+","",page)
        passages = []
        for rec in panels["entries"]:
            section = unique(keep[FS],"section-"+rec["section"])
            ns = list(section.iter(L+"P2"))[:2]
            probe = "".join("("+str(i)+")"+text(n.find(".//"+L+"Text")) for i,n in enumerate(ns,1))
            token = re.sub(r"\s+","",probe)
            check(compact.count(token)==1, "List or exception missing in print")
            passages.append((compact.index(token), digest(token.encode())))
        check(passages[0][0]<passages[1][0], "Unexpected panels order")
        return [d for _,d in passages]

    def address_lines(page):
        # The rest of the text layer has font encoding faults. See the visual readings.
        compact = re.sub(r"\s+","",page)
        at = ["(b)inanyothercase,theaddressdeterminedinaccordancewithsubsection(7).(7)",
              "inthecaseofanunincorporatedbodyorassociation,",
              "anyaddressatwhichtheCMA,OFCOMortheSecretaryofStatebelieves,"]
        check(all(compact.count(q)==1 for q in at), "Check the address reading")
        return [digest(q.encode()) for q in at]

    path = HERE/"print.json"
    data = {}
    for name,location,n,fn in (("panels", FS23+"/pdfs/ukpga_20230029_en.pdf",74,same_passages),
                               ("address",DM+"/pdfs/ukpga_20240013_en.pdf",336,address_lines)):
        raw = source("identifiers/print",name+".pdf",location)
        if enable:
            data[name] = pdf_compare(raw,[n],fn)
        else:
            data[name] = json.loads(path.read_bytes())[name]
            check(data[name]["sha256"] == digest(raw) and data[name]["pages"] == [n], "Changed PDF")
    if enable:
        data["subordinate"] = panel_rules.check_prints()
    else:
        data["subordinate"] = json.loads(path.read_bytes())["subordinate"]
        for key,item in data["subordinate"].items():
            raw = source(panel_rules.FOLDER,key+".pdf")
            check(item["sha256"] == digest(raw), "Changed instrument "+key)
    return data


def run(save=False, pdf=False):
    check(not save or pdf, "Use --pdf with --record to repeat both PDF projections")
    census_result, keep, entries = census()
    pairs = panel_pair(keep,census_result["unique_tests"]["readings"])
    listings = table(entries)
    prints = serial(print_check(pdf, pairs, keep))
    report = dict(census=census_result, panels=pairs, service=addresses(keep,entries),
                  exclusions=panel_rules.scope(),
                  index=index_study(keep[CTA]), article_links=focal_links(),
                  manifests={n:digest((BASE/n/"manifest.json").read_bytes()) for n in
                             (E, "index/evidence", "identifiers/print", panel_rules.FOLDER)},
                  table_sha256=digest(listings), print_sha256=digest(prints))
    print_record = HERE/"print.json"
    if save:
        REPORT.write_bytes(serial(report))
        print_record.write_bytes(prints)
        ROWS.write_bytes(gzip.compress(listings,mtime=0))
    check(serial(report)==REPORT.read_bytes() and prints==print_record.read_bytes(), "Study changed")
    check(gzip.decompress(ROWS.read_bytes())==listings, "Changed link list")
    print(f"{len(entries):,} links in {census_result['frame']} instruments, "
          f"{len(report['index']['rows'])} index rows, two panel rules, one service comparison")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record",action="store_true")
    parser.add_argument("--pdf",action="store_true")
    opts = parser.parse_args()
    run(opts.record,opts.pdf)
