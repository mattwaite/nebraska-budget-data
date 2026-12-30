#!/usr/bin/env python3
"""
Pull income, spending, reserves and property tax out of Nebraska county budgets.

County filings come in several layouts, but all hold the same three tables: a
summary of all funds (past years and the adopted budget), a schedule of adopted
spending by purpose and type, and a cover page listing property tax by fund.
Columns are identified by the years or titles above them, never by position in
a fixed list, because layouts differ in how many they have.

Words come from the PDF's text when it is usable, otherwise from Apple's
on-device text recognition (see read_scans.sh).
"""

import csv
import re
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import median
from typing import Optional

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "city_detail"))
from extract_city_detail import (  # noqa: E402
    MONEY, TOLERANCE, pages_from_scan, pages_from_text, to_number)

# table row -> pattern that finds its label
SPENT = {
    "Personal services": r"^personal serv",
    "Supplies and materials": r"^supplies",
    "Equipment rental": r"^equipment",
    "Operating expenses": r"^operating",
    "Capital outlay": r"^capital",
    "Debt service": r"^debt",
    "Judgments": r"^judg",
    "Transfers out": r"^trans\w* out",
    "Unknown type": r"^unknown",
}
INCOME = {
    "Beginning balance": r"^net (cash|fund)|^county treasurer|^beginning|^net bal",
    "Federal": r"^interg\w*\W+fed",
    "State": r"^interg\w*\W+state",
    "Local": r"^interg\w*\W+local",
    "Property tax": r"^personal and real|p\w+y ta[vx]es$",
    "Transfers in": r"^trans\w* in",
    "Unknown type": r"^unknown",
}
TOTAL_SPENT = r"^total (disb|expend|req)"
TOTAL_INCOME = r"^total (resou|reven)"
RESERVE = r"^balance forward"
PURPOSES = {
    "General government": r"^general gov",
    "Public safety, law enforcement": r"^public safety.{0,4}law",
    "Public safety, other": r"^public safety.{0,4}oth",
    "Highways and roads": r"^public works.{0,4}high",
    "Public works, other": r"^public works.{0,4}oth",
    "Public health and social services": r"^public health",
    "Culture and recreation": r"^culture",
    "Community development": r"^c?ommunity dev",
    "Miscellaneous": r"^.?iscel|^misc",
    "Airport": r"^airport",
    "Nursing home": r"^nursing",
    "Hospital": r"^hospital",
    "Historical society": r"^historical",
    "Solid waste": r"^solid",
    "Museum": r"^museum",
    "Other business-type": r"^other$",
}
# Fund names that lost their digits or ran into a stamp, as Claude read them.
FUND_NAMES = {
    "ENHANCED": "ENHANCED 911", "E SERVICES": "E-911 SERVICES",
    "E SYSTEM": "E 911 SYSTEM", "EMERG - TOWER": "911 EMERG - TOWER",
    "H BUILDING P& FUND": "4H BUILDING P&I FUND",
    "LIBRARY UBLIC ACCOUA": "LIBRARY", "Library TEGE OFTUDUD AE": "Library",
    "General Fund,Comm Serv,Health Center, Veterans,Institutions,Health "
    "Dept,": "General Fund, Comm Serv, Health Center, Veterans, "
             "Institutions, Health Dept, Do Co Justice Center",
}
KINDS = ["operating", "capital", "debt_service", "other", "total"]
YEAR = 2025
# The scan reader could not see the year headings; Claude read them.
HEADINGS_SEEN = {"Otoe_County_B2526"}
# The embedded text is too garbled to use.
BAD_TEXT = {"Perkins_County_B2526"}
# Douglas merges cells, so one figure covers several lines of the form.
MERGED = {"Douglas_County_B2526": {
    ("spending", "Capital outlay"): "Operating and capital combined",
    ("income", "Local"): "Federal, state and local combined"}}
YEARS = re.compile(r"(20\d\d)\s*[-–—/]\s*(20)?(\d\d)(?!\d)")


# ---- Turning a page into rows --------------------------------------------------

def clean(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"^[^A-Za-z]+", "", text)).strip()


