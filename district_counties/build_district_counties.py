#!/usr/bin/env python3
"""
List the counties each natural resources district, community college,
educational service unit, fire district and cemetery district taxes, along with
smaller districts that collect property tax, such as hospital, road and drainage
districts.

    python3 district_counties/build_district_counties.py

Reads the Department of Revenue's 2025 list of taxing subdivisions in ../revenue
and the name matches in ../validation, and writes district_counties.csv. Stops if
a district has no match, if a district's counties do not add up to its budget's
taxable value, or if the districts of one type do not add up to the taxable value
of every county. Fire districts cover the land outside cities and villages, so
they are added to the cities and villages for that last check. The sum can be more
than the county's value because some fire districts include a city or village.
Cemetery and other small districts don't cover the whole state, so they have no such check.
"""

import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
from compare_revenue import read_xlsx, shared_code_key  # noqa: E402

SOURCE = ROOT / "revenue/taxsubdiv_allcnty_compvtr_2024-2025.xlsx"
KINDS = {"NAT. RESOURCE DIST.": "Natural Resources Districts",
         "COMMUNITY COLLEGE": "Community Colleges", "ED. SERV. UNIT": "ESUs",
         "FIRE DIST.": "Fire Districts"}
CEMETERY = "Cemetery Districts"  # listed as MISC. DIST., with names that start with CEMETERY
# Also listed as MISC. DIST. Counties give some of these the same name, such as
# HISTORICAL SOCIETY, so they are matched by name and total taxable value
SPECIAL = {"Miscellaneous Districts", "Health Care Facilities", "Historical Societies",
           "Community Redevelopment Author", "Road Improvement Districts", "Water Districts"}
# Collect property tax that the Department of Revenue doesn't list separately
NOT_LISTED = {"Arapahoe CRA": "the city levies its tax", "Beaver City CRA": "the city levies its tax",
              "Bell Creek Drainage District": "not on the list"}
# Omaha and Lincoln agencies that tax one city or county, described in the validation README
AGENCIES = {"Regional Metropolitan Transit Authority of Omaha", "Omaha Douglas Public Building Commission",
            "Lincoln Lancaster Public Building Commission", "Lancaster County Railroad Transportation Safety Di",
            "Lancaster County Correctional Facility Joint Publi"}
WHOLE_STATE = {"Natural Resources Districts", "Community Colleges", "ESUs"}
# Rate errors confirmed by another source
KNOWN = {("Central Community College", "Nuckolls County"):
         "county set the rate at 0.20 by mistake instead of 0.02 and later fixed it, per the state "
         "audit for the year ending June 30, 2026"}
# The budget counts taxable value differently; see validation/lead_checks_2025-26.csv
COUNTED_DIFFERENTLY = {
    "Crawford Rural Fire Protection District 4": "budget leaves out Sioux County",
    "Cairo Rural Fire District 5": "budget leaves out Howard County",
    "Table Rock Fire District": "budget adds the village of Table Rock"}
# Request no tax, so their counties are not listed
NO_TAX = {"Educational Service Unit Coordinating Council",
          "Plainfield Cemetery District", "Union Lincoln Precinct Cemetery District"}


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def special_rows(misc: dict) -> list:
    """Counties taxed by hospital, road, drainage and other small districts that request tax."""
    out = []
    listed = {(r["subdivision_type"], r["auditor_name"]): r
              for r in read(ROOT / "validation/revenue_comparison.csv")
              if r["tax_year"] == "2025" and r["revenue_name"]}
    for r in read(ROOT / "nebraska_budgets_checked.csv"):
        kind, name = r["subdivision_type"], r["subdivision_name"]
        if r["fiscal_year"] != "2025-2026" or kind not in SPECIAL or name in AGENCIES \
                or not float(r["total_property_tax"] or 0):
            continue
        if name in NOT_LISTED:
            print(f"{name}: left out, {NOT_LISTED[name]}")
            continue
        match = listed[kind, name]
        rows = [x for n in match["revenue_name"].split(" / ") for x in misc.get(n, [])]
        total = float(match["revenue_valuation"])
        if abs(sum(x[1] for x in rows) - total) > len(rows):  # a name that several counties use
            rows = [x for x in rows if x[0] == r["county_name"]]
        if not rows or abs(sum(x[1] for x in rows) - total) > len(rows):
            raise SystemExit(f"No counties found for {name}")
        budget = float(r["valuation"] or 0)
        if not budget:
            print(f"{name}: budget leaves taxable value blank, so its counties are not checked against it")
        elif abs(total / budget - 1) > 0.02:
            raise SystemExit(f"{name}: counties add to {total:,.0f}, budget says {budget:,.0f}")
        if len({x[3] for x in rows}) > 1:
            raise SystemExit(f"{name}: tax rate differs between counties")
        out += [[kind, name] + x + [""] for x in rows]
    return out


