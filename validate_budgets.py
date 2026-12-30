#!/usr/bin/env python3
"""
Check every government in nebraska_budgets_all.csv, for every year.

Reads (never modifies):
    nebraska_budgets_all.csv      the state's data as downloaded
    validation/corrections.csv    hand-verified fixes, each citing a PDF page
    validation/reviewed.csv       every county filing read by eye, with outcome
    valuation_audit_results.csv   software comparison of county valuations

Writes:
    validation/flags.csv                 one row per suspicious value
    validation/coverage.csv              filings by county, type and year
    nebraska_budgets_checked.csv       corrected data plus status columns

A flag means "look at the filing", not "this is wrong". No flag does not mean
"verified": only values compared with a filing are verified.

Usage:
    python3 validate_budgets.py
    python3 validate_budgets.py --backtest   # would the rules have caught the
                                             # known errors? writes nothing
"""

import csv
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Optional

SOURCE = Path("nebraska_budgets_all.csv")
OUT_DIR = Path("validation")
CORRECTIONS = OUT_DIR / "corrections.csv"
REVIEWED = OUT_DIR / "reviewed.csv"
LEADS = "lead_checks_*.csv"
AUDIT = Path("valuation_audit_results.csv")
FLAGS = OUT_DIR / "flags.csv"
COVERAGE = OUT_DIR / "coverage.csv"
CHECKED = Path("nebraska_budgets_checked.csv")

ID = ["county_name", "subdivision_type", "subdivision_name", "fiscal_year"]
AMOUNTS = [
    "property_tax_bonds", "property_tax_other", "total_property_tax",
    "valuation", "outstanding_debt_principal", "outstanding_debt_interest",
    "outstanding_debt_total", "total_resources_available",
    "total_disbursements", "unused_budget_authority",
]
CORE = ["valuation", "total_property_tax", "total_resources_available",
        "total_disbursements"]

# The state renamed this type in 2012-13; without this every city's history
# breaks in two.
TYPE_ALIASES = {"Municipalities": "Cities and Villages"}

# Governments the state renamed: same filing and amounts under both names.
# Using the newest name for every year keeps each history in one piece.
NAME_ALIASES = {
    ("Gosper County", "Fire Districts",
     "Elwood Rural Fire Protection District"):
        "Gosper County Rural Fire District 1",
    ("Cheyenne County", "Historical Societies",
     "Cheyenne County Historical Society"):
        "Cheyenne County Historical Association",
}

# Links the state broke, restored from its February 2026 file.
LINK_REPAIRS = {
    ("Gordon Rural Fire District", "2025-2026"):
        "https://auditors.nebraska.gov/Budgets_Filed/2026/"
        "Gordon_Rural_Fire_District_B2526.pdf",
}
# The state's links leave out the parentheses in these two file names
for _name, _file, _ends in (
        ("J Precinct Mt Pleasant Cemetery District",
         "J_Precinct_(Mt_Pleasant)", (2018, 2021, 2023, 2024, 2025, 2026)),
        ("Union Lincoln Precinct Cemetery District",
         "Union_(Lincoln_Precinct)", (2022, 2023, 2024, 2025, 2026))):
    for _y in _ends:
        LINK_REPAIRS[_name, f"{_y - 1}-{_y}"] = (
            f"https://auditors.nebraska.gov/Budgets_Filed/{_y}/{_file}"
            f"_Cemetery_District_B{_y - 2001}{_y - 2000}.pdf")

SID = "Sanitary Improvement Districts"

# From 2009-10 through 2016-17 these districts' main property tax was a common
# levy collected by the Learning Community. The Auditor's data omits it, so
# their totals hold only bonds and small levies: far too low, but as recorded.
COMMON_LEVY_YEARS = range(2009, 2017)
COMMON_LEVY_DISTRICTS = {
    "Bellevue Public Schools", "Bennington Public Schools",
    "Douglas County West Community Schools", "Elkhorn Public Schools",
    "Gretna Public Schools", "Millard Public Schools",
    "Omaha Public Schools", "Papillion La Vista Public School",
    "Ralston Public Schools", "Springfield Platteview Community Schools",
    "Westside Community Schools",
}

