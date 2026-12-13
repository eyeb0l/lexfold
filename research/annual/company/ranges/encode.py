"""Bind each Lean observation to its CLML edition, host and members."""
from __future__ import annotations

from urllib.parse import urlsplit

from sources import require


def encode(rows, sections):
    hosts = sorted({(d["edition"], d["host"]) for d in rows})
    targets = sorted({(d["act"], d["section"]) for d in rows if d["object"] == "section"})
    definitions, values, trace = [], [], []
    table = []
    for d in rows:
        host = hosts.index((d["edition"], d["host"])) + 1
        section = targets.index((d["act"], d["section"])) + 1 if d["object"] == "section" else 0
        kind = {"to": "span", "and": "pair", "one": "one"}[d["join"]]
        code = f'⟨{host}, {d["position"]}, {d["first"]}, {d["last"]}, .{kind}, {section}⟩'
        mark = d["edition"].removesuffix("/enacted") + " " + d["source"]
        if mark in ("ukpga/2025/26 section-62-1", "ukpga/2025/26 section-105-1"):
            name = "s" + d["source"].split("-")[1]
            definitions.append(f'def {name} : Direction := {code}  -- {mark}')
            code = name
        values.append(f'  {code},  -- {mark}')
        # Recover the labels from recorded XML addresses, without using a connector.
        members = [int(v.split("-")[-1]) for v in d["members"]]
        trace.append(f'{host} {d["position"]} {section} ' + " ".join(map(str, members)))
        table.append(dict(edition=d["edition"], source=d["source"], host=host, receiver=section, members=members))
    require(len(set(hosts)) == 126 and len(set(targets)) == 29 and len(definitions) == 2, "Encoding")
    values[-1] = values[-1].replace(",  --", "   --")
    source = "\n".join(definitions + ["", "def observations : List Direction := ["] + values + ["]", ""])
    origins = {(r["edition"], r["source"]): r for r in table}
    probes = []
    lines = []
    for s in sections:
        origin = origins[s["edition"], s["source"]]
        for m in s["members"]:
            pos = int(m["position"])
            for x in m["links"]:
                if x["role"] != "instruction":
                    continue
                path = urlsplit(x["href"]).path.strip("/")
                act, section = path.split("/section/")
                linked = targets.index((act, section)) + 1
                host, answer = origin["host"], origin["receiver"]
                require((linked == answer) == x["agrees"] and pos in origin["members"], "Probe")
                probes.append(dict(edition=s["edition"], index=x["index"], host=host,
                                   position=pos, linked=linked, assigned=answer))
                lines.append(f'  ⟨{host}, {pos}, {linked}, {answer}⟩,  -- {s["edition"]} #{x["index"]}')
                trace.append(f'M {host} {pos} {linked} {answer}')
    lines[-1] = lines[-1].replace(",  --", "   --")
    film = hosts.index(("ukpga/2025/8/enacted", "section-27")) + 1
    source += "\n".join(["", f"def s27host : Nat := {film}", "", "def probes : List Probe := ["] + lines + ["]", ""])
    return source, "\n".join(trace) + "\n", dict(hosts=hosts, receivers=targets, table=table, probes=probes)
