#!/usr/bin/env python3
"""
Pull income, spending and reserves out of Nebraska city/village budget forms.

Each filing's page 2 lists income by source for three years. Pages 3 to 5 list
spending by purpose and type, one page per year. Figures are placed by where
they sit on the page, then tested against the form's own totals.

Words come from the PDF's text when it has any, otherwise from Apple's
on-device text recognition (see read_scans.sh). Figures that could not be read
that way were entered by Claude from the page images.
"""

import csv
import re
import subprocess
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Optional

# line number -> (name, pattern that finds its label)
RECEIPTS = {
    1: ("Net cash balance", r"^net cash bal"),
    2: ("Investments", r"^investments"),
    3: ("County treasurer's balance", r"^county treasurer.{0,3} bal"),
    4: ("Beginning balance, separate utility budgets",
        r"beginning balance prop"),
    5: ("Subtotal of beginning balances", r"subtotal of beg"),
    6: ("Property tax", r"personal and real property taxes"),
    7: ("Federal receipts", r"federal rec"),
    8: ("State: motor vehicle pro-rate", r"motor vehicle pro"),
    9: ("(blank line on form)", r"^$"),
    10: ("State: highway allocation", r"highway alloc"),
    11: ("State: motor vehicle fee", r"motor vehicle fee"),
    12: ("State: aid", r"state aid"),
    13: ("State: municipal equalization aid", r"municipal equal"),
    14: ("State: other", r"state receipts.{0,3}other"),
    15: ("State: property tax credit", r"property tax credit"),
    16: ("Local: nameplate capacity tax", r"nameplate"),
    17: ("Local: motor vehicle tax", r"motor vehicle tax"),
    18: ("Local: sales tax", r"local option sales"),
    19: ("Local: in lieu of tax", r"in lieu"),
    20: ("Local: other", r"local receipts.{0,3}other"),
    21: ("Transfers in of surplus fees", r"transfers in of sur"),
    22: ("Transfers in, other", r"transfers in other"),
    23: ("Separate utility budgets", r"^(23)?\W*propr\w+ function funds"),
    24: ("Total resources available", r"total resources"),
    25: ("Total disbursements and transfers", r"total disbursements"),
    26: ("Balance forward / cash reserve", r"balance forward"),
}
SPENDING = {
    2: ("General government", r"^gene\w+ go"),
    3: ("Police", r"safety.{0,3}police"),
    3.5: ("Fire", r"safety.{0,3}fire"),
    4: ("Public safety, other", r"safety.{0,3}other"),
    5: ("Streets", r"works.{0,3}streets"),
    6: ("Public works, other", r"works.{0,3}other"),
    7: ("Public health and social services", r"^pub\w+ h"),
    8: ("Culture and recreation", r"culture and"),
    9: ("Community development", r"community dev"),
    10: ("Miscellaneous", r"miscellan"),
    12: ("Airport", r"^a\w+p\w+t$"),
    13: ("Nursing home", r"nursing home"),
    14: ("Hospital", r"hospital"),
    15: ("Electric utility", r"electric ut"),
    16: ("Solid waste", r"^so\w+ waste"),
    17: ("Transportation", r"transportation"),
    18: ("Wastewater", r"wastewater"),
    19: ("Water", r"^(19)?\W*water$"),
    20: ("Other business-type", r"^(20)?\W*other$"),
    21: ("Separate utility budgets", r"propr\w+ function funds"),
    22: ("Total", r"total disbursements"),
}
# Header text and usual horizontal position of each column's centre.
RECEIPT_COLS = {1: (r"column.?1", .60), 2: (r"column.?2", .765),
                3: (r"column.?3", .92)}
# Two-year budgets add a fourth column.
RECEIPT_COLS_2YR = {1: (r"column.?1", .455), 2: (r"column.?2", .603),
                    3: (r"column.?3", .752), 4: (r"column.?4", .898)}
SPEND_COLS = {"operating": (r"\(a\)", .330), "improvements": (r"\(b\)", .427),
              "other_capital": (r"\(c\)", .525),
              "debt_service": (r"\(d\)", .623), "other": (r"\(e\)", .720),
              "transfers_out": (r"\(f\)", .820), "total": (r"^total$", .925)}

