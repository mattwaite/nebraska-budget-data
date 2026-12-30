#!/usr/bin/env python3
"""
Match Census population estimates to Nebraska cities, villages and counties.

Reads the Census Bureau's Nebraska file, saved next to this script, and writes
population.csv with the names the budget data uses. Stops if any government
that filed a 2025-26 budget has no match, or matches in a different county.
"""

import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "sub-est2025_31.csv"
BUDGETS = HERE.parent / "nebraska_budgets_checked.csv"
YEARS = range(2020, 2026)
# Census name -> name in the budget data
OTHER_NAMES = {"Greeley Center village": "Greeley",
               "Howard City (Boelus) village": "Boelus"}


def key(name: str) -> str:
    return re.sub(r"[^a-z]", "", name.lower())


def main() -> None:
    with open(SOURCE, newline="", encoding="latin-1") as f:
        census = list(csv.DictReader(f))
    county = {r["COUNTY"]: r["NAME"] for r in census if r["SUMLEV"] == "050"}
    # How many of each place's residents live in each county.
    parts = defaultdict(dict)
    for r in census:
        if r["SUMLEV"] == "157":
            parts[r["PLACE"]][county[r["COUNTY"]]] = int(r["POPESTIMATE2025"])

    filed = {}
    with open(BUDGETS, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["fiscal_year"] == "2025-2026" and r["subdivision_type"] in (
                    "Counties", "Cities and Villages"):
                filed[(r["subdivision_type"], key(r["subdivision_name"]))] = (
                    r["county_name"], r["subdivision_name"])

    rows, problems = [], []
    for r in census:
        if r["SUMLEV"] == "050":
            kind, name, places = "Counties", r["NAME"], [r["NAME"]]
            geoid = r["STATE"] + r["COUNTY"]
        elif r["SUMLEV"] == "162":
            kind = "Cities and Villages"
            name = OTHER_NAMES.get(r["NAME"]) or re.sub(
                r" (city|village)$", "", r["NAME"])
            places = sorted(parts[r["PLACE"]],
                            key=parts[r["PLACE"]].get, reverse=True)
            geoid = r["STATE"] + r["PLACE"]
        else:
            continue
        found = filed.pop((kind, key(name)), None)
        if found and found[0] not in places:
            problems.append(f"{name}: budget says {found[0]}, "
                            f"Census says {', '.join(places)}")
        rows.append([kind, *(found or (places[0], name)),
                     "yes" if found else "no", r["NAME"], geoid,
                     "; ".join(places)] +
                    [r[f"POPESTIMATE{y}"] for y in YEARS])
    problems += [f"no Census match: {c}, {n}" for c, n in filed.values()]
    if problems:
        sys.exit("\n".join(problems))

    rows.sort(key=lambda r: (r[0] != "Counties", r[2]))
    with open(HERE / "population.csv", "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows([[
            "subdivision_type", "county_name", "subdivision_name",
            "filed_2025_26_budget", "census_name", "census_geoid",
            "census_counties"] + [f"population_{y}" for y in YEARS]] + rows)
    print(f"{sum(r[0] == 'Counties' for r in rows)} counties, "
          f"{sum(r[0] != 'Counties' for r in rows)} cities and villages; "
          f"{sum(r[3] == 'yes' for r in rows)} filed 2025-26 budgets")


if __name__ == "__main__":
    main()
