"""Build the school income files from the state's reports and the settled filing boxes.

    python3 school_income/make_school_income.py FOLDER

FOLDER holds the four state files named in README.md, with the two zips unpacked.
"""
import csv
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE / "reading"))
from xlsx import sheets  # noqa: E402

SRC = Path(sys.argv[1])
YEARS = {"2023-2024": "afr2324.xlsx", "2024-2025": "afr2425.xlsx"}
SOURCES = {"1": "Local", "2": "Local", "3": "State", "4": "Federal", "5": "Other", "6": "Other"}
NAMES = {
    "01100": "Property tax", "01125": "Motor vehicle taxes", "01120": "Public power district sales tax",
    "01510": "Interest", "01520": "Interest", "02110": "Fines and license fees", "01911": "Fines and license fees",
    "01921": "Fines and license fees",
    "03110": "State aid", "03120": "Special education (state)", "03125": "Special education (state)",
    "03131": "Property tax credits", "03134": "Property tax credits", "03130": "Homestead exemption",
    "03400": "State apportionment",
    "04305": "Impact Aid", "04708": "Medicaid", "04709": "Medicaid",
    "04212": "Title I", "04505": "Title I", "04507": "Title I", "04508": "Title I",
    "04988": "Pandemic relief", "04989": "Pandemic relief", "04993": "Pandemic relief", "04994": "Pandemic relief",
    "04996": "Pandemic relief", "04997": "Pandemic relief", "04998": "Pandemic relief",
    "04420": "Pandemic relief", "04421": "Pandemic relief", "04422": "Pandemic relief", "04423": "Pandemic relief",
}
for c in ("04416", "04417", "04418", "04516", "04518", "04520", "04521", "04522", "04523"):
    NAMES[c] = "Special education (federal)"
OTHER = {"Local": "Other local income", "State": "Other state income", "Federal": "Other federal income",
         "Other": "Loans, transfers, sales and other"}
UNIFIED = "65-2005-000"


def write(name, rows):
    with open(HERE / name, "w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(name, len(rows))


boxes = json.load(open(HERE / "reading/boxes_settled.json"))
county = {r["subdivision_name"]: r for r in csv.DictReader(open(HERE.parent / "school_detail/filings.csv"))}
owner = {i: n for n, b in boxes.items() for i in b["ids"]}
titles = {}
for r in sheets(str(SRC / "2526SA_A1StateAidCalcBySystem.xlsx"))["A1 Data"][1:]:
    if re.match(r"\d\d-\d{4}", r.get("A", "")):
        titles[r["A"]] = r["B"]
titles[UNIFIED] = "SOUTH CENTRAL NEBRASKA UNIFIED 5"

lines, totals = [], []
books = {year: list(sheets(str(next(SRC.rglob(name)))).values()) for year, name in YEARS.items()}
said = {r["A"]: " ".join(r.get("B", "").split()) for _, words in books.values() for r in words[1:]}
for year, (data, _) in books.items():
    per = {}
    for r in data[1:]:
        if r.get("B", "").startswith(("01-0-", "01-1-")) and "C" in r:
            per.setdefault(r["A"], {})[r["B"]] = int(round(float(r["C"])))
    for i in sorted(per):
        who = owner.get(i, "")
        place = county[who]["county_name"] if who else ""
        if not who and i != UNIFIED:
            raise SystemExit(f"Unknown district {i}")
        g = per[i]
        for a in sorted(g):
            code = a[5:10]
            if a[3] != "1" or code[0] not in "0" or code[1] not in SOURCES or code[1:] in ("1000", "2000", "3000", "4000", "5000", "6000"):
                continue
            src = SOURCES[code[1]]
            lines.append({"county_name": place, "subdivision_name": who, "state_district_id": i,
                          "state_district_name": titles[i], "budget_year": year, "source": src,
                          "line": NAMES.get(code, OTHER[src]), "account": a, "state_description": said.get(a, ""), "amount": g[a]})
        t = {k: g.get(f"01-1-0{k}000-000", 0) for k in "123456"}
        totals.append({"subdivision_name": who, "state_district_id": i, "budget_year": year,
                       "opening_cash": g.get("01-0-CSHOH-BEG", 0) + g.get("01-0-TREAS-BEG", 0),
                       "local": t["1"], "county_and_esu": t["2"], "state": t["3"], "federal": t["4"],
                       "other_financing": t["5"], "other_items": t["6"],
                       "total_receipts": g["01-1-10000-000"],
                       "loans_between_own_funds": g.get("01-1-09000-000", 0)})
write("actual_income.csv", lines)
write("state_totals.csv", totals)

budget = []
for n, b in sorted(boxes.items(), key=lambda x: (county[x[0]]["county_name"], x[0])):
    paid, calc = b["off"]
    near = "yes" if abs(b["aid"] - paid) <= 1 else "matches calculated aid" if abs(b["aid"] - calc) <= 1 else "no"
    budget.append({"county_name": county[n]["county_name"], "subdivision_name": n,
                   "state_district_id": "; ".join(b["ids"]), "budget_year": "2025-2026",
                   "property_tax": b["tax"], "state_aid": b["aid"], "motor_vehicle_taxes": "" if b["mv"] is None else b["mv"],
                   "official_state_aid_to_be_paid": int(paid), "official_state_aid_calculated": int(calc),
                   "state_aid_matches_official": near, "entered_by_claude": "yes" if b["typed"] else "no",
                   "pdf_page": b["page"], "report_link": county[n]["report_link"]})
write("budget_2025_26.csv", budget)