def rows_of(items: list) -> list:
    """[(y, label, [(right edge, value)])] from top to bottom."""
    labels, figures = [], []
    for x0, x1, y, _, text in items:
        joined = re.sub(r"(?<=[\d.,])\s+(?=[\d.,])", "", text) \
            if len(re.findall(r"\d[.,]\d\d(?!\d)", text)) <= 1 else text
        words = re.sub(MONEY, " ", joined)
        if re.search(r"[A-Za-z]{3}", words):
            labels.append((y, x0, x1, clean(words)))
            joined = "" if not re.search(r"\d[.,]\d{3}", joined) else joined
        for m in MONEY.finditer(joined):
            value = to_number(m.group())
            edge = x0 + (x1 - x0) * m.end() / len(joined)
            if value is not None and edge > .3 and not re.match(
                    r"\s*%", joined[m.end():]):
                figures.append((y, edge, value))
    first = min((e for _, e, _ in figures), default=1)
    lines = []
    for y, x0, x1, text in sorted(labels):
        if x0 > max(first, .45):
            continue
        if lines and abs(lines[-1][0] - y) < .005:
            lines[-1][1].append((x0, text))
        else:
            lines.append([y, [(x0, text)], []])
    gaps = [b[0] - a[0] for a, b in zip(lines, lines[1:])]
    near = max(.006, min(.012, median(gaps) * .6 if gaps else .01))
    for y, edge, value in figures:
        line = min(lines, key=lambda r: abs(r[0] - y), default=None)
        if line and abs(line[0] - y) < near:
            line[2].append((edge, value))
    return [(y, " ".join(t for _, t in sorted(words)), sorted(found))
            for y, words, found in lines]


def column_edges(rows: list, count: int) -> Optional[list]:
    """Right edge of each column, from the rows where every column is filled."""
    full = [[e for e, _ in found] for _, _, found in rows
            if len(found) == count]
    if not full:
        return None
    return [median(r[i] for r in full) for i in range(count)]


def place(found: list, edges: list) -> dict:
    cells = defaultdict(list)
    for edge, value in found:
        cells[min(range(len(edges)), key=lambda i: abs(edges[i] - edge))] \
            .append(value)
    return {c: max(v, key=abs) for c, v in cells.items()}


def match(label: str, patterns: dict) -> Optional[str]:
    return next((n for n, p in patterns.items()
                 if re.search(p, label, re.I)), None)


# ---- The three tables ------------------------------------------------------------

def read_summary(items: list, year: int, assume: bool = False
                 ) -> Optional[dict]:
    """{"years": {column: (year, kind)}, "cells": {(part, item, column): value}}"""
    rows = rows_of(items)
    start = next((i for i, r in enumerate(rows)
                  if re.search(SPENT["Operating expenses"] + "|"
                               + SPENT["Personal services"], r[1], re.I)),
                 None)
    middle = next((i for i, r in enumerate(rows)
                   if re.search(TOTAL_SPENT, r[1], re.I)), None)
    end = next((i for i, r in enumerate(rows)
                if re.search(TOTAL_INCOME, r[1], re.I)), None)
    if None in (start, middle, end) or not start < middle < end:
        return None
    if sum(bool(re.search(r"^interg", r[1], re.I)) for r in rows) < 2:
        return None
    top = rows[start][0]
    heads = sorted((x0 + (x1 - x0) * (m.start() + m.end()) / 2 / len(text),
                    int(m.group(1)))
                   for x0, x1, y, _, text in items if y < top and x1 > .3
                   and y > top - .14 for m in YEARS.finditer(text))
    rows_used = rows[start:end + 3]
    counts = [len(r[2]) for r in rows_used]
    size = max(set(c for c in counts if c), key=counts.count, default=0)
    if size < 3:
        return None
    edges = column_edges(rows_used, size)
    # Past years, then the budget year two or three times: requested or
    # proposed, and last the adopted budget. The headings must agree.
    usual = [year - 2, year - 1] + [year] * (size - 2)
    seen = {}
    for x, y in heads:
        nearest = min(range(size), key=lambda i: abs(edges[i] - .035 - x))
        seen[nearest] = y
    if len(seen) == size:
        order = [seen[i] for i in range(size)]
    elif assume or sum(usual[i] == y for i, y in seen.items()) >= 2:
        order = usual               # the reader missed a heading or two
    else:
        return {"years": None, "size": size, "heads": heads}
    if order[-1] != year or order != sorted(order):
        return {"years": None, "size": size, "heads": heads}
    years = {i: (y, "actual") for i, y in enumerate(order) if y < year}
    years[size - 1] = (year, "adopted_budget")
    cells = {}
    for i, (_, label, found) in enumerate(rows_used):
        spot = start + i
        if re.search(r"^minus|percent|transfers:?$", label, re.I) \
                and spot not in (middle, end):
            continue
        if spot < middle:
            part, name = "spending", match(label, SPENT) or label
        elif spot == middle:
            part, name = "spending", "Total"
        elif spot < end:
            part, name = "income", match(label, INCOME) or label
        elif spot == end:
            part, name = "income", "Total"
        elif re.search(RESERVE, label, re.I):
            part, name = "reserve", "Balance forward"
        else:
            continue
        for c, v in place(found, edges).items():
            if c in years:
                cells[(part, name, c)] = v
    return {"years": years, "cells": cells}


