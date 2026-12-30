#!/usr/bin/env python3
"""
List the counties each natural resources district, community college and
educational service unit taxes.

    python3 district_counties/build_district_counties.py

Reads the Department of Revenue's 2025 list of taxing subdivisions in ../revenue
and the name matches in ../validation, and writes district_counties.csv. Stops if
a district has no match, or if the districts of one type do not add up to the
taxable value of every county.
"""

import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
from compare_revenue import read_xlsx  # noqa: E402

SOURCE = ROOT / "revenue/taxsubdiv_allcnty_compvtr_2024-2025.xlsx"
KINDS = {"NAT. RESOURCE DIST.": "Natural Resources Districts",
         "COMMUNITY COLLEGE": "Community Colleges", "ED. SERV. UNIT": "ESUs"}
# Rate errors confirmed by another source
KNOWN = {("Central Community College", "Nuckolls County"):
         "county set the rate at 0.20 by mistake instead of 0.02 and later fixed it, per the state "
         "audit for the year ending June 30, 2026"}
# Taxes nothing itself, so Revenue does not list it
NO_TAX = {"Educational Service Unit Coordinating Council"}


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main() -> None:
    names, budgets = {}, {}
    for r in read(ROOT / "validation/revenue_comparison.csv"):
        if r["tax_year"] == "2025" and r["subdivision_type"] in KINDS.values() and r["revenue_name"]:
            names[r["subdivision_type"], r["revenue_name"]] = r["auditor_name"]
    for r in read(ROOT / "nebraska_budgets_checked.csv"):
        if r["fiscal_year"] == "2025-2026" and r["subdivision_type"] in KINDS.values() \
                and r["subdivision_name"] not in NO_TAX:
            budgets[r["subdivision_type"], r["subdivision_name"]] = float(r["valuation"])

    out, county_value, covered, problems = [], {}, defaultdict(float), []
    for row in next(iter(read_xlsx(SOURCE).values())).values():
        kind, name = row.get("O", ""), " ".join(row.get("P", "").split())
        if kind != "COUNTY" and kind not in KINDS:
            continue
        county = row["N"].title().replace("Mcpherson", "McPherson") + " County"
        value, tax, rate = (float(row[c]) for c in "UVW")
        if kind == "COUNTY":
            county_value[county] = value
            continue
        kind = KINDS[kind]
        covered[kind, county] += value
        out.append([kind, names[kind, name], county, round(value), f"{tax:.2f}", f"{rate:.6f}"])

    usual = {}
    for key in budgets:
        rates = [r[5] for r in out if (r[0], r[1]) == key]
        if not rates:
            raise SystemExit(f"No counties found for {key}")
        usual[key] = Counter(rates).most_common(1)[0][0]
        total = sum(r[3] for r in out if (r[0], r[1]) == key)
        if abs(total / budgets[key] - 1) > 0.02:
            problems.append(f"{key[1]}: counties add to {total:,}, budget says {budgets[key]:,.0f}")
    if set(budgets) != {(r[0], r[1]) for r in out}:
        raise SystemExit("Districts in the two sources do not match")
    if len(county_value) != 93:
        raise SystemExit(f"Expected 93 counties, found {len(county_value)}")
    for kind in KINDS.values():
        gaps = {c: covered[kind, c] / v - 1 for c, v in county_value.items()}
        worst = max(gaps, key=lambda c: abs(gaps[c]))
        print(f"{kind}: covers all counties; largest gap {gaps[worst]:+.2%} in {worst}")
        problems += [f"{kind} in {c}: {g:+.2%} from the county's taxable value" for c, g in gaps.items() if abs(g) > 0.02]
    for r in out:
        note = ""
        if abs(float(r[5]) / float(usual[r[0], r[1]]) - 1) > 0.02:
            note = f"rate differs from the district's usual {usual[r[0], r[1]]}"
            note = KNOWN.get((r[1], r[2]), note)
            print("Rate:", *r, note)
        r.append(note)
    if problems:
        raise SystemExit("\n".join(problems))
    out.sort(key=lambda r: (r[0], r[1], r[2]))
    with open(HERE / "district_counties.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["subdivision_type", "subdivision_name", "county_name", "taxable_value_2025",
                    "taxes_levied_2025", "tax_rate_2025", "note"])
        w.writerows(out)
    print(f"{len(out)} rows for {len(budgets)} districts")


if __name__ == "__main__":
    main()