# How far a value may sit from its neighbouring years before it is flagged,
# as a ratio. Valuations move slowly except in SIDs, which are new
# subdivisions being built out. Budgets and taxes are lumpier.
VALUATION_LIMIT = defaultdict(lambda: 1.5, {"Counties": 1.12, SID: 5.0})
MONEY_LIMIT = defaultdict(lambda: 4.0, {"Counties": 2.0, SID: 10.0})
SEVERE = 5.0
LEVY_LIMIT = 4.0


def num(text: str) -> Optional[float]:
    """Number, or None for blank / NA / N/A. Zero stays zero."""
    try:
        return float(text.replace(",", ""))
    except ValueError:
        return None


def ratio(a: float, b: float) -> float:
    return max(a / b, b / a)


def entity(row: dict) -> tuple:
    kind = TYPE_ALIASES.get(row["subdivision_type"], row["subdivision_type"])
    county, name = row["county_name"], row["subdivision_name"]
    return county, kind, NAME_ALIASES.get((county, kind, name), name)


def start_year(row: dict) -> int:
    return int(row["fiscal_year"][:4])


def fix_link(link: str) -> str:
    """Repair the state's malformed links; blank when there is no PDF."""
    link = link.replace("https:https:", "https:").replace(
        "auditors.nebrask.gov", "auditors.nebraska.gov")
    return link if "/Budgets_Filed" in link else ""


def filing_status(row: dict) -> str:
    if not any(num(row[f]) for f in AMOUNTS):
        return "no_data"
    if row["valuation"] == "NA":       # the state never lists school values here
        core = [f for f in CORE if f != "valuation"]
    else:
        core = CORE
    return "reported" if all(num(row[f]) for f in core) else "partial"


def check_row(row: dict, flag) -> None:
    """Checks that need nothing but the row itself."""
    v = {f: num(row[f]) for f in AMOUNTS}
    for total, parts in (
        ("total_property_tax", ("property_tax_bonds", "property_tax_other")),
        ("outstanding_debt_total",
         ("outstanding_debt_principal", "outstanding_debt_interest")),
    ):
        expected = sum(v[p] or 0 for p in parts)
        if abs(expected - (v[total] or 0)) > 2:
            flag(row, total, "parts_do_not_sum", "high", expected)
    if row["subdivision_name"] in COMMON_LEVY_DISTRICTS and \
            start_year(row) in COMMON_LEVY_YEARS:
        flag(row, "total_property_tax", "common_levy_missing", "high", "")
    spend, have = v["total_disbursements"], v["total_resources_available"]
    if spend is not None and have is not None and spend > have + 2:
        flag(row, "total_disbursements", "spends_more_than_available",
             "high", have)
    if v["valuation"] and v["valuation"] == v["total_property_tax"]:
        flag(row, "valuation", "valuation_equals_tax", "high", "")


def check_history(years: dict, kind: str, flag) -> None:
    """Compare each year with the same government's surrounding years."""
    last = max(years)
    for y, row in years.items():
        if filing_status(row) == "no_data":
            continue
        for field in CORE:
            if row[field] in ("NA", "N/A"):
                continue
            limits = VALUATION_LIMIT if field == "valuation" else MONEY_LIMIT
            limit = limits[kind]
            near = {q: num(years[q][field]) for q in (y-2, y-1, y+1, y+2)
                    if q in years}
            near = {q: n for q, n in near.items() if n}
            before = [near[q] for q in (y-1, y-2) if q in near][:1]
            after = [near[q] for q in (y+1, y+2) if q in near][:1]
            value = num(row[field])

            if not value:
                if len(near) >= 2:
                    mid = statistics.median(near.values())
                    flag(row, field, "zero_or_blank_between_values",
                         "high" if kind != SID else "review", mid)
                continue
            if before and after:
                # Out of line with both sides, in the same direction: a value
                # that jumps and comes back, not one that grows.
                b, a = before[0], after[0]
                if (value > b) == (value > a) and \
                        min(ratio(value, b), ratio(value, a)) > limit:
                    off = min(ratio(value, b), ratio(value, a))
                    flag(row, field, "spike_and_return",
                         "high" if off > SEVERE and kind != SID else "review",
                         (a + b) / 2)
            elif before and y == last:
                # Newest year has nothing after it, so allow more room.
                room = 1 + 2 * (limit - 1)
                if ratio(value, before[0]) > room:
                    flag(row, field, "newest_year_jump", "review", before[0])

    if kind == SID:
        return
    levies = {}
    for y, row in years.items():
        tax, val = num(row["total_property_tax"]), num(row["valuation"])
        if tax and val:
            levies[y] = 100 * tax / val
    if len(levies) >= 5:
        usual = statistics.median(levies.values())
        for y, levy in levies.items():
            if ratio(levy, usual) > LEVY_LIMIT:
                flag(years[y], "total_property_tax/valuation",
                     "unusual_implied_levy", "review", usual, levy)


