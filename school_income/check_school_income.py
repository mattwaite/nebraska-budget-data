"""Check the school income files. Shares no code with the script that builds them."""
import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).parent
bad, tests = [], Counter()


def rows(name):
    return list(csv.DictReader(open(HERE / name)))


def same(test, who, a, b, slack=3):
    tests[test] += 1
    if abs(a - b) > slack:
        bad.append(f"{test}: {who}: {a:,.0f} and {b:,.0f}")


income, totals, budget = rows("actual_income.csv"), rows("state_totals.csv"), rows("budget_2025_26.csv")
got, seen = defaultdict(int), set()
for r in income:
    k = r["state_district_id"], r["budget_year"], r["account"]
    if k in seen:
        bad.append(f"Repeated row {k}")
    seen.add(k)
    got[k[0], k[1], {"1": "local", "2": "county_and_esu", "3": "state", "4": "federal", "5": "other_financing", "6": "other_items"}[r["account"][6]]] += int(r["amount"])
for t in totals:
    k = t["state_district_id"], t["budget_year"]
    parts = ["local", "county_and_esu", "state", "federal", "other_financing", "other_items"]
    for p in parts:
        same("accounts add to the state's section totals", k, got[k + (p,)], int(t[p]))
    same("sections add to the state's grand total", k, sum(int(t[p]) for p in parts), int(t["total_receipts"]))

names = {r["subdivision_name"] for r in budget}
for y in ("2023-2024", "2024-2025"):
    have = {t["subdivision_name"] for t in totals if t["budget_year"] == y} - {""}
    print(f"{y}: {len(have)} of {len(names)} districts; none for {sorted(names - have) or 'nobody'}")
if len(names) != 244:
    bad.append(f"{len(names)} districts, not 244")

# The 2023-24 filings and the state's reports were filled in separately, so compare them
filed = {}
for r in csv.DictReader(open(HERE.parent / "school_detail/school_detail.csv")):
    if r["table"] == "funds" and r["item"] == "General":
        filed[r["subdivision_name"], r["budget_year"], r["category"]] = float(r["amount"])
close = Counter()
for t in totals:
    n, y = t["subdivision_name"], t["budget_year"]
    if y != "2023-2024" or n not in names or (n, y, "resources") not in filed:
        continue
    tax = sum(int(r["amount"]) for r in income if r["subdivision_name"] == n and r["budget_year"] == y and r["line"] == "Property tax")
    every = int(t["opening_cash"]) + int(t["total_receipts"]) + int(t["loans_between_own_funds"])
    for what, a, b in (("property tax", tax, filed.get((n, y, "property_tax"), 0)), ("all money available", every, filed[n, y, "resources"])):
        gap = abs(a - b)
        close[what, "same" if gap <= 5 else "within 1%" if gap < .01 * a else "within 5%" if gap < .05 * a else "further apart"] += 1
for r in budget:
    same("budgeted property tax matches school_detail", r["subdivision_name"], float(r["property_tax"]),
         filed.get((r["subdivision_name"], "2025-2026", "property_tax"), 0))
print("2023-24 filings against the state's reports:", *(f"\n  {a}, {b}: {n}" for (a, b), n in sorted(close.items())))
aid = Counter()
for r in budget:
    a, paid, calc = (float(r[k]) for k in ("state_aid", "official_state_aid_to_be_paid", "official_state_aid_calculated"))
    says = "yes" if abs(a - paid) <= 1 else "matches calculated aid" if abs(a - calc) <= 1 else "no"
    aid[says] += 1
    if says != r["state_aid_matches_official"]:
        bad.append(f"{r['subdivision_name']}: state_aid_matches_official should be {says}")
print("2025-26 state aid against the official list:", dict(aid))
print(f"{len(income):,} income figures, {len(bad)} problems")
print("\n".join([f"  {k}: {v:,} tests" for k, v in tests.items()] + bad[:30]))
sys.exit(bool(bad))
