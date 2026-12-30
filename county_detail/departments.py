#!/usr/bin/env python3
"""
Find department (function) and fund totals on a county filing's detail pages.

Two layouts cover most counties. In one, each department ends with a line such
as "0100-651 COUNTY SHERIFF TOTAL" and each fund with "TOTAL EXPENDITURES" and
"TOTAL BUDGET OF EXPENDITURES". In the other, the general fund has a page
listing every department, and each other fund ends with "TOTAL DISBURSEMENTS"
and "TOTAL BUDGET OF DISBURSEMENTS".
"""

import csv
import re
import subprocess
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import median
from typing import Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
from extract_county_detail import (  # noqa: E402
    BAD_TEXT, MONEY, pages_from_scan, pages_from_text, to_number)

# Codes that nearly every county uses for the same department.
STANDARD = {
    "601": "County board", "602": "County clerk", "603": "County treasurer",
    "604": "Register of deeds", "605": "County assessor",
    "607": "Election commissioner", "608": "Planning and zoning",
    "621": "Clerk of the district court", "622": "County court",
    "624": "District judge", "625": "Public defender",
    "641": "Buildings and grounds", "643": "Reappraisal",
    "645": "Extension office", "651": "County sheriff",
    "652": "County attorney", "653": "Communications center",
    "671": "County jail", "693": "Emergency management",
    "702": "County surveyor", "733": "Noxious weed control",
    "801": "County relief", "803": "Veterans service officer",
    "822": "Institutions", "970": "Miscellaneous general",
}
# Sheridan uses these for its public defender and a reappraisal update.
OTHER_USE = {("Sheridan County", "653"), ("Sheridan County", "702")}
HEAD = re.compile(r"(20\d\d)\s*[-–—]\s*20\d\d")


def lines_of(items: list) -> list:
    """[(y, text left of the figures, [(right edge, value)])]"""
    rows = []
    for x0, x1, y, h, text in sorted(items, key=lambda i: i[2]):
        near = next((r for r in rows[-4:] if abs(r[0] - y) < .0055), None)
        if near is None:
            near = [y, []]
            rows.append(near)
        near[1].append((x0, x1, text))
    out = []
    for y, parts in rows:
        words, found = [], []
        for x0, x1, text in sorted(parts):
            text = re.sub(r"(?<=\d)[.,]\s+(?=\d)", ",", text)
            text = re.sub(r"(?<=\d)\s+(?=[.,]\d)", "", text)
            money = [m for m in MONEY.finditer(text)
                     if re.search(r"[.,]\d\d\d?\D*$", m.group())
                     or re.fullmatch(r"0|\d{1,3}", m.group())]
            if re.search(r"[A-Za-z]{2}", text) or x1 < .3:
                words.append(text)
                money = [m for m in money if re.search(
                    r"\d[.,]\d\d", m.group()) and
                    x0 + (x1 - x0) * m.end() / len(text) > .35]
            for m in money:
                found.append((x0 + (x1 - x0) * m.end() / len(text),
                              to_number(m.group())))
        label = " ".join(words)
        if out and len(found) >= 3 and not re.search(r"[A-Za-z]", label) and \
                re.search(r"TOTAL (EXPENDITURES|DISBURSEMENTS)$", out[-1][1]):
            label = "TOTAL BUDGET OF EXPENDITURES"     # its label was lost
        out.append((y, label, sorted(found)))
    return out