MONEY = re.compile(r"\(?-?\d{1,3}(?:[.,]\d{3})+(?:[.,]\d{1,2})?(?!\d)\)?"
                   r"|\(?-?\d+(?:[.,]\d{1,2})?(?![\d%])\)?")
# Pages crossed out by hand, found by Claude from the page images. The state's totals can match a
# superseded version, so filings with several versions must be looked at.
CROSSED_OUT = {
    "Alliance_B2526": {7, 9, 10, 11},
    "Amherst_B2526": {4},
    "Bartlett_B2526": {6},   # a duplicate, not crossed out
    "Beatrice_B2526": {3, 6},
    "Bridgeport_B2526": {2},
    "Bushnell_B2526": {2, 6},
    "Central_City_B2526": {2},
    "Chadron_B2526": {3, 4, 8, 9},
    "Chambers_B2526": {3},
    "Chapman_B2526": {2},
    "Chappell_B2526": {5, 7},
    "Crete_B2526": {3},
    "Curtis_B2526": {3, 8},
    "Deweese_B2526": {4, 5, 10},
    "Doniphan_B2526": {3, 8, 9, 10},
    "Falls_City_B2526": {3},
    "Garrison_B2526": {5, 9, 11, 13},
    "Grand_Island_B2526": {3},
    "Haigler_B2526": {2, 7},
    "Hampton_B2526": {3, 6},
    "Hardy_B2526": {4},
    "Hershey_B2526": {3},
    "Hooper_B2526": {3},
    "Hyannis_B2526": {3, 6},
    "Johnstown_B2526": {3},
    "Kilgore_B2526": {4},
    "Lexington_B2526": {3, 6, 8, 10},
    "Lincoln_B2526": {4, 7, 9, 11, 13},
    "Lyons_B2526": {3, 6},
    "Otoe_B2526": {3},
    "Papillion_B2526": {4, 8, 9},
    "Ragan_B2526": {2},
    "Republican_City_B2526": {7, 9, 10, 11},
    "Shelton_B2526": {7},
    "Stamford_B2526": {4},
    "Stapleton_B2526": {2, 5},
    "Superior_B2526": {3, 7, 9, 11},
    "Wellfleet_B2526": {3, 7},
    "West_Point_B2526": {2},
}
# Flagged as repeated only because the year in a title was misread.
ONE_VERSION = {"Harrison_B2526", "Rosalie_B2526", "Scribner_B2526",
               "Stockville_B2526"}
TOLERANCE = 1.5          # dollars; forms round


def to_number(text: str) -> Optional[float]:
    negative = "(" in text or "-" in text
    text = re.sub(r"[^\d.,]", "", text)
    m = re.fullmatch(r"([\d.,]*?)(?:[.,](\d{1,2}))?", text)
    if not m or not re.sub(r"\D", "", text):
        return None
    whole = re.sub(r"\D", "", m.group(1)) or "0"
    value = float(f"{whole}.{m.group(2) or 0}")
    return -value if negative else value


# ---- Reading words with positions -------------------------------------------

def pages_from_text(pdf: Path, last: int = 14) -> dict:
    """page -> [(x0, x1, y, height, text)], positions as a share of the page."""
    out = subprocess.run(["pdftotext", "-tsv", "-l", str(last), str(pdf), "-"],
                         capture_output=True, text=True, errors="replace")
    size, lines = {}, defaultdict(list)
    for row in out.stdout.splitlines()[1:]:
        c = row.split("\t")
        if len(c) < 12:
            continue
        page = int(c[1])
        x, y, w, h = map(float, c[6:10])
        if c[11] == "###PAGE###":
            size[page] = (w, h)
        elif not c[11].startswith("###"):
            lines[page].append((x, y, w, h, c[11]))
    pages = {}
    for page, words in lines.items():
        pw, ph = size[page]
        words.sort(key=lambda t: (round((t[1] + t[3] / 2) / 4), t[0]))
        items = []
        for x, y, w, h, text in words:
            mid = (y + h / 2) / ph
            if items and abs(items[-1][2] - mid) < .006 and \
                    0 <= x / pw - items[-1][1] < .009 and text != "$":
                p = items[-1]
                items[-1] = (p[0], (x + w) / pw, p[2], p[3],
                             p[4] + " " + text)
            else:
                items.append((x / pw, (x + w) / pw, mid, h / ph, text))
        pages[page] = items
    return pages