def read_corrections(rows: list) -> dict:
    """Load corrections and insist each one still matches the source."""
    index = {tuple(r[c] for c in ID): r for r in rows}
    fixes = {}
    with open(CORRECTIONS, newline="", encoding="utf-8") as f:
        for c in csv.DictReader(f):
            key = tuple(c[k] for k in ID)
            row = index.get(key)
            if row is None:
                raise SystemExit(f"Correction matches no record: {key}")
            if row[c["field"]] != c["original_value"]:
                raise SystemExit(
                    f"Source changed since this correction was verified: "
                    f"{key} {c['field']} is now {row[c['field']]!r}, "
                    f"was {c['original_value']!r}. Recheck the filing.")
            fixes[key + (c["field"],)] = c
    return fixes


def read_reviews() -> dict:
    """Outcome of each by-eye check: (county, fiscal year, field) -> outcome."""
    with open(REVIEWED, newline="", encoding="utf-8") as f:
        return {(r["subdivision_name"], r["fiscal_year"], r["field"]):
                r["outcome"] for r in csv.DictReader(f)}


def valuation_checks(reviews: dict) -> dict:
    """How each county valuation was checked. Absent means not checked."""
    checks = {}
    with open(AUDIT, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["status"] in ("MATCH", "OCR_MATCH"):
                checks[(r["county_name"], r["fiscal_year"])] = "software_match"
    for (name, year, field), outcome in reviews.items():
        if field == "valuation":
            checks[(name, year)] = outcome
    return checks


def lead_checks() -> dict:
    """Valuation checks on other governments, keyed like corrections."""
    checks = {}
    for path in sorted(OUT_DIR.glob(LEADS)):
        with open(path, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                checks[(r["county_name"], r["subdivision_name"],
                        r["fiscal_year"])] = (
                    ("state_value_removed" if r["outcome"] == "state_error"
                     else "not_on_filing") if not r["filing_valuation"]
                    else "corrected"
                    if r["outcome"] in ("state_error", "blank_on_form")
                    else "state_value_confirmed")
    return checks


def write_coverage(history: dict) -> Counter:
    """Count filings by county, type and year, including skipped years."""
    counts = defaultdict(Counter)
    for (county, kind, _), years in history.items():
        for y in range(min(years), max(years) + 1):
            status = filing_status(years[y]) if y in years else "missing_year"
            counts[(county, kind, f"{y}-{y+1}")][status] += 1
    states = ["reported", "partial", "no_data", "missing_year"]
    with open(COVERAGE, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["county_name", "subdivision_type", "fiscal_year",
                    "governments"] + states)
        for key in sorted(counts):
            c = counts[key]
            w.writerow(list(key) + [sum(c.values())] + [c[s] for s in states])
    return sum(counts.values(), Counter())


def find_flags(rows: list) -> tuple:
    """Run every check. Returns (flags, history by government)."""
    flags = []

    def flag(row, field, rule, severity, compare, value=None):
        flags.append({
            **dict(zip(ID, entity(row) + (row["fiscal_year"],))),
            "field": field,
            "value": row[field] if value is None else round(value, 4),
            "comparison": round(compare, 4) if compare != "" else "",
            "rule": rule, "severity": severity,
            "report_link": fix_link(row["report_link"]),
        })

    history = defaultdict(dict)
    for row in rows:
        check_row(row, flag)
        years = history[entity(row)]
        if start_year(row) in years:
            flag(row, "total_property_tax", "duplicate_record", "high", "")
        else:
            years[start_year(row)] = row
    for (_, kind, _), years in history.items():
        check_history(years, kind, flag)
    flags.sort(key=lambda r: (r["severity"], r["county_name"],
                              r["subdivision_name"], r["fiscal_year"]))
    return flags, history


def backtest(rows: list, fixes: dict) -> None:
    """Report which hand-verified errors the rules catch unaided."""
    flags, _ = find_flags(rows)
    caught = defaultdict(set)
    for f in flags:
        caught[tuple(f[c] for c in ID)].add(f["rule"])
    hits = 0
    for key, c in fixes.items():
        rules = caught.get(
            (key[0], TYPE_ALIASES.get(key[1], key[1])) + key[2:4], set())
        hits += bool(rules)
        print(f"  {key[2]:18} {key[3]}  {float(c['original_value']):>18,.0f}"
              f" -> {num(c['corrected_value']) or 0:>18,.0f}  "
              f"{', '.join(sorted(rules)) or 'MISSED'}")
    print(f"Caught {hits} of {len(fixes)} known errors")


def main() -> None:
    with open(SOURCE, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    fixes = read_corrections(rows)
    if "--backtest" in sys.argv[1:]:
        backtest(rows, fixes)
        return

    corrected = defaultdict(list)
    for row in rows:
        row["report_link"] = LINK_REPAIRS.get(
            (row["subdivision_name"], row["fiscal_year"]), row["report_link"])
        key = tuple(row[c] for c in ID)
        for field in AMOUNTS:
            if key + (field,) in fixes:
                row[field] = fixes[key + (field,)]["corrected_value"]
                corrected[key].append(field)

    reviews = read_reviews()
    checks = valuation_checks(reviews)
    leads = lead_checks()
    flags, history = find_flags(rows)
    # Drop flags on county values already confirmed against the filing.
    flags = [f for f in flags if not (
        f["subdivision_type"] == "Counties"
        and reviews.get((f["subdivision_name"], f["fiscal_year"], f["field"]))
        == "state_value_confirmed")]
    with open(FLAGS, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=ID + [
            "field", "value", "comparison", "rule", "severity", "report_link"])
        w.writeheader()
        w.writerows(flags)

    per_record = Counter(tuple(r[c] for c in ID) for r in flags)
    extra = ["filing_status", "open_flags", "corrected_fields",
             "valuation_check"]
    with open(CHECKED, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]) + extra)
        w.writeheader()
        for row in rows:
            key = tuple(row[c] for c in ID)
            w.writerow(dict(
                row,
                report_link=fix_link(row["report_link"]),
                subdivision_type=entity(row)[1],
                subdivision_name=entity(row)[2],
                filing_status=filing_status(row),
                open_flags=per_record[entity(row) + (row["fiscal_year"],)],
                corrected_fields=";".join(corrected[key]),
                valuation_check=checks.get(
                    (row["subdivision_name"], row["fiscal_year"]),
                    "not_checked") if row["subdivision_type"] == "Counties"
                else leads.get((row["county_name"], row["subdivision_name"],
                                row["fiscal_year"]), "not_checked")))

    statuses = write_coverage(history)
    print(f"{len(rows):,} records, {len(history):,} governments")
    print("Coverage:", dict(statuses))
    print(f"Corrections applied: {len(fixes)}")
    print(f"Open flags: {len(flags):,} on {len(per_record):,} records")
    for (severity, rule), n in sorted(
            Counter((r["severity"], r["rule"]) for r in flags).items()):
        print(f"  {severity:7} {rule:30} {n:6,}")


if __name__ == "__main__":
    main()