def header(items: list) -> tuple:
    """(fund code, fund name, function code, function name)"""
    top = [i for i in items if i[2] < .26]
    code = {}
    for word in ("Fund", "Function"):
        at = next((i for i in top if re.match(rf"{word}\b", i[4]) and
                   i[0] > .3), None)
        code[word] = ("", "")
        if at:
            row = sorted(i for i in top if abs(i[2] - at[2]) < .012
                         and i[0] >= at[0])
            text = " ".join(i[4] for i in row)
            m = re.match(rf"{word}\s*(\d{{3,4}})?\s*(.*)", text)
            if m:
                code[word] = (m.group(1) or "", m.group(2).strip())
    # Third layout: a title such as "651-COUNTY SHERIFF-ARTHUR CO" or
    # "2850-KENO FUND-CHASE CO". It is more reliable than the heading.
    titles = []
    for x0, _, y, _, text in sorted(top, key=lambda i: (round(i[2], 2), i[0])):
        if titles and abs(titles[-1][0] - y) < .004 and x0 < .6:
            titles[-1][1] += " " + text
        else:
            titles.append([y, text])
    for _, text in titles[:6]:
        m = re.match(r"\W*(\d{3,4})\s*[-–—]\s*([A-Z].*?)\s*[-–—]\s*"
                     r"[A-Z .]+CO(UNTY)?\b", text)
        if m and len(m.group(1)) == 4 and m.group(1) != "0100":
            return m.group(1), m.group(2), *code["Function"]
        if m and code["Fund"][0]:
            fund, number = code["Fund"][0].zfill(4), m.group(1)
            if fund == "0100" and number.lstrip("0") != "100":
                return fund, "GENERAL", number, m.group(2)
            return fund, m.group(2), code["Function"][0], code["Function"][1]
    left = next((i[4] for i in sorted(top, key=lambda i: i[2])
                 if i[0] < .4 and re.search(r"COUNTY", i[4])), "")
    name = re.sub(r"^.*?\bCOUNTY\b\s*", "", left, count=1).strip()
    return (code["Fund"][0].zfill(4) if code["Fund"][0] else "",
            name or code["Fund"][1], *code["Function"])


def column_count(all_lines: dict) -> int:
    """Forms with "disbursements" pages have 5 columns; "expenditures", 6.

    The sixth is last year's budget, printed between the two past years.
    """
    text = "\n".join(t for lines in all_lines.values() for _, t, _ in lines)
    five = len(re.findall(r"TOTAL (?:BUDGET OF )?DISBURSEMENTS", text))
    six = len(re.findall(r"TOTAL (?:BUDGET OF )?EXPENDITURES|\d{4}-\d{3}\b.*"
                         r"TOTAL", text))
    return 5 if five > six else 6


def columns(items: list, lines: list, size: int) -> Optional[dict]:
    """Where each column ends, and which hold past years and the budget."""
    heads = sorted(x0 + (x1 - x0) * (m.start() + m.end()) / 2 / len(text)
                   for x0, x1, y, _, text in items if y < .33 and x1 > .3
                   for m in HEAD.finditer(text))
    # Budget-only rows leave the past years blank, so they can't be counted.
    full = [f[:6] if len(f) in (7, 8) else f for _, t, f in lines
            if not re.search(r"TOTAL (BUDGET|REQ)|CASH RESERVE", t)]
    full = [f for f in full if len(f) == size]
    # Group every figure's right edge; the reader skips cells here and there.
    groups = []
    for x in sorted(x for _, _, f in lines if len(f) >= 3 for x, _ in f
                    if x > .4):
        if groups and x - groups[-1][-1] < .03:
            groups[-1].append(x)
        else:
            groups.append([x])
    most = max(map(len, groups), default=0)
    groups = [g for g in groups if len(g) >= max(2, most * .3)]
    if len(groups) == size:
        edges = [median(g) for g in groups]
    elif full:
        edges = [median(f[i][0] for f in full) for i in range(size)]
    elif len(heads) == size:        # only the headings show the columns
        edges = [x + .03 for x in heads]
    else:
        return None
    return {"edges": edges, "keep": {
        0: (2023, "actual"), 2 if size == 6 else 1: (2024, "actual"),
        size - 1: (2025, "adopted_budget")}}


CODED = re.compile(r"\W*(\d{4})\s*[-–—]\s*(\d{3})\b\s*(.*)")


