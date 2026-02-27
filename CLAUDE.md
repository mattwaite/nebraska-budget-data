# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Purpose

This project bulk-downloads Nebraska local government budget data from the Nebraska Auditor of Public Accounts website and reshapes it into a tidy, analysis-ready CSV.

- **Source**: `https://www.nebraska.gov/auditor/reports/index.cgi?budget=1` (CGI form, POST requests)
- **Output**: `nebraska_budgets_all.csv` — 63,934 rows covering all ~94 counties and all subdivisions across 27 fiscal years (1999-2000 through 2025-2026)

## Running the Downloader

```bash
python3 download_nebraska_budgets.py
```

The script is **idempotent**: raw per-year CSVs are cached in `raw/<year>.csv`. Re-running skips already-fetched years. To re-download from scratch, delete the `raw/` directory.

## Data Architecture

### Source format (raw CSVs in `raw/`)
The CGI endpoint returns a **transposed** CSV — rows are field names, columns are subdivisions:
```
County Name,     Adams County, Adams County, Antelope County, ...
Type of Subdivision, Counties, Cities and Villages, Counties, ...
Name of Subdivision, Adams County, Hastings, Antelope County, ...
Year,            2024-2025, 2024-2025, 2024-2025, ...
Property Tax..., 18243914, 8445921, ..., ...
```

### Output format (`nebraska_budgets_all.csv`)
Tidy long format — one row per subdivision per fiscal year:

| Column | Notes |
|---|---|
| `county_name` | The Nebraska county |
| `subdivision_type` | e.g. Counties, Cities and Villages, School Districts, Fire Districts |
| `subdivision_name` | Entity name |
| `fiscal_year` | Format: `YYYY-YYYY` |
| `report_link` | Direct PDF URL (cleaned from Excel `=HYPERLINK(...)` syntax) |
| `property_tax_bonds` | Property tax for bond P&I |
| `property_tax_other` | Property tax for all other purposes |
| `total_property_tax` | Sum of the above two |
| `valuation` | Assessed valuation |
| `outstanding_debt_principal/interest/total` | Bonded indebtedness |
| `total_resources_available` | Total available resources |
| `total_disbursements` | Total disbursements & transfers |
| `unused_budget_authority` | May be `N/A` for some subdivision types |

### Key implementation details
- `parse_transposed_csv()` pivots the source format into tidy records
- The `get()` closure inside the loop captures `row_map` and `i` — be careful if refactoring
- Numeric fields are stored as strings (the server returns them as decimals like `18243914.42`); cast to `float` as needed for analysis
- `"Multiple Counties"` is a valid county value for subdivisions that span county lines
- The `unused_budget_authority` field is `N/A` for school districts and some other types
- Python 3.9 compatibility required — use `Optional[str]` not `str | None`
