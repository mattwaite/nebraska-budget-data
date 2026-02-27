#!/usr/bin/env python3
"""
Download Nebraska Auditor budget data for all counties, all years.
Source: https://www.nebraska.gov/auditor/reports/index.cgi?budget=1

Strategy:
- One POST request per year, selecting all counties at once
- Parse the transposed CSV and reshape to tidy (long) format
- Combine all years into one output CSV
"""

import csv
import io
import time
import sys
from pathlib import Path
from typing import Optional

import requests

BASE_URL = "https://www.nebraska.gov/auditor/reports/index.cgi"
OUTPUT_DIR = Path("raw")
COMBINED_OUTPUT = Path("nebraska_budgets_all.csv")

# All Nebraska counties (extracted from the form's <select name="countyselect">)
COUNTIES = [
    "Adams County", "Antelope County", "Arthur County", "Banner County",
    "Blaine County", "Boone County", "Box Butte County", "Boyd County",
    "Brown County", "Buffalo County", "Burt County", "Butler County",
    "Cass County", "Cedar County", "Chase County", "Cherry County",
    "Cheyenne County", "Clay County", "Colfax County", "Cuming County",
    "Custer County", "Dakota County", "Dawes County", "Dawson County",
    "Deuel County", "Dixon County", "Dodge County", "Douglas County",
    "Dundy County", "Fillmore County", "Franklin County", "Frontier County",
    "Furnas County", "Gage County", "Garden County", "Garfield County",
    "Gosper County", "Grant County", "Greeley County", "Hall County",
    "Hamilton County", "Harlan County", "Hayes County", "Hitchcock County",
    "Holt County", "Hooker County", "Howard County", "Jefferson County",
    "Johnson County", "Kearney County", "Keith County", "Keya Paha County",
    "Kimball County", "Knox County", "Lancaster County", "Lincoln County",
    "Logan County", "Loup County", "Madison County", "McPherson County",
    "Merrick County", "Morrill County", "Multiple Counties", "Nance County",
    "Nemaha County", "Nuckolls County", "Otoe County", "Pawnee County",
    "Perkins County", "Phelps County", "Pierce County", "Platte County",
    "Polk County", "Red Willow County", "Richardson County", "Rock County",
    "Saline County", "Sarpy County", "Saunders County", "Scotts Bluff County",
    "Seward County", "Sheridan County", "Sherman County", "Sioux County",
    "Stanton County", "Thayer County", "Thomas County", "Thurston County",
    "Valley County", "Washington County", "Wayne County", "Webster County",
    "Wheeler County", "York County",
]

# All available fiscal years (from the form's <select name="year">)
YEARS = [
    "2025-2026", "2024-2025", "2023-2024", "2022-2023", "2021-2022",
    "2020-2021", "2019-2020", "2018-2019", "2017-2018", "2016-2017",
    "2015-2016", "2014-2015", "2013-2014", "2012-2013", "2011-2012",
    "2010-2011", "2009-2010", "2008-2009", "2007-2008", "2006-2007",
    "2005-2006", "2004-2005", "2003-2004", "2002-2003", "2001-2002",
    "2000-2001", "1999-2000",
]

# Fields that come back as rows in the transposed CSV
FIELD_ROWS = [
    "County Name",
    "Type of Subdivision",
    "Name of Subdivision",
    "Year",
    "Link to Report if Available",
    "Property Tax - Principal & Interest on Bonds",
    "Property Tax - All Other Purposes",
    "Total Property Tax Request",
    "Valuation",
    "Outstanding Debt - Principal",
    "Outstanding Debt - Interest",
    "Outstanding Debt - Total",
    "Total Resources Available",
    "Total Disbursments & Transfers",
    "Unused Budget Authority",
]

HEADERS = [
    "county_name",
    "subdivision_type",
    "subdivision_name",
    "fiscal_year",
    "report_link",
    "property_tax_bonds",
    "property_tax_other",
    "total_property_tax",
    "valuation",
    "outstanding_debt_principal",
    "outstanding_debt_interest",
    "outstanding_debt_total",
    "total_resources_available",
    "total_disbursements",
    "unused_budget_authority",
]