def read_schedule(items: list) -> Optional[dict]:
    """{(purpose, kind): value}"""
    rows = rows_of(items)
    names = [match(r[1], PURPOSES) for r in rows]
    end = next((i for i, r in enumerate(rows) if re.search(
        r"^total (disb|expend)", r[1], re.I) and i > 3), None)
    if end is None or len({n for n in names[:end] if n}) < 6:
        return None
    start = next(i for i, n in enumerate(names) if n)
    used = rows[start:end + 1]
    edges = column_edges(used, 5)
    if edges is None:           # one column left blank all the way down
        top = rows[start][0]
        heads = []
        for pattern in (r"operating", r"capital", r"debt", r"other", r"total"):
            hits = [x1 for x0, x1, y, _, t in items if top - .1 < y < top
                    and x0 > .25 and re.search(pattern, t, re.I)]
            heads.append(max(hits) if hits else None)
        if None in heads:
            return None
        edges = heads
    grid = {}
    for _, label, found in used:
        if re.search(r"^total gov|^total bus", label, re.I):
            continue                    # a subtotal
        name = match(label, PURPOSES) or label
        if re.search(r"^total (disb|expend)", label, re.I):
            name = "Total"
        for c, v in place(found, edges).items():
            grid[(name, KINDS[c])] = v
    return grid


def read_cover(items: list) -> Optional[dict]:
    """{"funds": {(fund, kind): value}, "valuation": ..., "principal": ...}"""
    rows = rows_of(items)
    start = next((i for i, r in enumerate(rows) if re.search(
        r"real property tax\w* req|amount of personal", r[1], re.I)), None)
    end = next((i for i, r in enumerate(rows)
                if re.search(r"^total all|^total\b(?! cert| bond)", r[1], re.I)
                and start is not None and i > start), None)
    if start is None or end is None:
        return None
    top = rows[start][0]
    heads = {}
    for kind, pattern in (("bonds", r"bonds"), ("other", r"other purp"),
                          ("total", r"^total$")):
        hits = [(x0 + x1) / 2 for x0, x1, y, _, t in items
                if abs(y - top) < .05 and x0 > .3
                and re.search(pattern, t.strip(), re.I)]
        if hits:
            heads[kind] = hits[-1]
    used = [r for r in rows[start + 1:end + 1]
            if not re.search(r"property tax req", r[1], re.I)]
    edges = column_edges(used, 3)
    if edges is None:
        if len(heads) < 3:
            return None
        edges = [heads[k] + .04 for k in ("bonds", "other", "total")]
    funds = {}
    for i, (_, label, found) in enumerate(used):
        name = "Total" if i == len(used) - 1 else label
        for c, v in place(found, edges).items():
            key = (name, ("bonds", "other", "total")[c])
            funds[key] = funds.get(key, 0.0) + v
    out = {"funds": funds}
    for name, pattern in (("valuation", r"certified val"),
                          ("principal", r"^principal$"),
                          ("interest", r"^interest$"),
                          ("debt", r"bonded indebt")):
        for x0, x1, y, _, text in items:
            if y <= rows[end][0] or not re.search(pattern, clean(
                    re.sub(MONEY, " ", text)), re.I) or "as of" in text:
                continue
            near = [(m, a) for a, b, y2, _, t in items if abs(y2 - y) < .008
                    and b > x0 for m in MONEY.findall(t) if a >= x0]
            if near:
                out[name] = to_number(max(near, key=lambda n: n[1])[0])
    return out


# ---- Testing ----------------------------------------------------------------------

def off(a: Optional[float], b: Optional[float], slack: float = TOLERANCE):
    return abs((a or 0.0) - (b or 0.0)) > slack


