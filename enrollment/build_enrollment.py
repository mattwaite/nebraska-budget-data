#!/usr/bin/env python3
"""
Match Nebraska Department of Education enrollment to the school districts in the budget data.

Reads the two membership files in source/ and writes enrollment.csv. Stops if the files
disagree, if a count does not add up, or if a district has no 2025-26 enrollment.
"""

import csv
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
FILES = ("Membership_20152016.txt", "Membership_20252026.csv")
DISTRICTS = HERE.parent / "school_income/budget_2025_26.csv"
GRADES = ["PK", "K"] + [f"G{n:02d}" for n in range(1, 13)]
# Districts whose state number changed when they merged: new number -> the old ones
MERGED = {"76-0090-000": ["30-0001-000", "76-0068-000"]}


def main() -> None:
    counts, schools, state = {}, defaultdict(int), {}
    for name in FILES:
        with open(HERE / "source" / name, newline="", encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                if r["School Year"] is None:  # the older file ends with two lines of database messages
                    continue
                year = f"{r['School Year'][:4]}-{r['School Year'][4:]}"
                total = int(r["Total"])
                if sum(int(r[g]) for g in GRADES) != total:
                    raise SystemExit(f"{name} {year} {r['Agency Name']}: grades do not add up")
                number = f"{r['County']}-{r['District']}-000"
                if r["Type"] == "SC":
                    schools[name, year, number] += total
                elif r["Type"] == "ST":
                    state[name, year] = total
                elif r["Type"] == "DI":  # skips groups of districts, which would count students twice
                    row = {"name": r["Agency Name"], "as_of": r["DataAsOf"], "total": total, **{g: int(r[g]) for g in GRADES}}
                    old = counts.get((number, year))
                    if old and old["total"] != total:
                        raise SystemExit(f"The files disagree on {number} in {year}")
                    counts[number, year] = row
                    schools[name, year, number] -= total
                    schools[name, year, "state"] += total
    for (name, year, number), v in schools.items():
        if v != (state[name, year] if number == "state" else 0):
            raise SystemExit(f"{name} {year} {number}: schools, districts and state do not add up")

    with open(DISTRICTS, newline="") as f:
        wanted = [(r["county_name"], r["subdivision_name"], r["state_district_id"].split("; ")) for r in csv.DictReader(f)]
    years, out = sorted({y for _, y in counts}), []
    for county, name, numbers in wanted:
        new = next((n for n, old in MERGED.items() if old == numbers), None)
        for year in years:
            use = [new] if new and (new, year) in counts else numbers
            rows = [counts[n, year] for n in use if (n, year) in counts]
            if len(rows) != len(use) or not sum(r["total"] for r in rows):
                if year == years[-1]:
                    raise SystemExit(f"No {year} enrollment for {name}")
                continue
            total, pk = sum(r["total"] for r in rows), sum(r["PK"] for r in rows)
            out.append({"county_name": county, "subdivision_name": name, "state_district_id": "; ".join(use),
                        "school_year": year, "students": total, "prekindergarten": pk, "k_12": total - pk,
                        **{f"grade_{g.lower().lstrip('g').lstrip('0')}": sum(r[g] for r in rows) for g in GRADES[1:]},
                        "state_name": "; ".join(r["name"] for r in rows), "data_as_of": rows[0]["as_of"]})
    with open(HERE / "enrollment.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(out[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    now = [r for r in out if r["school_year"] == years[-1]]
    if sum(r["students"] for r in now) != state[FILES[1], years[-1]]:
        raise SystemExit("The matched districts do not add up to the state")
    print(f"{len(out):,} rows, {years[0]} to {years[-1]}; {len(now)} districts and "
          f"{sum(r['students'] for r in now):,} students in {years[-1]}; state total {state[FILES[1], years[-1]]:,}")


if __name__ == "__main__":
    main()