def main() -> None:
    names, budgets, kinds = {}, {}, set(KINDS.values()) | {CEMETERY}
    for r in read(ROOT / "validation/revenue_comparison.csv"):
        if r["tax_year"] == "2025" and r["subdivision_type"] in kinds and r["revenue_name"]:
            names[r["subdivision_type"], r["revenue_name"]] = r["auditor_name"]
            if r["subdivision_type"] == CEMETERY:  # counties can list one district under different names
                for name in r["revenue_name"].split(" / "):
                    names[CEMETERY, name] = r["auditor_name"]
    for r in read(ROOT / "nebraska_budgets_checked.csv"):
        if r["fiscal_year"] == "2025-2026" and r["subdivision_type"] in kinds \
                and r["subdivision_name"] not in NO_TAX:
            budgets[r["subdivision_type"], r["subdivision_name"]] = float(r["valuation"])

    out, county_value, covered, problems, fire = [], {}, defaultdict(float), [], {}
    misc = defaultdict(list)
    fire_or_city = defaultdict(float)
    for row in next(iter(read_xlsx(SOURCE).values())).values():
        kind, name = row.get("O", ""), " ".join(row.get("P", "").split())
        if kind == "MISC. DIST." and name.startswith("CEMETERY"):
            kind = CEMETERY
        if kind == "MISC. DIST.":
            home = row["N"].title().replace("Mcpherson", "McPherson") + " County"
            misc[name].append([home, round(float(row["U"])), f"{float(row['V']):.2f}", f"{float(row['W']):.6f}"])
        if kind not in KINDS and kind not in ("COUNTY", "CITY OR VILLAGE", CEMETERY):
            continue
        county = row["N"].title().replace("Mcpherson", "McPherson") + " County"
        value, tax, rate = (float(row[c]) for c in "UVW")
        if kind == "COUNTY":
            county_value[county] = value
            continue
        if kind in ("CITY OR VILLAGE", "FIRE DIST."):
            fire_or_city[county] += value
        if kind == "CITY OR VILLAGE":
            continue
        if kind == CEMETERY:
            district = names.get((kind, name)) or None
            if (kind, district) in budgets:
                out.append([kind, district, county, round(value), f"{tax:.2f}", f"{rate:.6f}"])
            elif tax:
                problems.append(f"{name} in {county} levies a tax but has no budget")
            continue
        kind = KINDS[kind]
        if kind == "Fire Districts":
            # Counties list the same district under different names, but with one code
            key = shared_code_key(fire, kind, row.get("Q", ""), name)
            fire.setdefault(key, []).append((name, [county, round(value), f"{tax:.2f}", f"{rate:.6f}"]))
            continue
        covered[kind, county] += value
        out.append([kind, names[kind, name], county, round(value), f"{tax:.2f}", f"{rate:.6f}"])

    for rows in fire.values():
        name = names["Fire Districts", " / ".join(dict.fromkeys(n for n, _ in rows))]
        out += [["Fire Districts", name] + r for _, r in rows]
    if len({tuple(r[:3]) for r in out}) != len(out):
        raise SystemExit("A district is listed twice in one county")

    usual = {}
    for key in budgets:
        rates = [r[5] for r in out if (r[0], r[1]) == key]
        if not rates:
            raise SystemExit(f"No counties found for {key}")
        # The rate that covers the most taxable value
        by_rate = Counter()
        for r in out:
            if (r[0], r[1]) == key:
                by_rate[r[5]] += r[3]
        usual[key] = by_rate.most_common(1)[0][0]
        total = sum(r[3] for r in out if (r[0], r[1]) == key)
        if abs(total / budgets[key] - 1) > 0.02:
            if key[1] in COUNTED_DIFFERENTLY:
                print(f"{key[1]}: {COUNTED_DIFFERENTLY[key[1]]}")
                continue
            problems.append(f"{key[1]}: counties add to {total:,}, budget says {budgets[key]:,.0f}")
    if set(budgets) != {(r[0], r[1]) for r in out}:
        raise SystemExit("Districts in the two sources do not match")
    if len(county_value) != 93:
        raise SystemExit(f"Expected 93 counties, found {len(county_value)}")
    for kind in sorted(WHOLE_STATE):
        gaps = {c: covered[kind, c] / v - 1 for c, v in county_value.items()}
        worst = max(gaps, key=lambda c: abs(gaps[c]))
        print(f"{kind}: covers all counties; largest gap {gaps[worst]:+.2%} in {worst}")
        problems += [f"{kind} in {c}: {g:+.2%} from the county's taxable value" for c, g in gaps.items() if abs(g) > 0.02]
    least = min(county_value, key=lambda c: fire_or_city[c] / county_value[c])
    print(f"Fire districts, cities and villages: at least {fire_or_city[least] / county_value[least]:.2%} of every county ({least})")
    problems += [f"{c}: fire districts, cities and villages leave a gap" for c, v in county_value.items()
                 if fire_or_city[c] < 0.999 * v]
    for r in out:
        note = ""
        if abs(float(r[5]) / float(usual[r[0], r[1]]) - 1) > 0.02:
            note = f"rate differs from the district's usual {usual[r[0], r[1]]}"
            note = KNOWN.get((r[1], r[2]), note)
            print("Rate:", *r, note)
        r.append(note)
    if problems:
        raise SystemExit("\n".join(problems))
    special = special_rows(misc)
    out += special
    if len({tuple(r[:3]) for r in out}) != len(out):
        raise SystemExit("A district is listed twice in one county")
    out.sort(key=lambda r: (r[0], r[1], r[2]))
    with open(HERE / "district_counties.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["subdivision_type", "subdivision_name", "county_name", "taxable_value_2025",
                    "taxes_levied_2025", "tax_rate_2025", "note"])
        w.writerows(out)
    print(f"{len(out)} rows for {len(budgets) + len({(r[0], r[1]) for r in special})} districts")


if __name__ == "__main__":
    main()