def summary_faults(s: dict) -> list:
    out, cells = [], s["cells"]
    order = sorted(s["years"])
    for c in order:
        tag = str(s["years"][c][0])
        for part in ("spending", "income"):
            total = cells.get((part, "Total", c))
            added = sum(v for (p, n, k), v in cells.items()
                        if p == part and k == c and n != "Total")
            if total is None or off(total, added, 3):
                out.append(f"{part} {tag}")
        if off(cells.get(("reserve", "Balance forward", c)),
               cells.get(("income", "Total", c), 0)
               - cells.get(("spending", "Total", c), 0), 3):
            out.append(f"reserve {tag}")
    return out


def summary_warnings(s: dict) -> list:
    """The county's own figures disagree; not a sign of misreading."""
    out, cells = [], s["cells"]
    order = sorted(s["years"])
    for a, b in zip(order, order[1:]):
        if off(cells.get(("reserve", "Balance forward", a)),
               cells.get(("income", "Beginning balance", b)), 3):
            out.append(f"carryover into {s['years'][b][0]}")
    for c in order:
        if off(cells.get(("spending", "Transfers out", c)),
               cells.get(("income", "Transfers in", c)), 3):
            out.append(f"transfers {s['years'][c][0]}")
    return out


def schedule_differences(g: dict) -> tuple:
    names = {n for n, _ in g}
    get = lambda n, k: g.get((n, k), 0.0)
    rows = {n: get(n, "total") - sum(get(n, k) for k in KINDS[:4])
            for n in names}
    cols = {k: get("Total", k) - sum(get(n, k) for n in names if n != "Total")
            for k in KINDS}
    return rows, cols


def schedule_faults(g: dict) -> list:
    rows, cols = schedule_differences(g)
    return [f"row {n}" for n, d in sorted(rows.items()) if abs(d) > 3] + \
           [f"column {k}" for k, d in cols.items() if abs(d) > 3]


def cover_faults(c: dict) -> list:
    f = c["funds"]
    names = {n for n, _ in f}
    out = []
    for n in sorted(names):
        if off(f.get((n, "total")),
               f.get((n, "bonds"), 0) + f.get((n, "other"), 0), 3):
            out.append(f"row {n}")
    for k in ("bonds", "other", "total"):
        if off(f.get(("Total", k)), sum(
                v for (n, j), v in f.items() if j == k and n != "Total"), 3):
            out.append(f"column {k}")
    if off(c.get("debt"), (c.get("principal") or 0)
           + (c.get("interest") or 0), 3):
        out.append("debt")
    return out


# ---- Repairing ----------------------------------------------------------------------

def repair_schedule(g: dict) -> list:
    """Fix a cell when its row and its column are off by the same amount."""
    fixed = []
    for _ in range(12):
        rows, cols = schedule_differences(g)
        hit = None
        for n, r in rows.items():
            for k, d in cols.items():
                if abs(r) <= 3 or abs(d) <= 3:
                    continue
                if n != "Total" and k != "total" and abs(r - d) <= TOLERANCE:
                    hit = (n, k, r)
                elif n != "Total" and k == "total" and abs(r + d) <= TOLERANCE:
                    hit = (n, k, -r)
                elif n == "Total" and k != "total" and abs(r + d) <= TOLERANCE:
                    hit = (n, k, r)
        if not hit:
            break
        n, k, delta = hit
        old = g.get((n, k))
        g[(n, k)] = round((old or 0.0) + delta, 2)
        fixed.append((n, k, old, g[(n, k)]))
    return fixed


def repair_summary(s: dict) -> list:
    """Fix a total when two independent sums agree on what it must be."""
    fixed, cells = [], s["cells"]
    for c in s["years"]:
        def added(part):
            return round(sum(v for (p, n, k), v in cells.items()
                             if p == part and k == c and n != "Total"), 2)
        spent, income = ("spending", "Total", c), ("income", "Total", c)
        left = ("reserve", "Balance forward", c)
        for key, by_parts, by_others in (
                (spent, added("spending"),
                 cells.get(income, 0) - cells.get(left, 0)),
                (income, added("income"),
                 cells.get(spent, 0) + cells.get(left, 0))):
            if off(cells.get(key), by_parts, 3) and not off(
                    by_parts, by_others, 3):
                fixed.append((*key, cells.get(key), by_parts))
                cells[key] = by_parts
        reserve = round(cells.get(income, 0) - cells.get(spent, 0), 2)
        if off(cells.get(left), reserve, 3) \
                and not off(cells.get(income), added("income"), 3) \
                and not off(cells.get(spent), added("spending"), 3) \
                and not off(reserve, cells.get(
                    ("income", "Beginning balance", c + 1)), 3):
            fixed.append((*left, cells.get(left), reserve))
            cells[left] = reserve
    return fixed


