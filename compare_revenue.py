#!/usr/bin/env python3
"""
Compare the Auditor's budget data with the Department of Revenue's records.

The two agencies collect independently: governments send budgets to the
Auditor, and county officials certify taxes levied to Revenue. A government in
one list and not the other, or with different numbers, is worth a look.

Reads:
    revenue/taxsubdiv_allcnty_compvtr_2024-2025.xlsx    every taxing subdivision
    revenue/histvt_subdiv_State_93cnties_2015-2025.xlsx totals since 2015
    nebraska_budgets_checked.csv                        run validate_budgets.py first
    raw/snapshots/<date>/2025-2026.csv                  newest dated snapshot

Writes, in validation/:
    revenue_comparison.csv          one row per government per tax year
    revenue_county_valuations.csv   county valuations, 2015 on
    revenue_statewide_taxes.csv     statewide property tax by type, 2015 on

Tax year N is fiscal year N to N+1. The Auditor holds the tax a government
*requested*; Revenue holds the tax *levied*. Small differences are normal.

Usage:
    python3 compare_revenue.py
"""

import csv
import difflib
import re
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter, defaultdict
from pathlib import Path
from typing import Optional

from validate_budgets import CHECKED, OUT_DIR, TYPE_ALIASES, num, ratio

LIST_XLSX = Path("revenue/taxsubdiv_allcnty_compvtr_2024-2025.xlsx")
HISTORY_XLSX = Path("revenue/histvt_subdiv_State_93cnties_2015-2025.xlsx")
SNAPSHOTS = Path("raw/snapshots")

NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
REL = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"

# Revenue subdivision type -> Auditor type
TYPES = {
    "COUNTY": "Counties", "CITY OR VILLAGE": "Cities and Villages",
    "FIRE DIST.": "Fire Districts", "TOWNSHIP": "Townships",
    "NAT. RESOURCE DIST.": "Natural Resources Districts",
    "ED. SERV. UNIT": "ESUs", "COMMUNITY COLLEGE": "Community Colleges",
    "SCHOOL CLASS 1-5": "School Districts", "SCHOOL BOND": "School Districts",
    "SCHOOL CLASS 0": "Learning Community",
}
# First two digits of Revenue's code for miscellaneous districts
MISC_TYPES = {
    "11": "Airport Authorities", "12": "Airport Authorities",
    "13": "Agricultural Societies", "17": "Cemetery Districts",
    "21": "Historical Societies", "22": "Health Care Facilities",
    "23": "County library levy", "30": "Road Improvement Districts",
    "33": "Sanitary Improvement Districts",
    "39": "Community Redevelopment Author",
}
ONE_PER_COUNTY = {"Counties", "Agricultural Societies", "Historical Societies"}
CODED = {"Fire Districts", "School Districts", "Natural Resources Districts",
         "ESUs", "Community Colleges", "Learning Community"}

GENERIC = set("""RURAL FIRE DISTRICT DIST PROTECTION PREVENTION VOLUNTEER AND
    AMBULANCE PUBLIC SCHOOL SCHOOLS COMMUNITY CONSOLIDATED COUNTY CNTY CO TNSP
    TOWNSHIP CEMETERY AIRPORT AUTHORITY AUTH MUNICIPAL REGIONAL HOSPITAL
    MEMORIAL NRD COLLEGE EDUCATIONAL SERVICE SERVICES UNIT ESU SID CITY
    VILLAGE OF THE CRA COMM REDVLP REDEVELP REDEVEL REDEVELPMNT REDEVLPMNT
    REDEVELOPMENT UNIFIED FD ROAD IMPROVEMENT PRECINCT""".split())
ABBREVIATIONS = {"ST": "SAINT", "MT": "MOUNT", "FT": "FORT", "N": "NORTH",
                 "S": "SOUTH", "E": "EAST", "W": "WEST", "NEBR": "NEBRASKA"}


# ── Reading ────────────────────────────────────────────────────────────────