def coded_totals(lines: list) -> list:
    """[(fund, function, name, figures)] for lines like "0100-651 SHERIFF TOTAL".

    A long name wraps, which leaves the figures level with the first line,
    the second, or the gap between them.
    """
    out = []
    for i, (y, text, found) in enumerate(lines):
        m = CODED.match(re.sub(r"\s+", " ", text))
        if not m:
            continue
        name = re.sub(r"\s*TOTAL.*$", "", m.group(3))
        if not found:
            near = [(abs(y - y2), f2) for y2, t2, f2 in lines[max(0, i - 2):i + 4]
                    if len(f2) >= 4 and abs(y - y2) < .02
                    and not re.search(r"Totals|\d-\d{4}", t2)]
            if not near:
                continue
            found = min(near)[1]
        out.append((m.group(1), m.group(2), name, found))
    return out


def pick(found: list, cols: dict) -> dict:
    cells = {}
    for edge, value in found:
        i = min(range(len(cols["edges"])),
                key=lambda k: abs(cols["edges"][k] - edge))
        if i in cols["keep"] and abs(cols["edges"][i] - edge) < .06:
            cells[cols["keep"][i][0]] = value
    return cells


def stamped(items: list) -> bool:
    return any(re.match(r"Amended \d", i[4]) and i[2] < .12 for i in items)


def choose(first: dict, second: dict, targets: dict) -> tuple:
    """Mix two readings so each year's figures add up to its target.

    Returns ({year: {key: amount}}, {year: figures taken from the second}).
    A year is left out unless some mix adds up.
    """
    out, swapped = {}, {}
    for year, target in targets.items():
        a = {k: v[1].get(year, 0.0) for k, v in first.items()}
        b = {k: v[1].get(year, 0.0) for k, v in second.items()}
        if a and abs(sum(a.values()) - target) < 3:
            out[year], swapped[year] = a, 0
            continue
        if b and abs(sum(b.values()) - target) < 3:
            out[year], swapped[year] = b, len(b)
            continue
        differ = [k for k in set(a) | set(b)
                  if abs(a.get(k, 0) - b.get(k, 0)) > .004]
        if not a or not b or len(differ) > 14:
            continue
        gap = target - sum(a.values())
        steps = [b.get(k, 0) - a.get(k, 0) for k in differ]
        found = []
        for mask in range(1, 1 << len(differ)):
            if abs(sum(d for i, d in enumerate(steps) if mask >> i & 1)
                   - gap) < .02:
                found.append(mask)
        if len(found) == 1:         # exactly one mix works, to the cent
            for i, k in enumerate(differ):
                if found[0] >> i & 1:
                    a[k] = b.get(k, 0.0)
            out[year], swapped[year] = a, bin(found[0]).count("1")
    return out, swapped