def pages_from_scan(tsv: Path) -> dict:
    pages = defaultdict(list)
    if not tsv.exists():
        return pages
    for row in tsv.read_text(encoding="utf-8").splitlines():
        name, x0, y0, x1, y1, _, text = row.split("\t", 6)
        page = int(re.search(r"-(\d+)\.png$", name).group(1))
        pages[page].append((float(x0), float(x1),
                            (float(y0) + float(y1)) / 2,
                            float(y1) - float(y0), text))
    return pages


# ---- Placing figures in the form's grid ---------------------------------------

def line_fit(pairs: list) -> tuple:
    """Least-squares y = a + b*x."""
    n = len(pairs)
    mx = sum(x for x, _ in pairs) / n
    my = sum(y for _, y in pairs) / n
    var = sum((x - mx) ** 2 for x, _ in pairs)
    b = sum((x - mx) * (y - my) for x, y in pairs) / var if var else 1.0
    return my - b * mx, b


def read_grid(items: list, lines: dict, cols: dict) -> dict:
    """{(line, column): value} for one page."""
    found = {}
    for number, (_, pattern) in lines.items():
        for x0, x1, y, _, text in items:
            label = re.sub(r"^[\W\d]*(?=[A-Za-z])", "", text).strip().lower()
            if x0 < .35 and y > .08 and pattern != "^$" and \
                    re.search(pattern, label) and number not in found:
                found[number] = y
    if len(found) < 8:
        return {}
    spots = [(i, found[n]) for i, n in enumerate(lines) if n in found]
    a, b = line_fit(spots)
    # A label more than a row away from the fitted line is a stray match.
    spots = [(i, y) for i, y in spots if abs(a + b * i - y) < b]
    a, b = line_fit(spots)
    order = list(lines)
    rows = {n: (found[n] if n in found and
                abs(found[n] - (a + b * i)) < b else a + b * i)
            for i, n in enumerate(order)}
    top, bottom = min(rows.values()), max(rows.values())

    anchors = []
    for _, (pattern, usual) in cols.items():
        hits = [(x0 + x1) / 2 for x0, x1, y, _, text in items
                if y < top + b and x0 > .25
                and re.search(pattern, text.lower().strip())]
        if hits:
            anchors.append((usual, min(hits, key=lambda h: abs(h - usual))))
    a2, b2 = line_fit(anchors) if len(anchors) >= 3 else (0.0, 1.0)
    centres = {c: a2 + b2 * usual for c, (_, usual) in cols.items()}
    step = min(q - p for p, q in zip(sorted(centres.values()),
                                     sorted(centres.values())[1:]))
    left = min(centres.values()) - step * .55

    grid = defaultdict(list)
    for x0, x1, y, _, text in items:
        if not top - b * .6 < y < bottom + b * .6 or x1 < left:
            continue
        plain = re.sub(r"(?<=[\d.,])\s+(?=[\d.,])", "", text) \
            if len(re.findall(r"\d[.,]\d\d(?!\d)", text)) <= 1 else text
        for m in MONEY.finditer(plain):
            share = (m.start() + m.end()) / 2 / max(len(plain), 1)
            x = x0 + (x1 - x0) * share
            if x < left:
                continue
            col = min(centres, key=lambda c: abs(centres[c] - x))
            line = min(rows, key=lambda n: abs(rows[n] - y))
            value = to_number(m.group())
            if value is not None and abs(rows[line] - y) < b * .6:
                grid[(line, col)].append(value)
    # Two readings in one cell means the page was marked up or misplaced.
    return {k: v[0] if len(set(v)) == 1 else max(v, key=abs)
            for k, v in grid.items()}