# ---- Combining several readings of one page ----------------------------------------

def summary_score(s: dict, c: int) -> tuple:
    """How badly one column adds up: failed sums, then cents left over."""
    cells = {k: v for k, v in s["cells"].items() if k[2] == c}
    if not cells:
        return 9, 0.0
    left, total = 0.0, {}
    for part in ("spending", "income"):
        total[part] = cells.get((part, "Total", c), 0.0)
        left += abs(total[part] - sum(
            v for (p, n, _), v in cells.items() if p == part and n != "Total"))
    left += abs(total["income"] - total["spending"]
                - cells.get(("reserve", "Balance forward", c), 0.0))
    return (len(summary_faults({"years": {c: s["years"][c]},
                                "cells": cells})), round(left, 2))


def schedule_score(g: dict) -> tuple:
    rows, cols = schedule_differences(g)
    return (len(schedule_faults(g)), round(
        sum(map(abs, rows.values())) + sum(map(abs, cols.values())), 2))


def cover_score(c: dict) -> tuple:
    f = c["funds"]
    left = sum(abs(f.get((n, "total"), 0) - f.get((n, "bonds"), 0)
                   - f.get((n, "other"), 0)) for n in {n for n, _ in f})
    left += sum(abs(f.get(("Total", k), 0) - sum(
        v for (n, j), v in f.items() if j == k and n != "Total"))
        for k in ("bonds", "other", "total"))
    return len([x for x in cover_faults(c) if x != "debt"]), round(left, 2)


def fill_cents(cells: dict, others: list, score) -> None:
    """The reader can garble a last digit (12.34 becomes 12.3).

    Use another reading's cents when that brings the sums closer.
    """
    for k, v in list(cells.items()):
        for other in others:
            w = other.get(k)
            if w is None or w == v or abs(w - v) >= .1:
                continue
            before = score()
            cells[k] = w
            if score() < before:
                v = w
            else:
                cells[k] = v


def best_summary(readings: list) -> Optional[dict]:
    """Take each column from the reading whose sums work best."""
    usable = [s for s in readings if s and s["years"]]
    if not usable:
        return None
    size = max(len(s["years"]) for s in usable)
    usable = [s for s in usable if len(s["years"]) == size
              and s["years"] == next(u["years"] for u in usable
                                     if len(u["years"]) == size)]
    out = {"years": usable[0]["years"], "cells": {}}
    for c in out["years"]:
        pick = min(usable, key=lambda s: summary_score(s, c))
        out["cells"].update({k: v for k, v in pick["cells"].items()
                             if k[2] == c})
        fill_cents(out["cells"], [s["cells"] for s in usable],
                   lambda: summary_score(out, c))
    return out


def best_schedule(readings: list) -> Optional[dict]:
    """Best whole reading, then swap in single rows that add up better."""
    usable = [dict(g) for g in readings if g]
    if not usable:
        return None
    pick = min(usable, key=schedule_score)
    for other in usable:
        for n in sorted({n for n, _ in pick}):
            trial = {k: v for k, v in pick.items() if k[0] != n}
            trial.update({k: v for k, v in other.items() if k[0] == n})
            if schedule_score(trial) < schedule_score(pick):
                pick = trial
    fill_cents(pick, usable, lambda: schedule_score(pick))
    return {"grid": pick}


def best_cover(readings: list) -> Optional[dict]:
    usable = [c for c in readings if c and c["funds"]]
    if not usable:
        return None
    pick = dict(min(usable, key=cover_score))
    pick["funds"] = dict(pick["funds"])
    fill_cents(pick["funds"], [c["funds"] for c in usable],
               lambda: cover_score(pick))
    # A smudged last digit makes "3,586,135,952" look like 3,586,135.95.
    pick["valuation"] = max(c.get("valuation") or 0 for c in usable)
    if "debt" in cover_faults(pick) or not pick.get("debt"):
        for other in usable:
            if "debt" not in cover_faults(other) and other.get("debt"):
                pick.update({k: other.get(k) for k in
                             ("principal", "interest", "debt")})
    return pick