def read_departments(pages: dict, skip: set) -> dict:
    """{"departments": {(fund, function): ...}, "funds": {fund: ...}}"""
    departments, overview, funds, last_cols, before = {}, {}, {}, {}, None
    lined = {p: lines_of(i) for p, i in pages.items() if p not in skip}
    size = column_count(lined)
    # Amended pages come last so that they replace the pages they amend. Only
    # the first page of an amended section is stamped.
    amended = {}
    for page in sorted(pages):
        code = header(pages[page])[:3:2]
        if page in skip:
            continue
        if stamped(pages[page]):
            amended[page] = code
        elif page - 1 in amended and (
                not code[0] or code == amended[page - 1]):
            amended[page] = amended[page - 1]
    for page in sorted(pages, key=lambda p: (p in amended, p)):
        items = pages[page]
        if page in skip or len(items) < 12:
            continue
        head = header(items)
        if head[0]:
            before = (page, head)
        elif before and before[0] == page - 1:      # a continued page
            head = before[1]
            before = (page, head)
        else:
            continue
        fund, fund_name, function, function_name = head
        lines = lined[page]
        # The total lines repeat the fund's code; trust them over a heading.
        codes = {m.group(1) for _, t, _ in lines for m in [re.match(
            r"\W*(\d{4})(?:\s*[-–—]\s*\d{3})?\s+[A-Z].*TOTALS?$",
            re.sub(r"\s+", " ", t).strip())] if m}
        if len(codes) == 1 and fund not in codes:
            fund = codes.pop()
            printed = next(re.sub(r"\W*\d{4}(\s*[-–—]\s*\d{3})?\s+|\s*TOTALS?$",
                                  "", re.sub(r"\s+", " ", t).strip())
                           for _, t, _ in lines
                           if re.match(rf"\W*{fund}\b.*TOTALS?$",
                                       re.sub(r"\s+", " ", t).strip()))
            fund_name = header(items)[1] or printed
            before = (page, (fund, fund_name, function, function_name))
        cols = columns(items, lines, size) or last_cols.get(fund) or \
            last_cols.get("any")
        if not cols:
            continue
        last_cols[fund] = last_cols["any"] = cols
        # Some counties print one code on two different funds.
        old = funds.get(fund)
        if fund == "0100" and old and "GENERAL" in old[0].upper() and \
                fund_name and not re.search(r"GEN|COUNTY", fund_name, re.I):
            fund += "*"             # another fund's code, misread
        elif old and fund != "0100" and page - old[2] > 1 and \
                page not in amended:
            fund += "*"
        summary = any(re.search(r"DISBURSEMENTS SUMMARY", t) for _, t, _ in
                      lines)
        # In the general fund, a department's own page can say just "TOTAL
        # EXPENDITURES"; the fund's page also has a "TOTAL BUDGET" line.
        whole_fund = fund != "0100" or any(
            re.search(r"TOTAL BUDGET OF", t) for _, t, _ in lines)
        for code, number, name, found in coded_totals(lines):
            departments[(code, number)] = (name, pick(found, cols), page)
        listed = [(re.match(r"\W*\d{1,2}\s+(\d{3})\s+(?!\d)(.*[A-Za-z].*)",
                            t), f) for _, t, f in lines]
        listed = [(m, f) for m, f in listed if m and len(f) >= 3]
        if fund == "0100" and len(listed) >= 6:
            overview.update({(fund, m.group(1)): (
                m.group(2).strip(), pick(f, cols), page) for m, f in listed})
        for y, text, found in lines:
            if not found:
                continue
            plain = re.sub(r"\s+", " ", text)
            cells = pick(found, cols)
            m = re.match(r"\W*(\d{3})\s+(?!\W*TOTAL)([A-Za-z].*)", plain)
            if summary and m and fund == "0100":
                departments[(fund, m.group(1))] = (m.group(2), cells, page)
            elif re.search(r"TOTAL BUDGET OF (EXP|DISB)", plain):
                old = funds.get(fund, (fund_name, {}, page))[1]
                funds[fund] = (fund_name, {
                    **cells,
                    **{k: v for k, v in old.items() if k != 2025}}, page)
            elif whole_fund and re.search(
                    r"TOTAL (EXPENDITURES|DISBURSEMENTS)(?!/| & | AND)",
                    plain):
                old = funds.get(fund, (fund_name, {}, page))[1]
                funds[fund] = (fund_name, {**old, **{
                    k: v for k, v in cells.items() if k != 2025}}, page)
            elif re.search(r"TOTAL (DISBURSEMENTS|EXPENDITURES)", plain) \
                    and function and len(found) >= 5:
                departments.setdefault((fund, function),
                                       (function_name, cells, page))
    for fund in [f for f in funds if f.endswith("*")]:
        if funds[fund][1] == funds[fund[:-1]][1]:
            del funds[fund]         # the same total printed twice
    # A fund without its own total line has one department, which has a total.
    for (fund, _), (name, cells, page) in departments.items():
        if fund != "0100" and sum(k[0] == fund for k in departments) == 1:
            old = funds.get(fund, (name, {}, page))
            funds[fund] = (old[0], {**cells, **old[1]}, old[2])
    own_pages = departments
    if "0100" in funds and overview:
        # Use the overview page only when it accounts for more of the fund:
        # Platte's has figures on the wrong lines.
        def gap(d):
            return [abs(sum(v[1].get(y, 0) for k, v in d.items()
                            if k[0] == "0100") - total)
                    for y, total in sorted(funds["0100"][1].items())]
        if sum(gap(overview)) < sum(gap(departments)) - 1:
            departments = {**{k: v for k, v in departments.items()
                              if k[0] != "0100"}, **overview}
    return {"departments": departments, "funds": funds, "overview": overview,
            "own_pages": own_pages}