def read_utilities(items: list) -> list:
    """Funds listed on page 6: [(name, beginning, receipts, spending, reserve)]"""
    usual = (.40, .559, .72, .89)
    start = min((y for x0, _, y, _, t in items
                 if re.search(r"Funds? \(List\)", t, re.I)), default=1) + .01
    end = min((y for x0, _, y, _, t in items
               if y > start and x0 < .3 and re.match(r"\W*TOTAL", t)),
              default=0)
    rows = []
    for x0, x1, y, _, text in sorted(items, key=lambda i: i[2]):
        if not start < y < end + .012:
            continue
        near = next((r for r in rows if abs(r[0] - y) < .009), None)
        if near is None:
            near = [y, [], {}]
            rows.append(near)
        if x1 < .36:
            near[1].append((x0, text))
        else:
            for m in MONEY.finditer(text):
                x = x0 + (x1 - x0) * (m.start() + m.end()) / 2 / len(text)
                col = min(range(4), key=lambda c: abs(usual[c] - x))
                near[2][col] = to_number(m.group()) or 0.0
    return [(" ".join(t for _, t in sorted(names)).strip(" $_"),
             *(cells.get(c, 0.0) for c in range(4)))
            for _, names, cells in rows if any(cells.values())]


# ---- Testing and repairing -----------------------------------------------------

def check_receipts(grid: dict, col: int) -> dict:
    """Difference on each sum the form should satisfy."""
    g = lambda n: grid.get((n, col), 0.0)
    return {"beginning": g(5) - sum(g(n) for n in (1, 2, 3, 4)),
            "resources": g(24) - sum(g(n) for n in range(5, 24)),
            "reserve": g(26) - (g(24) - g(25))}


def check_spending(grid: dict) -> tuple:
    """(row differences, column differences)"""
    g = lambda n, c: grid.get((n, c), 0.0)
    parts = [c for c in SPEND_COLS if c != "total"]
    rows = {n: g(n, "total") - sum(g(n, c) for c in parts) for n in SPENDING}
    cols = {c: g(22, c) - sum(g(n, c) for n in SPENDING if n != 22)
            for c in SPEND_COLS}
    return rows, cols


def bad(diffs: dict) -> list:
    return [k for k, d in diffs.items() if abs(d) > TOLERANCE]


def repair_spending(grid: dict) -> list:
    """Fix a cell when its row and its column are off by the same amount.

    Two independent sums then agree on what the cell must say.
    """
    fixed = []
    for _ in range(12):
        rows, cols = check_spending(grid)
        hit = None
        for n in bad(rows):
            for c in bad(cols):
                r, k = rows[n], cols[c]
                # The total row and column enter the sums with a minus sign.
                if c != "total" and n != 22 and abs(r - k) <= TOLERANCE:
                    hit = (n, c, r)
                elif c == "total" and n != 22 and abs(r + k) <= TOLERANCE:
                    hit = (n, c, -r)
                elif n == 22 and c != "total" and abs(r + k) <= TOLERANCE:
                    hit = (n, c, r)
        if not hit:
            return fixed
        n, c, delta = hit
        old = grid.get((n, c))
        grid[(n, c)] = round((old or 0.0) + delta, 2)
        fixed.append((n, c, old, grid[(n, c)]))
    return fixed


# ---- One filing ----------------------------------------------------------------

def page_kind(items: list) -> Optional[tuple]:
    head = " ".join(t for _, _, y, _, t in items if y < .35)
    if re.search(r"Beginning Balances,? *Receipts", head, re.I):
        return ("receipts", None)
    if re.search(r"Funds? \(List\)", head, re.I):
        return ("utilities", None)
    # Several words, since a pen line or a bad scan can garble any one.
    if sum(bool(re.search(w, head, re.I)) for w in (
            r"operating", r"expenses \(a", r"mprovements? \(b", r"y \(c",
            r"service \(d", r"other \(e", r"transfers out \(f")) >= 4:
        # "2025-2026 ADOPTED BUDGET", or just "2026 ADOPTED BUDGET"
        m = re.search(r"20\d\d\s*(ADOPTED|ACTUAL.{0,2}EST|ACTUAL)", head, re.I)
        if m:
            word = m.group(1).upper()
            kind = 3 if word.startswith("ADO") else 2 if "EST" in word else 1
            return ("spending", kind)
        return ("untitled", None)     # often a crossed-out page
    return None


def heading(items: list) -> str:
    return " ".join(t for _, _, y, _, t in items if y < .3)