def read_xlsx(path: Path) -> dict:
    """{sheet name: {row number: {column letters: text}}}"""
    book = zipfile.ZipFile(path)
    shared = [
        "".join(t.text or "" for t in item.iter(NS + "t"))
        for item in ET.fromstring(book.read("xl/sharedStrings.xml"))]
    targets = {r.get("Id"): r.get("Target") for r in
               ET.fromstring(book.read("xl/_rels/workbook.xml.rels"))}
    sheets = {}
    for sheet in ET.fromstring(book.read("xl/workbook.xml")).iter(NS + "sheet"):
        target = targets[sheet.get(REL)].lstrip("/")
        if not target.startswith("xl/"):
            target = "xl/" + target
        rows = {}
        for row in ET.fromstring(book.read(target)).iter(NS + "row"):
            cells = {}
            for cell in row:
                value = cell.find(NS + "v")
                if value is None or value.text is None:
                    continue
                text = value.text
                if cell.get("t") == "s":
                    text = shared[int(text)]
                cells[re.match("[A-Z]+", cell.get("r")).group()] = text
            rows[int(row.get("r"))] = cells
        sheets[sheet.get("name")] = rows
    return sheets


def read_snapshot(path: Path) -> list:
    """Read a raw state file, which has one column per government."""
    with open(path, newline="", encoding="utf-8") as f:
        table = {r[0].strip(): [v.strip() for v in r[1:]]
                 for r in csv.reader(f) if r}
    labels = {"county_name": "County Name",
              "subdivision_type": "Type of Subdivision",
              "subdivision_name": "Name of Subdivision",
              "valuation": "Valuation",
              "total_property_tax": "Total Property Tax Request"}
    names = table[labels["subdivision_name"]]
    return [{k: table[v][i] if i < len(table[v]) else ""
             for k, v in labels.items()}
            for i, name in enumerate(names) if name]


def apply_corrections(rows: list) -> int:
    """Use values already checked against the filing in the newest year."""
    index = {(r["county_name"], r["subdivision_type"], r["subdivision_name"]):
             r for r in rows}
    done = 0
    with open(OUT_DIR / "corrections.csv", newline="", encoding="utf-8") as f:
        for c in csv.DictReader(f):
            row = index.get((c["county_name"], c["subdivision_type"],
                             c["subdivision_name"]))
            if c["fiscal_year"] != "2025-2026" or row is None \
                    or c["field"] not in row:
                continue
            if num(row[c["field"]]) != num(c["original_value"]):
                raise SystemExit(f"Snapshot changed since correction: {c}")
            row[c["field"]] = c["corrected_value"]
            done += 1
    return done


def township_key(name: str) -> str:
    """Revenue lists a township's village and rural parts separately."""
    number = re.match(r"TNSP (\d+)", name)
    if number:
        return number.group(1)
    if " TNSP" in name:
        name = name.split(" TNSP")[0]
        return "EXETER FAIRMONT" if name in ("EXETER", "FAIRMONT") else name
    return re.sub(r" VIL(LAGE)? CONNECTION$", "", name)


def shared_code_key(groups: dict, kind: str, code: str, name: str) -> tuple:
    """Join a district's pieces in several counties, which share a code.

    A few codes cover two different districts, so names must also agree.
    """
    mine = set(words(name, kind, "")[0])
    for key in groups:
        if key[:2] == (kind, code):
            theirs = set(key[2].split())
            alike = difflib.SequenceMatcher(
                None, " ".join(sorted(mine)), key[2]).ratio()
            if mine <= theirs or theirs <= mine or alike > 0.8:
                return key
    return kind, code, " ".join(sorted(mine))