# ---- One filing ---------------------------------------------------------------------

def page_readings(stem: str, page: int) -> list:
    """The same page read up to three ways: PDF text, then two scan readings."""
    root = Path(__file__).resolve().parent
    out = []
    if stem not in BAD_TEXT:
        text = pages_from_text(root.parent / "pdf_cache" / f"{stem}.pdf", page)
        if page in text:
            out.append(text[page])
    for dpi in (200, 300):
        scan = pages_from_scan(root / "scan_text" / f"{stem}.{page}.{dpi}.tsv")
        out += list(scan.values())
    return out


def read_filing(r: dict) -> dict:
    stem = r["file"][:-4]
    cover = best_cover([read_cover(i) for i in page_readings(
        stem, int(r["cover_page"]))])
    summary = best_summary([
        read_summary(i, YEAR, stem in HEADINGS_SEEN)
        for i in page_readings(stem, int(r["summary_page"]))])
    schedule = best_schedule([read_schedule(i) for i in page_readings(
        stem, int(r["schedule_page"]))])
    if summary is None:
        summary = {"years": {}, "cells": {}}
    for (part, old), new in MERGED.get(stem, {}).items():
        summary["cells"] = {
            (p, new if (p, n) == (part, old) else n, c): v
            for (p, n, c), v in summary["cells"].items()}
    for f in r["fixes"]:
        amount = float(f["amount"])
        if f["table"] == "schedule":
            schedule["grid"][(f["item"], f["column"])] = amount
        elif f["table"] == "property tax":
            cover["funds"][(f["item"], f["column"])] = amount
        elif f["table"] == "cover":
            cover[f["item"]] = amount
        else:
            year = int(f["column"])
            c = next((c for c, y in summary["years"].items()
                      if y[0] == year), None)
            if c is None:
                c = year - YEAR + 2
                summary["years"][c] = (year, "adopted_budget"
                                       if year == YEAR else "actual")
            summary["cells"][(f["table"], f["item"], c)] = amount
    summary["repairs"] = repair_summary(summary)
    schedule["repairs"] = repair_schedule(schedule["grid"])
    return {"cover": cover, "summary": summary, "schedule": schedule,
            "faults": filing_faults(cover, summary, schedule),
            "warnings": filing_warnings(cover, summary, schedule)}


def adopted(summary: dict, part: str, item: str) -> float:
    c = max(summary["years"], default=0)
    return summary["cells"].get((part, item, c), 0.0)


def filing_faults(cover: dict, summary: dict, schedule: dict) -> dict:
    """Sums that fail within one table."""
    return {k: v for k, v in (
        ("cover", cover_faults(cover)),
        ("summary", summary_faults(summary) or
         ([] if summary["cells"] else ["not found"])),
        ("schedule", schedule_faults(schedule["grid"]))) if v}


def filing_warnings(cover: dict, summary: dict, schedule: dict) -> list:
    """Two of the county's own tables disagree."""
    out = summary_warnings(summary)
    grid = schedule["grid"]
    operating = sum(adopted(summary, "spending", n) for n in (
        "Personal services", "Operating expenses", "Supplies and materials",
        "Equipment rental"))
    for name, a, b in (
            ("total spending", grid.get(("Total", "total")),
             adopted(summary, "spending", "Total")),
            ("operating", grid.get(("Total", "operating")), operating),
            ("capital", grid.get(("Total", "capital")),
             adopted(summary, "spending", "Capital outlay")),
            ("debt service", grid.get(("Total", "debt_service")),
             adopted(summary, "spending", "Debt service"))):
        if off(a, b, 5):
            out.append(f"{name}: schedule {a or 0:,.2f}, summary {b:,.2f}")
    tax = cover["funds"].get(("Total", "total"))
    if off(tax, adopted(summary, "income", "Property tax"), 5):
        out.append(f"property tax: cover {tax or 0:,.2f}, summary "
                   f"{adopted(summary, 'income', 'Property tax'):,.2f}")
    return out