def extract(pages: dict, state_total: Optional[float],
            state_resources: Optional[float], year: int) -> dict:
    """Best receipts page and best spending page for each of the 3 columns.

    A two-year budget holds two adopted years; only the one for `year` is kept.
    Its actual columns are a year older when `year` is the second of the two.
    """
    years = {1: year - 2, 2: year - 1, 3: year}
    for items in pages.values():
        kind, head = page_kind(items), heading(items)
        if kind and kind[0] == "receipts" and \
                re.search(r"column.?4", head, re.I):
            first = min(int(a) for a in
                        re.findall(r"(20\d\d)\s*-\s*20\d\d", head))
            years = {1: first, 2: first + 1, 3: year, "two_year": True}
    receipts, spending, utilities = [], defaultdict(list), []
    untitled = []
    for number in sorted(pages):
        kind = page_kind(pages[number])
        if not kind:
            continue
        if kind[0] == "receipts":
            if "two_year" in years:
                grid = read_grid(pages[number], RECEIPTS, RECEIPT_COLS_2YR)
                keep = {1: 1, 2: 2, 3 if years[1] == year - 2 else 4: 3}
                grid = {(n, keep[c]): v for (n, c), v in grid.items()
                        if c in keep}
            else:
                grid = read_grid(pages[number], RECEIPTS, RECEIPT_COLS)
            if grid:
                receipts.append((number, grid))
        elif "two_year" in years and kind != ("spending", 1) \
                and kind != ("spending", 2) and not re.search(
                    rf"{year}\s*-\s*{year + 1}", heading(pages[number])):
            continue                        # the other budget year
        elif kind[0] == "untitled":
            untitled.append(number)
        elif kind[0] == "utilities":
            utilities.append((number, read_utilities(pages[number])))
        else:
            grid = read_grid(pages[number], SPENDING, SPEND_COLS)
            if grid:
                spending[kind[1]].append((number, grid))

    def off_state(entry):
        pairs = ((25, state_total), (24, state_resources))
        return sum(abs(entry[1].get((n, 3), 0.0) - v) > TOLERANCE
                   for n, v in pairs if v is not None)

    def receipt_faults(grid):
        return sum(len(bad(check_receipts(grid, c))) for c in (1, 2, 3))

    def spending_faults(grid):
        return sum(len(bad(d)) for d in check_spending(grid))

    result = {"receipts": None, "spending": {}, "pages": {},
              "utilities": [], "years": years,
              "duplicates": bool(untitled)
              or len(receipts) > 1
              or any(len(v) > 1 for v in spending.values())}
    if receipts:            # the page the state used, then cleanest, then last
        page, grid = min(receipts, key=lambda e: (
            off_state(e), receipt_faults(e[1]), -e[0]))
        result["receipts"], result["pages"]["receipts"] = grid, page
    for col, options in spending.items():
        target = (result["receipts"] or {}).get((25, col))
        page, grid = min(options, key=lambda e: (
            target is None or
            abs(e[1].get((22, "total"), 0.0) - target) > TOLERANCE,
            spending_faults(e[1]), -e[0]))
        result["spending"][col], result["pages"][col] = grid, page
    if utilities:
        page, funds = utilities[-1]
        result["utilities"], result["pages"]["utilities"] = funds, page
    return result