def read_revenue(columns: tuple) -> list:
    """Combine Revenue's per-county rows into one record per government."""
    county_c, type_c, name_c, code_c, unified_c, value_c, tax_c = columns
    rows = next(iter(read_xlsx(LIST_XLSX).values()))
    groups = {}
    for number, row in rows.items():
        if number < 6 or not row.get(name_c):
            continue
        county = row[county_c].title().replace("Mcpherson", "McPherson")
        name, code = " ".join(row[name_c].split()), row.get(code_c, "")
        kind = TYPES.get(row[type_c]) or \
            MISC_TYPES.get(code[:2], "Miscellaneous Districts")
        if kind == "Cities and Villages":
            key = (kind, name)
        elif kind == "School Districts":
            # Unified systems file one budget. 00-9000 is the Learning
            # Community, whose member districts file their own.
            unified = row.get(unified_c, "")
            key = (kind, unified if unified not in ("", "00-9000") else code)
        elif kind == "Townships":
            key = (kind, county, township_key(name))
        elif "LANCASTER CORRCTNL" in name:
            key = (kind, "LANCASTER CORRECTIONAL")
        elif name == "SID 3" and county in ("Cass", "Saunders"):
            key = (kind, "SAUNDERS SID 3")
        elif county in ("Cass", "Saunders") and re.match(r"SID 9\b", name):
            key = (kind, "CASS SID 9")
        elif "JOHNSON LAKE" in name:    # one SID in Dawson and Gosper counties
            key = (kind, "JOHNSON LAKE")
        elif kind == "Fire Districts":
            key = shared_code_key(groups, kind, code, name)
        elif kind in CODED:
            key = (kind, code)
        elif row[type_c] == "MISC. DIST." and code[-2:] != "00" \
                and code != "6002":
            key = shared_code_key(groups, kind, code, name)
        else:
            key = (kind, county, name)
        g = groups.setdefault(key, {
            "type": kind, "code": code, "names": [], "counties": [],
            "value": 0.0, "tax": 0.0})
        # Bond lines, village connections, and the city half of Lancaster's
        # jail levy are extra levies, not extra territory; add only their tax.
        if row[type_c] != "SCHOOL BOND" and "CONNECTION" not in name \
                and "CORRCTNL CITY" not in name:
            g["value"] += num(row.get(value_c, "")) or 0
            if name not in g["names"]:
                g["names"].append(name)
        if county not in g["counties"]:
            g["counties"].append(county)
        g["tax"] += num(row.get(tax_c, "")) or 0
    for key, g in groups.items():
        if key[0] == "Townships" and key[2] not in g["names"]:
            g["names"].insert(0, key[2])
    return [g for g in groups.values() if g["names"]]


# ── Matching ───────────────────────────────────────────────────────────────

def words(name: str, kind: str, county: str) -> tuple:
    """(distinctive words, numbers) in a government's name."""
    text = name.upper().replace("'", "")
    if kind == "Townships":
        text = re.sub(r" TOWNSHIP\b.*$", "", text)
    text = re.sub(r"\([^)]*\)", " ", text)
    tokens = [ABBREVIATIONS.get(t, t) for t in re.findall(r"[A-Z]+|\d+", text)]
    numbers = [t.lstrip("0") for t in tokens if t.isdigit()]
    core = [t for t in tokens if not t.isdigit()]
    if kind != "Cities and Villages":
        trimmed = [t for t in core if t not in GENERIC]
        core = trimmed or core
    return core, numbers


def likeness(auditor: dict, revenue: dict) -> float:
    """0 to 1: how alike two names are."""
    kind = revenue["type"]
    if kind in ONE_PER_COUNTY:
        return 1.0
    a, a_nums = words(auditor["name"], kind, auditor["county"])
    best = 0.0
    for name in revenue["names"]:
        r, r_nums = words(name, kind, revenue["counties"][0])
        if kind in ("Sanitary Improvement Districts", "ESUs",
                    "Road Improvement Districts") and (a_nums or r_nums):
            score = 1.0 if a_nums[-1:] == r_nums[:1] else 0.0
        elif kind == "Townships" and name.isdigit():
            score = 1.0 if re.search(
                rf" TOWNSHIP {name}\b", auditor["name"].upper()) else 0.0
        elif "".join(a) == "".join(r):
            score = 1.0
        elif a and r and (set(a) <= set(r) or set(r) <= set(a)):
            score = 0.9
        else:
            score = difflib.SequenceMatcher(
                None, "".join(a), "".join(r)).ratio()
        best = max(best, score)
    return best


def gap(a: Optional[float], b: float) -> Optional[float]:
    """Auditor relative to Revenue, as a percentage."""
    return None if not a or not b else 100 * (a - b) / b


def near(auditor: dict, revenue: dict) -> bool:
    county = auditor["county"]
    return county == "Multiple Counties" or \
        county.replace(" County", "") in revenue["counties"]