def main() -> None:
    root = Path(__file__).resolve().parent
    with open(root / "filing_list.csv", newline="", encoding="utf-8") as f:
        listed = list(csv.DictReader(f))
    fixes = defaultdict(list)
    with open(root / "claude_corrections.csv", newline="",
              encoding="utf-8") as f:
        for c in csv.DictReader(f):
            fixes[c["file"]].append(c)
    for r in listed:
        r["fixes"] = fixes[r["file"][:-4]]
    with ProcessPoolExecutor() as pool:
        filings = list(pool.map(read_filing, listed, chunksize=4))
    detail, status = [], []
    for r, filing in zip(listed, filings):
        faults = filing["faults"]

        def add(year, kind, table, item, category, amount, page, ok):
            if amount:
                detail.append([r["county_name"], r["county_name"],
                               f"{YEAR}-{YEAR + 1}", f"{year}-{year + 1}",
                               kind, table, item, category, amount,
                               "yes" if ok else "no", page])
        summary = filing["summary"]
        for (part, item, c), v in sorted(summary["cells"].items(),
                                         key=lambda i: i[0][2]):
            year, kind = summary["years"][c]
            failed = [t for t in faults.get("summary", [])
                      if t.endswith(f" {year}") or t == "not found"]
            add(year, kind, {"income": "receipts", "reserve": "receipts",
                             "spending": "spending_by_type"}[part],
                "Total resources available"
                if (part, item) == ("income", "Total") else item, "", v,
                r["summary_page"], not failed)
        for (item, kind), v in filing["schedule"]["grid"].items():
            add(YEAR, "adopted_budget", "spending", item, kind, v,
                r["schedule_page"], "schedule" not in faults)
        cover = filing["cover"]
        for (fund, kind), v in cover["funds"].items():
            add(YEAR, "adopted_budget", "property_tax_by_fund",
                FUND_NAMES.get(fund, fund.rstrip(" -")), kind, v,
                r["cover_page"], not [t for t in faults.get("cover", [])
                                      if t != "debt"])
        for item in ("valuation", "principal", "interest", "debt"):
            add(YEAR, "adopted_budget", "cover", item, "", cover.get(item),
                r["cover_page"], item == "valuation"
                or "debt" not in faults.get("cover", []))
        filed = [cover["funds"].get(("Total", "total"), 0.0),
                 cover.get("valuation") or 0.0, cover.get("debt") or 0.0,
                 adopted(summary, "income", "Total"),
                 adopted(summary, "spending", "Total")]
        state = [float(r[k] or 0) for k in (
            "state_tax", "state_valuation", "state_debt", "state_resources",
            "state_spending")]
        differ = [n for n, a, b in zip(
            ("tax", "valuation", "debt", "resources", "spending"),
            filed, state) if off(a, b, 2)]
        status.append([r["county_name"], r["filing_status"],
                       r["amended"], r["crossed_out_pages"],
                       len(summary["repairs"])
                       + len(filing["schedule"]["repairs"]),
                       len(r["fixes"]), "; ".join(differ) or "all match",
                       *filed, *state,
                       "; ".join(f"{k}: {', '.join(v)}"
                                 for k, v in faults.items()),
                       "; ".join(filing["warnings"]), r["report_link"]])
    names = ["tax", "valuation", "debt", "resources", "spending"]
    for file, head, rows in (
        ("county_detail.csv", ["county_name", "subdivision_name",
                               "filing_year", "budget_year", "column", "table",
                               "item", "category", "amount", "totals_agree",
                               "pdf_page"], detail),
        ("filings.csv", ["county_name", "state_record", "amended", "crossed_out_pages",
                         "cells_repaired", "cells_entered_by_claude",
                         "differs_from_state",
                         *(f"filed_{n}" for n in names),
                         *(f"state_{n}" for n in names), "problems",
                         "county_tables_disagree", "report_link"], status)):
        with open(root / file, "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerows([head] + rows)
    print(f"{len(status)} filings, {len(detail):,} figures")
    print("against the state:", dict(Counter(s[6] for s in status)))
    for s in status:
        if s[6] != "all match" or s[17]:
            print(f"  {s[0]:18} {s[6]:28} {s[17]}")
            for n, a, b in zip(names, s[7:12], s[12:17]):
                if off(a, b, 2):
                    print(f"      {n:10} filed {a:>18,.2f}  state {b:>18,.2f}")
    for s in status:
        if s[18]:
            print(f"  {s[0]:18} warns: {s[18]}")


if __name__ == "__main__":
    main()