def faults(filing: dict) -> dict:
    """Every test the reading fails, by table. Empty lists mean all passed."""
    out = {}
    receipts = filing["receipts"]
    for col in (1, 2, 3):
        if receipts is None:
            out[f"receipts_{col}"] = ["not found"]
            continue
        problems = bad(check_receipts(receipts, col))
        if not receipts.get((24, col)):
            problems.append("empty")
        if filing["years"][col] + 1 == filing["years"].get(col + 1) and abs(receipts.get((26, col), 0.0)
                           - receipts.get((5, col + 1), 0.0)) > TOLERANCE:
            problems.append("carryover")      # a warning, not a misreading
        out[f"receipts_{col}"] = problems
    for col in (1, 2, 3):
        grid = filing["spending"].get(col)
        if grid is None:
            out[f"spending_{col}"] = ["not found"]
            continue
        rows, cols = check_spending(grid)
        problems = [f"row {SPENDING[n][0]}" for n in bad(rows)] \
            + [f"column {c}" for c in bad(cols)]
        if receipts and abs(receipts.get((25, col), 0.0)
                            - grid.get((22, "total"), 0.0)) > TOLERANCE:
            problems.append("differs from page 2")
        out[f"spending_{col}"] = problems
    funds = filing["utilities"]
    if not funds and receipts and any(
            receipts.get((n, 3)) for n in (4, 23)):
        out["utilities"] = ["fund list not found"]
    if funds and receipts:
        for i, n in ((1, 4), (2, 23), (3, 21)):
            page2 = filing["spending"].get(3, {}).get((21, "total"), 0.0) \
                if n == 21 else receipts.get((n, 3), 0.0)
            listed = sum(f[i] for f in funds
                         if not re.match(r"\W*total", f[0], re.I))
            if abs(listed - page2) > TOLERANCE:
                out.setdefault("utilities", []).append(
                    ("beginning", "receipts", "spending")[i - 1])
        for name, beginning, income, spent, reserve in funds:
            if abs(beginning + income - spent - reserve) > TOLERANCE:
                out.setdefault("utilities", []).append(f"reserve of {name}")
    return out


def correct_from_image(filing: dict, fixes: list) -> None:
    """Apply figures Claude read from the page image."""
    names = {v[0]: n for n, v in RECEIPTS.items()}, \
            {v[0]: n for n, v in SPENDING.items()}
    for f in fixes:
        amount = float(f["amount"] or 0)
        if f["table"] == "utilities":
            place = ("beginning_balance", "receipts", "spending",
                     "reserve").index(f["category"]) + 1
            filing["utilities"] = [
                u[:place] + (amount,) + u[place + 1:]
                if u[0] == f["item"] else u for u in filing["utilities"]
                if u[0]]
            continue
        col = int(f["column"])
        if f["table"] == "receipts":
            grid = filing["receipts"]
            keys = [k for k in grid if k[1] == col] if f["item"] == "ALL" \
                else [(names[0][f["item"]], col)]
        else:
            grid = filing["spending"][col]
            keys = list(grid) if f["item"] == "ALL" \
                else [(names[1][f["item"]], f["category"])]
        for k in keys:
            grid[k] = amount


def read_filing(pdf: Path, scan: Path, total: float, resources: float,
                year: int, fixes: list) -> dict:
    """Read a filing both ways and keep whichever passes more tests."""
    crossed = CROSSED_OUT.get(pdf.stem, set())
    readings = (("pdf_text", pages_from_text(pdf)),
                ("scan_reader", pages_from_scan(scan)))
    # Two pages with one title, whether or not their figures could be read.
    several = False
    for _, pages in readings:
        titles = [(page_kind(i), *re.findall(r"20\d\d\W+20\d\d", heading(i))[:1])
                  for i in pages.values() if page_kind(i)]
        titles = [t if t[0][0] == "spending" else t[0] for t in titles
                  if t[0][0] != "utilities"]
        several |= len(titles) > len(set(titles))
    several &= pdf.stem not in ONE_VERSION
    options = []
    for source, pages in readings:
        filing = extract({p: v for p, v in pages.items() if p not in crossed},
                         total, resources, year)
        filing["duplicates"] = several = pdf.stem not in ONE_VERSION \
            and (several or filing["duplicates"])
        filing["version"] = ("chosen by Claude" if crossed else
                             "CHECK BY EYE" if several else "")
        filing["repairs"] = {c: repair_spending(g)
                             for c, g in filing["spending"].items()}
        filing["source"] = source
        if fixes and fixes[0]["read_from"] == source:
            correct_from_image(filing, fixes)
        filing["faults"] = faults(filing)
        serious = sum(50 if p == "not found" else p != "carryover"
                      for v in filing["faults"].values() for p in v)
        options.append((serious, len(options), filing))
    return min(options, key=lambda o: o[:2])[2]


def read_listed(r: dict) -> dict:
    root = Path(__file__).resolve().parent
    return read_filing(root.parent / "pdf_cache" / r["file"],
                       root / "scan_text" / f"{r['file'][:-4]}.tsv",
                       float(r["disbursements"] or 0),
                       float(r["resources"] or 0),
                       int(r["fiscal_year"][:4]), r["fixes"])