def match(auditor: list, revenue: list) -> list:
    """Pair governments one to one. Returns (auditor, revenue, method)."""
    pairs, used_a, used_r = [], set(), set()

    def claim(options: list, method: str) -> None:
        for _, _, i, j in sorted(options, key=lambda o: o[:2]):
            if i not in used_a and j not in used_r:
                used_a.add(i)
                used_r.add(j)
                pairs.append((auditor[i], revenue[j], method))

    by_name = []
    for i, a in enumerate(auditor):
        for j, r in enumerate(revenue):
            if a["type"] == r["type"] and near(a, r):
                like = likeness(a, r)
                if like >= 0.8:
                    off = gap(a["value"], r["value"])
                    by_name.append(
                        (-like, 1e9 if off is None else abs(off), i, j))
    claim(by_name, "name")

    # Leftovers whose valuation agrees almost exactly are probably the same
    # government under another name. Marked so a person can confirm.
    by_value = []
    for i, a in enumerate(auditor):
        for j, r in enumerate(revenue):
            if i in used_a or j in used_r or not near(a, r):
                continue
            off = gap(a["value"], r["value"])
            if off is None or abs(off) > 0.5:
                continue
            misc = not {a["type"], r["type"]} & set(TYPES.values())
            if a["type"] == r["type"] or misc:
                by_value.append((-likeness(a, r), abs(off), i, j))
    claim(by_value, "valuation")

    pairs += [(a, None, "") for i, a in enumerate(auditor) if i not in used_a]
    pairs += [(None, r, "") for j, r in enumerate(revenue) if j not in used_r]
    return pairs


def fold_shared_levies(pairs: list) -> list:
    """Join levies that one agency lists alone and the other inside a parent.

    Revenue counts some airport and redevelopment levies as part of the city's.
    Counties budget for some levies (library, ambulance, bonds) that Revenue
    lists alone. Joined only when that brings the parent's taxes within 1%.
    """
    result = list(pairs)
    for a, r, method in pairs:
        if not (a and r and a["tax"] and r["tax"]):
            continue
        if a["type"] == "Cities and Villages":
            loose = [p for p in result if p[1] is None and p[0]["tax"]
                     and p[0]["type"] in ("Airport Authorities",
                                          "Community Redevelopment Author")
                     and p[0]["county"] == a["county"]
                     and p[0]["value"] and a["value"]
                     and ratio(p[0]["value"], a["value"]) < 1.005]
            side, label = 0, "levied_through_city"
        elif a["type"] == "Counties":
            loose = [p for p in result if p[0] is None and p[1]["tax"]
                     and p[1]["counties"] == r["counties"]
                     and re.search(r"COUNTY|LIBRARY|AMBULANCE|HOSPITAL BOND"
                                   r"|BOOKMOBILE", p[1]["names"][0])]
            side, label = 1, "part_of_county_budget"
        else:
            continue
        extra = sum(p[side]["tax"] for p in loose)
        ours = a["tax"] + (extra if side == 0 else 0)
        theirs = r["tax"] + (extra if side == 1 else 0)
        if loose and abs(gap(ours, theirs)) <= 1:
            for p in loose:
                result[result.index(p)] = (p[0], p[1], label)
            result[result.index((a, r, method))] = (
                dict(a, tax=ours), dict(r, tax=theirs), method)
    return result


def finding(a: Optional[dict], r: Optional[dict], method: str) -> str:
    if method in ("levied_through_city", "part_of_county_budget"):
        return method
    if r is None:
        return "auditor_only_with_tax" if a["tax"] else "auditor_only_no_tax"
    if a is None:
        return "revenue_only" if r["tax"] else "revenue_only_no_tax"
    if r["tax"] and not a["tax"]:
        return "auditor_missing_tax"
    if r["value"] and not a["value"]:
        return "auditor_missing_valuation"
    value, tax = gap(a["value"], r["value"]), gap(a["tax"], r["tax"])
    big_value = value is not None and abs(value) > 5
    big_tax = tax is not None and abs(tax) > 10 and \
        abs(a["tax"] - r["tax"]) > 1000
    if big_value and big_tax:
        return "both_differ"
    if big_value:
        return "valuation_differs"
    if big_tax or (a["tax"] and not r["tax"]):
        return "tax_differs"
    return "agrees"


# ── Reports ────────────────────────────────────────────────────────────────

def prepare(rows: list) -> list:
    return [{
        "county": r["county_name"],
        "type": "Learning Community"
                if r["subdivision_name"].startswith("Learning Community")
                else TYPE_ALIASES.get(r["subdivision_type"],
                                      r["subdivision_type"]),
        "name": r["subdivision_name"],
        "value": num(r["valuation"]), "tax": num(r["total_property_tax"]),
    } for r in rows]


