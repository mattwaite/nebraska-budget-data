#!/usr/bin/env python3
"""
List every 2025-26 city and village filing, and download any not yet cached.

Writes filing_list.csv. PDFs go to pdf_cache/, which git ignores.
Usage: python3 city_detail/get_filings.py
"""

import csv
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CACHE = ROOT.parent / "pdf_cache"
HOST = "https://auditors.nebraska.gov/Budgets_Filed/"
YEAR = "2025-2026"
# Earlier filings read to answer a question about one city.
EXTRA = {("Washington County", "Blair"): {"2022-2023", "2023-2024",
                                          "2024-2025"}}


def file_name(link: str) -> str:
    return urllib.parse.unquote(link.rsplit("/", 1)[-1])


def fetch(link: str) -> str:
    """Download one filing. Returns the problem, or an empty string."""
    path = CACHE / file_name(link)
    if path.exists():
        return ""
    if not link.startswith(HOST):
        return "unexpected address"
    request = urllib.request.Request(
        urllib.parse.quote(link, safe=":/%"),
        headers={"User-Agent": "Mozilla/5.0"})
    problem = ""
    for wait in (0, 5, 20):
        time.sleep(wait)
        try:
            data = urllib.request.urlopen(request, timeout=120).read()
        except Exception as error:
            problem = str(error)
            continue
        if data[:5] != b"%PDF-":
            return "not a PDF"
        path.write_bytes(data)
        return ""
    return problem


def main() -> None:
    with open(ROOT.parent / "nebraska_budgets_checked.csv", newline="",
              encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f)
                if r["subdivision_type"] == "Cities and Villages"
                and r["report_link"] and (
                    r["fiscal_year"] == YEAR or r["fiscal_year"] in
                    EXTRA.get((r["county_name"], r["subdivision_name"]), ()))]
    with ThreadPoolExecutor(4) as pool:
        problems = list(pool.map(lambda r: fetch(r["report_link"]), rows))
    with open(ROOT / "filing_list.csv", "w", newline="",
              encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["file", "county_name", "subdivision_name", "fiscal_year",
                    "tax", "resources", "disbursements", "filing_status",
                    "link", "download_problem"])
        for r, problem in zip(rows, problems):
            w.writerow([file_name(r["report_link"]), r["county_name"],
                        r["subdivision_name"], r["fiscal_year"],
                        r["total_property_tax"],
                        r["total_resources_available"],
                        r["total_disbursements"], r["filing_status"],
                        r["report_link"], problem])
    bad = [(r["subdivision_name"], p) for r, p in zip(rows, problems) if p]
    print(f"{len(rows)} filings listed, {len(bad)} not downloaded", bad)


if __name__ == "__main__":
    main()