# ---- Files ----------------------------------------------------------------------------

ROOT = Path(__file__).resolve().parent
SCANS = ROOT.parent / "pdf_cache" / "county_scans"
YEARS = (2023, 2024, 2025)
# Banner's PDF has its whole original budget after the amended one, unmarked.
OLD_COPY = {"Banner County": range(96, 170)}
WORDS = 15        # a page with less text than this is a scan with a stamp on it


def filing_list() -> list:
    with open(ROOT / "filing_list.csv", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_pages(r: dict) -> tuple:
    """Two readings of a filing: {page: words}. The second is sharper scans."""
    stem = r["file"][:-4]
    text = {} if stem in BAD_TEXT else pages_from_text(
        ROOT.parent / "pdf_cache" / r["file"], 9999)
    first = {p: i for p, i in text.items() if len(i) >= WORDS}
    second = {}
    for path in SCANS.glob(f"{stem}.*.tsv"):
        _, page, dpi, _ = path.name.rsplit(".", 3)
        if dpi == "300":
            second.update(pages_from_scan(path))
        elif int(page) not in first:
            first.update(pages_from_scan(path))
        else:                       # sparse text: use the scan as a check
            second.setdefault(int(page), pages_from_scan(path)[int(page)])
    first = {**text, **first}       # short text pages that were not scanned
    return first, {**first, **second}


def crossed_out(r: dict) -> set:
    """Pages not to read."""
    return {int(p) for p in r["crossed_out_pages"].split()} | set(
        OLD_COPY.get(r["county_name"], ()))


def read_one(r: dict) -> list:
    out = []
    for number, pages in enumerate(load_pages(r), 1):
        found = read_departments(pages, crossed_out(r))
        for (fund, code), (name, cells, page) in found["departments"].items():
            out += [[r["county_name"], number, "department", fund, code, name,
                     y, v, page] for y, v in cells.items()]
        for fund, (name, cells, page) in found["funds"].items():
            out += [[r["county_name"], number, "fund", fund, "", name, y, v,
                     page] for y, v in cells.items()]
    return out


def list_pages(which: str) -> None:
    """Print "stem page dpi folder" for read_scans.sh."""
    done = {}
    if which == "totals":
        with open(ROOT / "department_coverage.csv", encoding="utf-8") as f:
            done = {r["county_name"]: "no" not in (
                r[f"{t}_{y}"] for t in ("funds", "departments")
                for y in YEARS) for r in csv.DictReader(f)}
    for r in filing_list():
        stem = r["file"][:-4]
        if which == "used":
            for p in {r["cover_page"], r["summary_page"], r["schedule_page"]}:
                for dpi in (200, 300):
                    print(stem, p, dpi, "scan_text")
            continue
        text = {} if stem in BAD_TEXT else pages_from_text(
            ROOT.parent / "pdf_cache" / r["file"], 9999)
        if which == "all":
            info = subprocess.run(
                ["pdfinfo", ROOT.parent / "pdf_cache" / r["file"]],
                capture_output=True, text=True, errors="replace").stdout
            last = int(re.search(r"Pages:\s+(\d+)", info).group(1))
            for p in range(1, last + 1):
                if len(text.get(p, [])) <= 40:
                    print(stem, p, 200, "../pdf_cache/county_scans")
        elif not done.get(r["county_name"]):
            for p, items in load_pages(r)[0].items():
                if len(text.get(p, [])) < WORDS and any(re.search(
                        r"TOTAL (BUDGET|EXPEND|DISB)|\d{4}\s*[-–—]\s*\d{3}\b",
                        t) for _, t, _ in lines_of(items)):
                    print(stem, p, 300, "../pdf_cache/county_scans")


def county_totals() -> dict:
    """{county: {year: total spending}} from the summary pages."""
    out = defaultdict(dict)
    with open(ROOT / "county_detail.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if (r["table"], r["item"]) == ("spending_by_type", "Total"):
                out[r["county_name"]][int(r["budget_year"][:4])] = \
                    float(r["amount"])
    return out


def settle(readings: list, total: dict) -> tuple:
    """Keep the years whose funds add up to the county's total, and whose
    general-fund departments add up to the general fund."""
    (funds1, parts1), (funds2, parts2) = readings
    funds, departments = {}, {}
    for year in YEARS:
        if year not in total:
            continue
        for a, b in ((funds1, funds2),
                     *((f, {k: v for k, v in f.items() if "*" not in k})
                       for f in (funds1, funds2))):
            got = choose(a, b, {year: total[year]})[0]
            if got:
                funds.update(got)
                break
        targets = [funds[year].get("0100", 0.0)] if year in funds else [
            f["0100"][1].get(year) for f in (funds1, funds2) if "0100" in f]
        for target in targets:
            got = choose(parts1, parts2, {year: target})[0] if target else {}
            if got:
                departments.update(got)
                break
    return funds, departments


def main() -> None:
    if sys.argv[1:2] == ["pages"]:
        return list_pages(sys.argv[2])
    listed = filing_list()
    head = ["county_name", "reading", "level", "fund_code", "department_code",
            "name", "year", "amount", "pdf_page"]
    if sys.argv[1:2] == ["read"]:
        with ProcessPoolExecutor() as pool:
            rows = [x for rows in pool.map(read_one, listed) for x in rows]
        with open(ROOT / "department_readings.csv", "w", newline="",
                  encoding="utf-8") as f:
            csv.writer(f).writerows([head] + rows)
    found = defaultdict(lambda: [({}, {}), ({}, {})])
    names = defaultdict(Counter)
    with open(ROOT / "department_readings.csv", newline="",
              encoding="utf-8") as f:
        for r in csv.DictReader(f):
            funds, parts = found[r["county_name"]][int(r["reading"]) - 1]
            if r["level"] == "fund":
                into, key = funds, r["fund_code"]
            elif r["fund_code"] == "0100":
                into, key = parts, r["department_code"]
            else:
                continue
            name, cells, page = into.setdefault(
                key, (r["name"], {}, r["pdf_page"]))
            cells[int(r["year"])] = float(r["amount"])
            names[(r["level"], key.rstrip("*"))][r["name"].strip()] += 1
    totals, out, coverage = county_totals(), [], []
    for r in listed:
        county = r["county_name"]
        funds, departments = settle(found[county], totals[county])
        for level, got, spot in (("fund", funds, 0),
                                 ("department", departments, 1)):
            for year, cells in sorted(got.items()):
                for key, amount in sorted(cells.items()):
                    if not amount:
                        continue
                    name, _, page = found[county][0][spot].get(key) or \
                        found[county][1][spot][key]
                    out.append([county, f"{YEARS[-1]}-{YEARS[-1] + 1}",
                                f"{year}-{year + 1}", "adopted_budget"
                                if year == YEARS[-1] else "actual", level,
                                key.rstrip("*") if level == "fund" else "0100",
                                "" if level == "fund" else key,
                                "" if level == "fund" else
                                "" if (county, key) in OTHER_USE else
                                STANDARD.get(key, ""), name, amount, page])
        coverage.append([county] + ["yes" if y in got else "no"
                                    for got in (funds, departments)
                                    for y in YEARS])
    for file, first, rows in (
            ("department_totals.csv", [
                "county_name", "filing_year", "budget_year", "column", "level",
                "fund_code", "department_code", "department", "name_on_form",
                "amount", "pdf_page"], out),
            ("department_coverage.csv", ["county_name"] + [
                f"{t}_{y}" for t in ("funds", "departments") for y in YEARS],
             coverage)):
        with open(ROOT / file, "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerows([first] + rows)
    print(f"{len(out):,} totals; of {len(coverage)} counties, these add up:")
    for i, name in enumerate(["funds", "departments"]):
        print(f"  {name:12}", ", ".join(
            f"{y}-{y + 1}: {sum(c[1 + 3 * i + j] == 'yes' for c in coverage)}"
            for j, y in enumerate(YEARS)))


if __name__ == "__main__":
    main()
