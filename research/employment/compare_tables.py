"""Matched comparisons. One observation is a printed combination, never a person."""

from collections import Counter, defaultdict
from copy import deepcopy
from itertools import combinations, product
import json

from workbook import BANDS, HERE, decisions, digest, example, read_sheets, require

BINARY = ("No", "Yes")
INTRO = (
    "You work for your client",
    "you are an independent worker acting on your clients behalf",
    "you work for your own business",
    "this would not happen",
)
CONTEXTS = tuple("".join(parts) for parts in product("MH", "MH", "LM", "LMH"))
OPERATIONS = ((0, 0), (0, 1), (1, 0), (1, 1))
FACTS = tuple(product(range(2), range(2), range(4)))
AXES = ("personal service", "control", "financial risk", "involvement", "contract")
# Test directions for a sensitivity check, not a scale of legal merit.
ORDERS = ("MH", "MH", "ML", "LMH", "HML")
WITNESSES = ("HHMM", "MHMM")


def pair_from_answers(tables, contracts, matrix):
    fixture = json.loads((HERE / "example.json").read_text(encoding="utf-8"))
    alternative = deepcopy(fixture)
    alternative["Personal_Service"]["paid_helper"] = "Yes"
    require(fixture["Personal_Service"]["paid_helper"] == "No", "Changed initial answer")
    result = [example(tables, contracts, matrix, f) for f in (fixture, alternative)]
    require([x["final_route"] for x in result] == [41, 56], "Example no longer fits")
    return result


def helper_pairs(table):
    labels, routes = table
    pos = labels.index("paid_helper")
    groups = defaultdict(dict)
    for r in routes:
        answer = r.selected[pos]
        if answer is not None:
            groups[r.selected[:pos] + r.selected[pos+1:]][answer] = r
    result = []
    for pair in groups.values():
        require(set(pair) == set(BINARY), "Unpaired helper answer")
        a, b = (pair[key] for key in BINARY)
        result.append({"no": a.number, "yes": b.number,
                       "bands": [BANDS[x.result.capitalize()] for x in (a, b)]})
    return result


def comparisons(matrix):
    """Use each unordered adjacent pair once. Keep the actual direction and route numbers."""
    edges, changes = {}, []
    for i, (axis, order) in enumerate(zip(AXES, ORDERS, strict=True)):
        counts = Counter()
        for key, (number, before) in matrix.items():
            level = order.index(key[i])
            if level + 1 == len(order):
                continue
            changed = key[:i] + order[level + 1] + key[i+1:]
            other, after = matrix[changed]
            counts[before + after] += 1
            if before != after:
                changes.append({"axis": axis, "from": number, "to": other, "results": before + after})
        edges[axis] = dict(sorted(counts.items()))
    return {"directions": dict(zip(AXES, ORDERS, strict=True)),
            "adjacent_pairs": sum(sum(counts.values()) for counts in edges.values()),
            "counts": edges, "changes": changes}


def involvement_table(table):
    """For this sheet only, complete unanswered fields in every possible way."""
    labels, routes = table
    require(labels == ("corporate_benefits", "management_responsibilities", "introduce_worker"),
            "Involvement field order")
    filled = {}
    for b, m, intro in FACTS:
        facts = (BINARY[b], BINARY[m], INTRO[intro])
        matches = [r for r in routes if all(selection in (None, value)
                   for selection, value in zip(r.selected, facts, strict=True))]
        require(len(matches) == 1, "Missing or ambiguous involvement route")
        r = matches[0]
        filled[b, m, intro] = (r.number, BANDS[r.result])
    require({n for n, _ in filled.values()} == set(range(1, 7)), "Unrepresented involvement route")
    return filled


def contexts(matrix):
    # Keys omit involvement. Put it back in fourth position to look up a result.
    return {k: {band: matrix[k[:3] + band + k[3:]] for band in "HML"} for k in CONTEXTS}


def separates(rows, chosen):
    patterns = {tuple(rows[k][band][1] for k in chosen) for band in "HML"}
    return len(patterns) == 3


def witnesses(rows):
    require(not any(separates(rows, [k]) for k in CONTEXTS), "One context suffices")
    pairs = [list(ks) for ks in combinations(CONTEXTS, 2) if separates(rows, ks)]
    require(separates(rows, WITNESSES), "The two rows no longer separate all bands")
    independent = [pair for pair in pairs if not set(pair).intersection(WITNESSES)]
    return {"tested_pairs": len(list(combinations(CONTEXTS, 2))), "separating": pairs,
            "without_example_rows": independent}