def fetch_year(session: requests.Session, year: str) -> Optional[str]:
    """POST to the CGI endpoint and return raw CSV text for one year, all counties."""
    data = [("type", "budget"), ("csv", "1"), ("year", year)]
    for county in COUNTIES:
        data.append(("countyselect", county))

    try:
        resp = session.post(BASE_URL, data=data, timeout=120)
        resp.raise_for_status()
        if resp.text.strip().startswith("<"):
            print(f"  WARNING: Got HTML instead of CSV for {year} — skipping")
            return None
        return resp.text
    except requests.RequestException as e:
        print(f"  ERROR fetching {year}: {e}")
        return None


def parse_transposed_csv(raw_csv: str) -> list[dict]:
    """
    The server returns a transposed CSV where:
      - Each row is a field (County Name, Year, Property Tax, etc.)
      - Each column (after the first) is a subdivision/entity

    Convert to a list of dicts, one per entity.
    """
    reader = csv.reader(io.StringIO(raw_csv))
    rows = list(reader)

    if not rows:
        return []

    # Build a dict keyed by row label → list of values (one per entity)
    row_map = {}
    for row in rows:
        if not row:
            continue
        label = row[0].strip()
        values = [v.strip() for v in row[1:]]
        # Drop trailing empty values
        while values and values[-1] == "":
            values.pop()
        row_map[label] = values

    # Number of entities = length of the longest row
    n_entities = max((len(v) for v in row_map.values()), default=0)
    if n_entities == 0:
        return []

    records = []
    for i in range(n_entities):
        def get(label):
            vals = row_map.get(label, [])
            return vals[i] if i < len(vals) else ""

        # Strip Excel HYPERLINK wrapper from report links
        link = get("Link to Report if Available")
        if link.startswith('=HYPERLINK("'):
            link = link[len('=HYPERLINK("'):]
            link = link.rstrip('")')

        record = {
            "county_name":               get("County Name"),
            "subdivision_type":          get("Type of Subdivision"),
            "subdivision_name":          get("Name of Subdivision"),
            "fiscal_year":               get("Year"),
            "report_link":               link,
            "property_tax_bonds":        get("Property Tax - Principal & Interest on Bonds"),
            "property_tax_other":        get("Property Tax - All Other Purposes"),
            "total_property_tax":        get("Total Property Tax Request"),
            "valuation":                 get("Valuation"),
            "outstanding_debt_principal":get("Outstanding Debt - Principal"),
            "outstanding_debt_interest": get("Outstanding Debt - Interest"),
            "outstanding_debt_total":    get("Outstanding Debt - Total"),
            "total_resources_available": get("Total Resources Available"),
            "total_disbursements":       get("Total Disbursments & Transfers"),
            "unused_budget_authority":   get("Unused Budget Authority"),
        }
        # Skip completely empty rows
        if record["county_name"] or record["subdivision_name"]:
            records.append(record)

    return records


def main():
    OUTPUT_DIR.mkdir(exist_ok=True)

    session = requests.Session()
    session.headers.update({
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
        "Referer": "https://www.nebraska.gov/auditor/reports/index.cgi?budget=1",
    })

    all_records = []

    for i, year in enumerate(YEARS, 1):
        raw_path = OUTPUT_DIR / f"{year}.csv"

        if raw_path.exists():
            print(f"[{i}/{len(YEARS)}] {year} — using cached raw file")
            raw_csv = raw_path.read_text(encoding="utf-8")
        else:
            print(f"[{i}/{len(YEARS)}] {year} — fetching...", end="", flush=True)
            raw_csv = fetch_year(session, year)
            if raw_csv is None:
                print(" SKIPPED")
                continue
            raw_path.write_text(raw_csv, encoding="utf-8")
            print(f" done ({len(raw_csv):,} bytes)")
            # Be polite to the server — 2 second pause between requests
            if i < len(YEARS):
                time.sleep(2)

        records = parse_transposed_csv(raw_csv)
        all_records.extend(records)
        print(f"    → {len(records):,} records parsed (total so far: {len(all_records):,})")

    if not all_records:
        print("No records collected. Exiting.")
        sys.exit(1)

    print(f"\nWriting {len(all_records):,} total records to {COMBINED_OUTPUT} ...")
    with open(COMBINED_OUTPUT, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=HEADERS)
        writer.writeheader()
        writer.writerows(all_records)

    print(f"Done! Output: {COMBINED_OUTPUT}")


if __name__ == "__main__":
    main()
