#!/usr/bin/env python3
"""
Check enrollment.csv without using build_enrollment.py.

1. Adds up the source files' school rows again and compares every district and grade.
2. Compares K-12 students with a separate state count: the 2025-26 state aid formula pays
   $1,500 in foundation aid per student, so the aid shows how many students it counted.
"""

import csv
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent


def rows(name):
    with open(HERE / name, newline="", encoding="utf-8-sig") as f:
        yield from csv.DictReader(f)


added, bad, checked = Counter(), [], 0
for name, last in (("Membership_20152016.txt", 2010), ("Membership_20252026.csv", 2025)):
    for r in rows("source/" + name):
        if r["Type"] == "SC" and (last == 2010) == (int(r["School Year"][:4]) <= 2010):
            for g in ["PK", "K", "Total"] + [f"G{n:02d}" for n in range(1, 13)]:
                added[f"{r['County']}-{r['District']}-000", r["School Year"], g] += int(r[g])
ours = list(rows("enrollment.csv"))
for r in ours:
    names = {"students": "Total", "prekindergarten": "PK", "grade_k": "K", **{f"grade_{n}": f"G{n:02d}" for n in range(1, 13)}}
    for col, g in names.items():
        checked += 1
        if int(r[col]) != sum(added[d, r["school_year"].replace("-", ""), g] for d in r["state_district_id"].split("; ")):
            bad.append(f"{r['subdivision_name']} {r['school_year']} {col}")
aid = {r["state_district_id"]: (int(r["foundation_aid_counted_as_a_resource"]) + int(r["foundation_aid_not_counted"])) / 1500
       for r in rows("source/foundation_aid_2025_26.csv")}
off = []
for r in ours:
    if r["school_year"] == "2024-2025":
        off.append(sum(aid[d] for d in r["state_district_id"].split("; ")) / int(r["k_12"]) - 1)
        if abs(off[-1]) > 0.1:
            bad.append(f"{r['subdivision_name']}: K-12 count is {off[-1]:+.0%} from the state aid count")
print(f"{checked:,} counts match the school rows, apart from any problems below")
print(f"State aid count: {sum(abs(x) <= 0.05 for x in off)} of {len(off)} within 5%, {sum(abs(x) <= 0.1 for x in off)} within 10%")
print(f"{len(bad)} problems", *bad[:30], sep="\n")
sys.exit(bool(bad))