def corrected(profiles, facts, op):
    b, m, intro = facts
    clear_b, clear_m = op
    return profiles[0 if clear_b else b, 0 if clear_m else m, intro][1]


def equivalence(profiles, rows, chosen, budget):
    """Group full records by every reply a reviewer could request."""
    operations = [op for op in OPERATIONS if sum(op) <= budget]
    classes = defaultdict(list)
    for facts in FACTS:
        key = tuple(rows[k][corrected(profiles, facts, op)][1]
                    for k in chosen for op in operations)
        classes[key].append(facts)
    return sorted(tuple(group) for group in classes.values())


def profile_key(r):
    return "".join(map(str, r))


def correction_checks(profiles, rows, reduced):
    groups = []
    for limit in range(3):
        complete = equivalence(profiles, rows, CONTEXTS, limit)
        for subset in (WITNESSES, reduced, tuple(k for k in CONTEXTS if k not in WITNESSES)):
            require(equivalence(profiles, rows, subset, limit) == complete,
                    "Removing contexts affects distinguishability")
        groups.append(complete)
    # Obtain codes from the order in which new reply patterns occur, independently
    # of the Lean arithmetic. Introduction variants are collapsed only here.
    reps = {}
    for b, m, i in FACTS:
        intro_band = profiles[0, 0, i][1]
        require(intro_band in "ML", "Unexpected introduction band")
        reps.setdefault((b, m, int(intro_band == "M")), (b, m, i))
    require(len(reps) == 8, "Incomplete profile domain")
    lines = []
    indices = [{} for _ in groups]
    for bits, facts in sorted(reps.items()):
        codes = []
        for families, ix in zip(groups, indices, strict=True):
            group, = (g for g in families if facts in g)
            codes.append(str(ix.setdefault(group, len(ix))))
        for op in OPERATIONS:
            band = corrected(profiles, facts, op)
            replies = [rows[k][band][1] for k in WITNESSES]
            require(set(replies) <= {"E", "U"}, "Third result in the printed pair")
            decisions = "".join("1" if out == "E" else "0" for out in replies)
            allowed = "".join(value if sum(op) <= i else "-" for i, value in enumerate(codes))
            lines.append(",".join([profile_key(bits), profile_key(op), band, decisions, allowed]))
    transcript = "".join(line + "\n" for line in lines)
    result = {
        "complete_records": len(FACTS), "context_replies": len(FACTS) * len(OPERATIONS) * len(rows),
        "classes": [len(families) for families in groups],
        "partitions": [[[profile_key(f) for f in g] for g in families] for families in groups],
        "lean_rows": len(lines), "transcript_sha256": digest(transcript.encode()),
    }
    return result, transcript


def analyse(sheets=None):
    tables, contract, matrix = decisions(read_sheets() if sheets is None else sheets)
    cases = pair_from_answers(tables, contract, matrix)
    profiles = involvement_table(tables["Worker_Involvement"])
    rows = contexts(matrix)
    pattern_counts = Counter("".join(rating[1] for rating in row.values()) for row in rows.values())
    pairs = witnesses(rows)
    require(pairs["without_example_rows"], "Recheck the sensitivity analysis")
    info, transcript = correction_checks(profiles, rows, pairs["without_example_rows"][0])
    return {
        "keys": {
            "outcomes": {"E": "IR35/employed", "U": "Unable to Determine", "S": "Self-employed"},
            "rating_order": list(AXES), "context_order": [*AXES[:3], AXES[4]],
            "bands": {"H": "High", "M": "Medium", "L": "Low"},
            "profiles": "Benefits and management use 0 for No and 1 for Yes. The last digit is the index in introductions, starting at zero.",
            "introductions": list(INTRO),
        },
        "questions": {name: len(rs) for name, (_, rs) in tables.items()},
        "contract_summary_columns": len(contract),
        "reconciled_final_columns": len(matrix),
        "outcome_counts": dict(sorted(Counter(out for _, out in matrix.values()).items())),
        "helper_routes": helper_pairs(tables["Personal_Service"]),
        "worked_pair": cases, "ratings": comparisons(matrix),
        "involvement": {"profiles": {profile_key(k): list(v) for k, v in profiles.items()},
                        "contexts": {key: {b: list(r) for b, r in row.items()} for key, row in rows.items()},
                        "pattern_counts_HML": dict(sorted(pattern_counts.items())),
                        "worked_contexts": list(WITNESSES), **pairs},
        "corrections": info,
    }, transcript
