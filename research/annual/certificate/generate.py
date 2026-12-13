"""Translate the event projection into a single Lean source file."""
from collections import Counter
from projection import HERE, readings, require


def token(value):
    """Injective for XML text, which cannot start with the NUL character."""
    return "0x" + value.encode().hex() if value else "0"


def row_text(doc, row):
    link, dest = row.link, row.target
    return (f"⟨{doc},{link.opening},{link.closing},{dest.opening},{dest.closing},"
            f"{token(row.ref)},{token(dest.id)},{token(row.label.lower())},"
            f"{str(row.quoted).lower()},{str(row.region == 'Schedules').lower()}⟩")


def expected(counts):
    fields = ("nonempty", "links", "schedules", "quoted", "pairs", "split", "selves", "outside",
              "quotedPairs", "quotedSplit", "quotedSelves", "quotedOutside")
    return "⟨" + ",".join(str(counts[f]) for f in fields) + ",true⟩"


def blocks(documents, width):
    """Emit leaf batches and proposed end states, all subject to kernel checking."""
    require(width > 0, "invalid width")
    counts = Counter()
    for doc, (rows, details) in enumerate(documents.values(), start=1):
        limit = details["ticks"]
        yield (f".document {doc} {limit}", f"⟨{doc},{limit},0,0,0,{expected(counts)}⟩")
        if rows:
            counts["nonempty"] += 1
        lines = []
        for row, pair, self_link in readings(rows):
            counts["links"] += 1
            counts["schedules"] += row.region == "Schedules"
            counts["quoted"] += row.quoted
            for name, success in (("pairs", pair is not None), ("split", pair is False),
                                  ("selves", self_link is not None), ("outside", self_link is False)):
                if success:
                    counts[name] += 1
                    if row.quoted:
                        counts["quoted" + name.title()] += 1
            lines.append(row_text(doc, row))
            if len(lines) == width or row is rows[-1]:
                state = (f"⟨{doc},{limit},{row.link.closing},{row.target.opening},"
                         f"{row.target.closing},{expected(counts)}⟩")
                yield ".chunk [\n" + ",\n".join(lines) + "]", state
                lines = []


def body(documents, width=64):
    out = ["open Lexfold.Certificate", "namespace Lexfold.Annual",
           "set_option maxRecDepth 4096", "set_option maxHeartbeats 600000"]
    nodes = []
    for n, (data, state) in enumerate(blocks(documents, width)):
        first = "start" if n == 0 else f"s{n-1}"
        out.extend([f"def d{n} : Batch := {data}", f"def s{n} : State := {state}",
                    f"theorem h{n} : scan d{n} {first} = s{n} := by rfl"])
        nodes.append((n, first, f"s{n}"))
    require(nodes, "empty frame")
    size = len(nodes)
    while len(nodes) > 1:
        next_nodes = []
        for i in range(0, len(nodes) - 1, 2):
            (a, x, y), (b, z, w) = nodes[i:i+2]
            require(y == z, "chunk continuity")
            out.extend([f"def d{size} : Batch := .join d{a} d{b}",
                        f"theorem h{size} : scan d{size} {x} = {w} := stitch h{a} h{b}"])
            next_nodes.append((size, x, w))
            size += 1
        if len(nodes) % 2:
            next_nodes.append(nodes[-1])
        nodes = next_nodes
    last, _, result = nodes[0]
    out.extend([f"def captures := d{last}",
                f"theorem checked : scan captures start = {result} := h{last}",
                "end Lexfold.Annual", ""])
    return "\n".join(out)


def standalone(documents):
    check = (HERE / "Check.lean").read_text(encoding="utf-8")
    tree = (HERE / "Tree.lean").read_text(encoding="utf-8").removeprefix("import Check\n")
    claim = (HERE / "Claim.lean").read_text(encoding="utf-8")
    return "\n".join([check, tree, body(documents), claim]).encode()