def main() -> None:
    root = Path(__file__).resolve().parent
    with open(root / "filing_list.csv", newline="", encoding="utf-8") as f:
        listed = list(csv.DictReader(f))
    with open(root / "claude_corrections.csv", newline="",
              encoding="utf-8") as f:
        fixes = defaultdict(list)
        for c in csv.DictReader(f):
            fixes[c["file"]].append(c)
    for r in listed:
        r["fixes"] = fixes[r["file"][:-4]]
    detail, status = [], []
    with ProcessPoolExecutor() as pool:
        filings = list(pool.map(read_listed, listed, chunksize=8))
    for r, filing in zip(listed, filings):
        base = [r["county_name"], r["subdivision_name"], r["fiscal_year"]]
        kinds = {1: "actual", 2: "actual_or_estimated", 3: "adopted_budget"}

        def add(col, table, item, category, amount):
            tested = not [p for p in filing["faults"].get(f"{table}_{col}", [])
                          if p != "carryover"] if table != "utilities" \
                else "utilities" not in filing["faults"]
            year = filing["years"][col]
            detail.append(base + [f"{year}-{year + 1}", kinds[col], table,
                                  item, category, amount,
                                  "yes" if tested else "no",
                                  filing["pages"].get(
                                      col if table == "spending" else table)])

        for (n, col), v in sorted((filing["receipts"] or {}).items()):
            if v:
                add(col, "receipts", RECEIPTS[n][0], "", v)
        for col, grid in sorted(filing["spending"].items()):
            for (n, c), v in sorted(grid.items()):
                if v:
                    add(col, "spending", SPENDING[n][0], c, v)
        for fund, *amounts in filing["utilities"]:
            for c, v in zip(("beginning_balance", "receipts", "spending",
                             "reserve"), amounts):
                if v and not re.match(r"\W*total", fund, re.I):
                    add(3, "utilities", fund, c, v)
        problems = {k: v for k, v in filing["faults"].items() if v}
        filed = [(filing["receipts"] or {}).get((n, 3), 0.0)
                 for n in (24, 25)]
        state = [float(r[k] or 0) for k in ("resources", "disbursements")]
        agrees = "no state figure" if not state[0] else "yes" if all(
            abs(a - b) <= TOLERANCE for a, b in zip(filed, state)) else "no"
        status.append(base + [r["filing_status"], filing["source"],
                              "yes" if filing["duplicates"] else "no",
                              filing["version"],
                              sum(map(len, filing["repairs"].values())),
                              sum(f["item"] != "ALL" for f in r["fixes"]),
                              agrees, *filed, *state,
                              "; ".join(f"{k}: {', '.join(v)}"
                                        for k, v in problems.items()),
                              r["link"]])
    keys = ["county_name", "subdivision_name", "filing_year"]
    for file, head, rows in (
        ("city_detail.csv", keys + ["budget_year", "column", "table", "item",
                                    "category", "amount", "totals_agree",
                                    "pdf_page"], detail),
        ("filings.csv", keys + ["state_record", "read_from", "several_versions",
                                "version",
                                "cells_repaired", "cells_entered_by_claude",
                                "matches_state", "filed_resources",
                                "filed_spending", "state_resources",
                                "state_spending", "problems", "report_link"],
         status)):
        with open(root / file, "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerows([head] + rows)
    print(f"{len(status)} filings, {len(detail):,} figures")
    print("version to check:", sum(s[6] == "CHECK BY EYE" for s in status))
    print("matches state:", dict(Counter(s[9] for s in status)))
    for s in status:
        if s[9] == "no":
            print(f"  {s[1]:18} filed {s[10]:>16,.2f} {s[11]:>16,.2f}"
                  f"  state {s[12]:>16,.2f} {s[13]:>16,.2f}")
    tables = Counter()
    for s in status:
        failed = [t.split(":")[0] for t in s[14].split("; ") if t]
        tables[len(failed)] += 1
        if failed:
            print(f"  {s[1]:18} {s[4]:12} {s[14][:150]}")
    print("filings by number of tables failing:", dict(sorted(tables.items())))


if __name__ == "__main__":
    main()
