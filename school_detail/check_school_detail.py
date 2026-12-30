#!/usr/bin/env python3
"""Check school_detail.csv without using anything that built it.

    python3 school_detail/check_school_detail.py

Every fund must balance, funds must add to the total, purposes must add to the
General Fund, and each 2025-26 budget must equal the one in the checked data.
"""
import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
BLANK = {("Exeter-Milligan-Friend Public Schools", "2024-2025"), ("Exeter-Milligan-Friend Public Schools", "2023-2024"),
         ("Lawrence-Nelson Public Schools", "2023-2024"), ("Sandy Creek Schools", "2023-2024")}


def rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        yield from csv.DictReader(f)


# Funds that can levy a tax, and funds whose cash reserve box is blacked out on the form
TAXED = {"General", "Bond", "Special Building", "Qualified Capital Purpose Undertaking", "Total"}
NO_RESERVE = {"Depreciation", "Contingency", "Special Building"}
SPECIAL = {"Special education instruction", "Student support, special education",
           "Student transportation, special education"}
special = defaultdict(float)

funds, purposes, seen, bad, tests = defaultdict(dict), defaultdict(float), Counter(), [], Counter()
for r in rows(HERE / "school_detail.csv"):
    who = (r["county_name"], r["subdivision_name"], r["budget_year"])
    seen[who + (r["table"], r["item"], r["category"])] += 1
    if r["table"] == "funds":
        funds[who].setdefault(r["item"], {})[r["category"]] = float(r["amount"])
    else:
        purposes[who] += float(r["amount"])
        if r["item"] in SPECIAL:
            special[who] += float(r["amount"])
bad += [f"{k}: listed {n} times" for k, n in seen.items() if n > 1]


def same(name, what, a, b, slack=2):
    tests[what] += 1
    if abs(a - b) > slack:
        bad.append(f"{name}, {what}: {a:,.2f} and {b:,.2f}")


for who, table in funds.items():
    name = " ".join(who[1:])
    for fund, v in table.items():
        g = defaultdict(float, v)
        left = g["cash_reserve"] if who[2] == "2025-2026" else g["ending_balance"]
        same(f"{name} {fund}", "money in", g["resources_before_property_tax"] + g["property_tax"], g["resources"])
        same(f"{name} {fund}", "money out", g["spending"] + left, g["resources"])
        if not who[1].startswith("Learning Community"):
            tests["funds use only the boxes the form allows"] += 1
            if ("property_tax" in v and fund not in TAXED) or ("cash_reserve" in v and fund in NO_RESERVE):
                bad.append(f"{name} {fund}: has a figure in a blacked-out box")
        if "spending_special_education" in v:
            same(f"{name} {fund}", "special education split", g["spending_special_education"] + g["spending_other"], g["spending"])
    for c in table["Total"]:
        same(name, "funds add to total", sum(v.get(c, 0) for f, v in table.items() if f != "Total"), table["Total"][c])
    if who in purposes:
        same(name, "purposes add to General Fund", purposes[who], table["General"]["spending"])
        same(name, "special education lines match the fund page", special[who],
             table["General"].get("spending_special_education", 0))

schools = [r for r in rows(HERE.parent / "nebraska_budgets_checked.csv")
           if r["subdivision_type"] == "School Districts" and r["fiscal_year"] == "2025-2026"]
for r in schools:
    total = funds.get((r["county_name"], r["subdivision_name"], "2025-2026"), {}).get("Total")
    if not total:
        bad.append(f"{r['subdivision_name']}: no 2025-26 budget")
        continue
    same(r["subdivision_name"], "budget matches checked data", total["spending"], float(r["total_disbursements"]))
    same(r["subdivision_name"], "resources match checked data", total["resources"], float(r["total_resources_available"]))
    for y in ("2023-2024", "2024-2025"):
        if ((r["county_name"], r["subdivision_name"], y) in funds) == ((r["subdivision_name"], y) in BLANK):
            bad.append(f"{r['subdivision_name']} {y}: missing, or no longer blank")
print(f"{len(schools)} filings, {sum(seen.values()):,} figures, {len(bad)} problems")
for k, n in tests.items():
    print(f"  {k}: {n:,} tests")
print("\n".join(bad[:40]))
sys.exit(bool(bad))
