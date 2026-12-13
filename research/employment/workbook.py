"""Read HMRC's April 2025 tables as printed. Never evaluate a workbook."""

from dataclasses import dataclass
from hashlib import sha256
from itertools import product
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
BOOK = HERE / "evidence/tool-logic.ods"
BOOK_HASH = "effb7466fe8ac4b62ee42b8a4388f0f85bb3186cffc0953a9b38befc8c5196ae"
ODS_URL = ("https://assets.publishing.service.gov.uk/media/68120076eb665b24fe008558/"
           "Check_Employment_Status_For_Tax_tool_logic.ods")
TAB = "{urn:oasis:names:tc:opendocument:xmlns:table:1.0}"
TEXT = "{urn:oasis:names:tc:opendocument:xmlns:text:1.0}"
OFFICE = "{urn:oasis:names:tc:opendocument:xmlns:office:1.0}"
# Exact heading, extent of occupied rectangle, field count in reading order.
SHEETS = {
    "Personal_Service": (13, 16, 5),
    "Control_": (17, 195, 4),
    "Financial_Risk": (20, 91, 6),
    "Worker_Involvement": (10, 9, 3),
    "WC-_Restrictions": (6, 6, 2),
    "WC-_Rights": (8, 7, 3),
    "WC-_Series_of_Contracts": (10, 10, 4),
    "WC-_Working_Time": (4, 5, 1),
    "WC-Similar_Work": (4, 5, 1),
    "WC_Summary": (7, 145, 0),
    "Matrix_of_matrices": (14, 75, 5),
    "Summary_of_Routes": (7, 73, 0),
}
CONTRACT_GROUPS = tuple(name for name in SHEETS if name.startswith("WC-"))
MATRIX = "Matrix_of_matrices"
SUMMARY = "Summary_of_Routes"
FIELDS = ("Personal Service", "Control", "Financial Risk", "Worker Involvement", "Worker's Contract")
OUTCOMES = {"IR35/employed": "E", "Unable to Determine": "U", "Self-employed": "S"}
BANDS = {"High": "H", "Medium": "M", "Low": "L"}
# A rating with a suffix in the summary has the same band in the matrix.
SUMMARY_BANDS = {**BANDS, "Low - Emp": "L", "High - Emp": "H", "Low - SE": "L", "High - SE": "H"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def cell_text(cell):
    require(TAB + "formula" not in cell.attrib, "Unexpected formula")
    paragraphs = []
    for p in cell:
        require(p.tag == TEXT + "p", "Unexpected cell content")
        text = p.text or ""
        for run in p:
            require(run.tag == TEXT + "s", "Unexpected text run")
            text += " " + (run.tail or "")
        paragraphs.append(text)
    value = " ".join(" ".join(paragraphs).split())
    if value:
        kind = cell.get(OFFICE + "value-type")
        if kind == "float":
            require(cell.get(OFFICE + "value") == value, "Displayed and stored numbers differ")
        else:
            require(kind == "string", "Unexpected value type")
    return value


def rectangle(sheet, height, width):
    """Here populated rows and cells occur once. Repeats are empty padding only."""
    result = []
    padding = False
    for row in sheet.findall(TAB + "table-row"):
        values = []
        trailing = False
        for cell in row:
            require(cell.tag == TAB + "table-cell", "Unexpected row content")
            value = cell_text(cell)
            if value:
                require(not trailing and cell.get(TAB + "number-columns-repeated", "1") == "1",
                        "Interior gap or repeated data")
                values.append(value)
            else:
                trailing = True
        if values:
            require(not padding and row.get(TAB + "number-rows-repeated", "1") == "1",
                    "Interior gap or repeated row")
            require(len(values) == width, "Wrong row width")
            result.append(values)
        else:
            padding = True
    require(len(result) == height, "Wrong table height")
    return result


def read_sheets(path=BOOK):
    require(digest(path.read_bytes()) == BOOK_HASH, "Different ODS bytes")
    with ZipFile(path) as data:
        require(data.read("mimetype") == b"application/vnd.oasis.opendocument.spreadsheet",
                "Not an OpenDocument spreadsheet")
        root = ET.fromstring(data.read("content.xml"))
    sheets = list(root.iter(TAB + "table"))
    require([sheet.get(TAB + "name") for sheet in sheets] == list(SHEETS), "Sheet identity")
    return {name: rectangle(sheet, height, width)
            for sheet, (name, (height, width, _)) in zip(sheets, SHEETS.items(), strict=True)}


@dataclass(frozen=True)
class Route:
    number: int
    selected: tuple
    result: str


def check_header(row, offset, label):
    require(row[offset:] == [f"{label} {n}" for n in range(1, len(row) - offset + 1)],
            "Missing, reordered or duplicated route")


def selection_sheet(name, rows):
    """Selections are exact strings, with None when no answer is selected."""
    check_header(rows[0], 3, "Route")
    starts = [idx for idx, row in enumerate(rows[1:-1], 1) if row[1] != "no data"]
    require(len(starts) == SHEETS[name][2] and starts[0] == 1, f"{name} fields")
    groups = list(zip(starts, starts[1:] + [len(rows) - 1], strict=True))
    labels = tuple(rows[idx][1] for idx in starts)
    require(len(set(labels)) == len(labels), f"{name} duplicate label")
    if name == MATRIX:
        require(tuple(rows[idx][0] for idx in starts) == FIELDS, "Matrix field names")
    routes = []
    for col in range(3, len(rows[0])):
        selected = []
        for start, stop in groups:
            options = rows[start:stop]
            marks = {row[col] for row in options}
            require(marks <= {"Selected", "Not Selected"}, f"{name} unexplained marker")
            choices = [row[2] for row in options if row[col] == "Selected"]
            require(len(choices) <= 1, f"{name} multiple answers")
            selected.append(choices[0] if choices else None)
        routes.append(Route(col - 2, tuple(selected), rows[-1][col]))
    require(len({r.selected for r in routes}) == len(routes), f"{name} duplicate input")
    return labels, routes


def exact_route(table, answers):
    """Only a fully specified column can be an example. A blank is never No."""
    labels, routes = table
    require(set(labels) == set(answers), "Missing or extra field in example")
    values = tuple(answers[key] for key in labels)
    matches = [r for r in routes if r.selected == values]
    require(len(matches) == 1, f"No unique printed route for {answers}")
    return matches[0]


def contract_sheet(rows):
    check_header(rows[0], 1, "Output")
    require([row[0] for row in rows] == ["Question Group", "WC- Restrictions", "WC- Rights",
            "WC- Series of Contracts", "WC- Working Time", "WC- Similar Work", "Outcome"],
            "Contract summary field order")
    results = {}
    for col in range(1, len(rows[0])):
        key = tuple(row[col] for row in rows[1:6])
        result = rows[-1][col].capitalize()
        require(result in BANDS and key not in results, "Invalid or duplicate contract summary")
        results[key] = (col, BANDS[result])
    require(set(results) == set(product("123", "1234", "123", "12", "12")),
            "Incomplete contract summary")
    return results


def matching_tables(sheets):
    """Compare the explicit selection matrix with the separately printed summary."""
    _, matrix = selection_sheet(MATRIX, sheets[MATRIX])
    summary = sheets[SUMMARY]
    check_header(summary[0], 1, "Route")
    require([row[0] for row in summary] == ["Section", "Personal Service", "Control",
            "Financial Risk", "Part & Parcel", "Business on own account", "Agreed position"],
            "Summary field order")
    indexed = {}
    for r in matrix:
        require(all(value in BANDS for value in r.selected), "Missing or invalid matrix band")
        key = "".join(BANDS[value] for value in r.selected)
        values = [row[r.number] for row in summary[1:6]]
        require(all(value in SUMMARY_BANDS for value in values), "Invalid summary band")
        require(key == "".join(SUMMARY_BANDS[value] for value in values),
                f"Ratings disagree at route {r.number}")
        require(r.result in OUTCOMES and r.result == summary[-1][r.number],
                f"Results disagree at route {r.number}")
        indexed[key] = (r.number, OUTCOMES[r.result])
    require(set(indexed) == {"".join(k) for k in product("MH", "MH", "LM", "LMH", "LMH")},
            "Final rating coverage")
    return indexed


def example(tables, contracts, matrix, fixture):
    """Reproduce a pair from explicit choices in each of nine question sheets."""
    require(tuple(fixture) == tuple(name for name in tables if name != MATRIX), "Example sheets")
    routes = {name: exact_route(tables[name], answers) for name, answers in fixture.items()}
    contract = tuple(routes[name].result for name in CONTRACT_GROUPS)
    col, business = contracts[contract]
    ratings = [r.result.capitalize() for r in list(routes.values())[:4]]
    require(all(b in BANDS for b in ratings), "Earlier exit or unrecognised rating")
    key = "".join(BANDS[b] for b in ratings) + business
    number, outcome = matrix[key]
    return {"question_routes": {name: r.number for name, r in routes.items()},
            "contract_inputs": list(contract), "contract_output": col, "ratings": key,
            "final_route": number, "outcome": outcome}


def decisions(sheets):
    matrix = matching_tables(sheets)
    tables = {name: selection_sheet(name, rows) for name, rows in sheets.items()
              if SHEETS[name][2] and name != MATRIX}
    contracts = contract_sheet(sheets["WC_Summary"])
    return tables, contracts, matrix
