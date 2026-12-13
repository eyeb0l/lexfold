"""Replay only observed rel=next links, with the exact context and four-link limit."""
import gzip
from hashlib import sha256
from xml.etree import ElementTree as ET

from routes import xml, DATE

DC = "{http://purl.org/dc/elements/1.1/}"
LEG = "{http://www.legislation.gov.uk/namespaces/legislation}"


def check(ok, message):
    if not ok:
        raise ValueError(message)


def open_record(file, row):
    data = gzip.decompress((file / row["file"]).read_bytes())
    check(sha256(data).hexdigest() == row["sha256"], "Navigation recording changed")
    return ET.fromstring(data)


def next_step(root):
    links = root.findall(".//{*}link[@rel='next']")
    check(len(links) <= 1 and (not links or links[0].get("href")), "Multiple or empty next links")
    return links[0].get("href") if links else None


def walk(start, context, lookup, limit=4):
    seen, hops = {}, []
    address = start
    while True:
        if address in seen:
            return dict(stop="cycle", period=len(hops)-seen[address], path=hops, next=address)
        if address not in context:
            return dict(stop="outside", path=hops, next=address)
        if len(hops) > limit:
            return dict(stop="limit", path=hops, next=address)
        seen[address] = len(hops)
        hops.append(address)
        reply = lookup(address)
        if not reply:
            return dict(stop="unavailable", path=hops)
        if reply["identifier"] != address:
            return dict(stop="different address", path=hops, next=reply["identifier"])
        address = reply["next"]
        if not address:
            return dict(stop="no link", path=hops)


def allowed(root, focus, inside):
    # A territorial XML response can include other Versions. Use the actual P1
    # carrying the dated node in this response, not a prefix of its address.
    if inside:
        candidates = [n for n in root.iter(LEG+"P1")
                      if any(c.get("DocumentURI") == focus for c in n.iter())]
        check(len(candidates) == 1, "Shared node must identify one P1 context")
        root = candidates[0]
    return {node.get("DocumentURI") for node in root.iter() if node.get("DocumentURI")}


def attach(groups, receipts, additions):
    receipts = {**receipts, **additions}
    seen = set()

    def load(address):
        url = xml(address)
        folder, row = receipts[url]
        seen.add(url)
        if row["http"] != 200:
            return None
        root = open_record(folder, row)
        text = root.findtext(".//" + DC + "identifier")
        check(text and text.endswith("/" + DATE), "The navigation edition changed")
        return {"identifier": text, "next": next_step(root)}

    for group in groups:
        entries = group["routes"]
        inner = "p1" in entries
        key = "p1" if inner else "context-1"
        parent = open_record(*receipts[entries[key]["url"]])
        context = allowed(parent, group["address"], inner)
        check(group["address"] in context, "Entry absent from its context")
        group["navigation"] = walk(group["address"], context, load)
    check(set(additions) <= seen, "Unaccounted navigation requests")