def compare_governments(years: dict) -> None:
    columns = {2024: ("C", "D", "E", "F", "G", "J", "K"),
               2025: ("N", "O", "P", "Q", "R", "U", "V")}
    header = ["tax_year", "finding", "subdivision_type", "county_name",
              "auditor_name", "revenue_name", "matched_on",
              "auditor_valuation", "revenue_valuation", "valuation_diff_pct",
              "auditor_tax_requested", "revenue_tax_levied", "tax_diff_pct"]
    out = []
    for year, cols in columns.items():
        pairs = fold_shared_levies(
            match(prepare(years[year]), read_revenue(cols)))
        tally = defaultdict(Counter)
        for a, r, method in pairs:
            kind = (a or r)["type"]
            result = finding(a, r, method)
            tally[kind][result] += 1
            county = a["county"] if a else "; ".join(
                c + " County" for c in r["counties"])
            v = gap(a["value"], r["value"]) if a and r else None
            t = gap(a["tax"], r["tax"]) if a and r else None
            out.append([
                year, result, kind, county, a["name"] if a else "",
                " / ".join(r["names"]) if r else "", method,
                a["value"] if a else "", r["value"] if r else "",
                "" if v is None else round(v, 2),
                a["tax"] if a else "", round(r["tax"], 2) if r else "",
                "" if t is None else round(t, 2)])
        print(f"\nTax year {year}")
        total = sum(tally.values(), Counter())
        for kind in sorted(tally):
            print(f"  {kind:32}", dict(tally[kind].most_common()))
        print("  TOTAL", dict(total.most_common()))
    out.sort(key=lambda r: [str(x) for x in r[:5]])
    with open(OUT_DIR / "revenue_comparison.csv", "w", newline="",
              encoding="utf-8") as f:
        csv.writer(f).writerows([header] + out)


def compare_history(years: dict) -> None:
    sheets = read_xlsx(HISTORY_XLSX)
    auditor = {(r["county_name"].upper(), y): num(r["valuation"])
               for y, rows in years.items() for r in rows
               if r["subdivision_type"] == "Counties"}
    out = []
    for name, rows in sheets.items():
        if name == "state":
            continue
        county = rows[2]["B"].strip()
        for n in range(8, 19):
            year, value = int(rows[n]["A"]), float(rows[n]["B"])
            ours = auditor.get((county + " COUNTY", year))
            off = gap(ours, value)
            out.append([county.title(), f"{year}-{year+1}", ours, value,
                        "" if off is None else round(off, 3)])
    with open(OUT_DIR / "revenue_county_valuations.csv", "w", newline="",
              encoding="utf-8") as f:
        csv.writer(f).writerows([["county", "fiscal_year", "auditor_valuation",
                                  "revenue_valuation", "diff_pct"]] + out)
    known = [r for r in out if r[4] != ""]
    print(f"\nCounty valuations 2015-2025: {len(out)} pairs, "
          f"{len(out) - len(known)} without a comparison")
    for limit in (0.1, 1, 2, 5):
        print(f"  within {limit}%: {sum(abs(r[4]) <= limit for r in known)}")
    for r in sorted(known, key=lambda r: -abs(r[4]))[:15]:
        print("   ", r)

    state = sheets["state"]
    columns = {"B": "Counties", "D": "Townships", "F": "Cities and Villages",
               "H": "Fire Districts", "J": "Natural Resources Districts",
               "N": "ESUs", "P": "Community Colleges",
               "R": "School Districts"}
    result = []
    for n in range(25, 36):
        year = int(state[n]["A"])
        sums = Counter()
        for r in prepare(years[year]):
            sums[r["type"]] += r["tax"] or 0
        for col, kind in columns.items():
            levied = float(state[n][col])
            result.append([year, kind, round(sums[kind], 2), levied,
                           round(gap(sums[kind], levied), 2)])
    with open(OUT_DIR / "revenue_statewide_taxes.csv", "w", newline="",
              encoding="utf-8") as f:
        csv.writer(f).writerows([["tax_year", "subdivision_type",
                                  "auditor_tax_requested",
                                  "revenue_tax_levied", "diff_pct"]] + result)
    print("\nStatewide tax, Auditor vs Revenue, % difference by tax year")
    for kind in columns.values():
        print(f"  {kind:30}", *[f"{r[4]:7.2f}" for r in result if r[1] == kind])


def main() -> None:
    years = defaultdict(list)
    with open(CHECKED, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            years[int(row["fiscal_year"][:4])].append(row)
    newest = sorted(SNAPSHOTS.glob("*/2025-2026.csv"))[-1]
    years[2025] = read_snapshot(newest)
    print(f"2025-26 from {newest}, "
          f"{apply_corrections(years[2025])} corrections applied")
    compare_governments(years)
    compare_history(years)


if __name__ == "__main__":
    main()
