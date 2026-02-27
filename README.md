# Nebraska Local Government Budget Data

Bulk downloader for Nebraska local government budget data published by the [Nebraska Auditor of Public Accounts](https://auditors.nebraska.gov/). Fetches budget filings for all counties and all subdivisions across all available fiscal years (1999–2000 through 2025–2026) and reshapes the data into a single tidy CSV.

## Data

The source is the [Basic Budget Data Query](https://www.nebraska.gov/auditor/reports/index.cgi?budget=1) tool, which covers the ten most commonly requested fields from Nebraska local government budget forms:

- Property Tax Request (bond P&I and all other purposes)
- Assessed Valuation
- Outstanding Bonded Indebtedness
- Total Available Resources
- Total Disbursements & Transfers
- Unused Budget Authority

Subdivision types include: Counties, Cities and Villages, School Districts, Fire Districts, Sanitary Improvement Districts, Natural Resources Districts, Community Colleges, Airport Authorities, and more.

## Output

Running the script produces `nebraska_budgets_all.csv` (~63,900 rows) with one record per subdivision per fiscal year:

| Column | Description |
|---|---|
| `county_name` | Nebraska county the subdivision belongs to |
| `subdivision_type` | Category (e.g. Counties, Cities and Villages, School Districts) |
| `subdivision_name` | Name of the specific entity |
| `fiscal_year` | Fiscal year in `YYYY-YYYY` format |
| `report_link` | URL to the PDF budget form filed with the state (if available) |
| `property_tax_bonds` | Property tax levied for bond principal & interest |
| `property_tax_other` | Property tax levied for all other purposes |
| `total_property_tax` | Total property tax request |
| `valuation` | Assessed valuation of the subdivision |
| `outstanding_debt_principal` | Outstanding bonded debt principal |
| `outstanding_debt_interest` | Outstanding bonded debt interest |
| `outstanding_debt_total` | Total outstanding bonded indebtedness |
| `total_resources_available` | Total available resources |
| `total_disbursements` | Total disbursements and transfers |
| `unused_budget_authority` | Unused budget authority (`N/A` for school districts and some others) |

Numeric columns are stored as decimal strings as returned by the state website. Cast to `float` for analysis.

## Usage

Install the only dependency:

```bash
pip install requests
```

Run the downloader:

```bash
python3 download_nebraska_budgets.py
```

The script fetches one fiscal year at a time (all counties in a single request per year), with a 2-second pause between requests. Raw per-year CSVs are cached in `raw/` so re-running skips already-downloaded years. To re-fetch everything from scratch, delete the `raw/` directory.

## Source Data Notes

- The CGI endpoint returns a transposed CSV (fields as rows, subdivisions as columns). The script pivots this into standard tidy format.
- `Multiple Counties` is a valid `county_name` for subdivisions that span county lines (e.g. community colleges, natural resources districts).
- The `report_link` column contains cleaned URLs. The raw data wraps these in Excel `=HYPERLINK(...)` syntax, which the script strips.
- Data availability for older years (especially 1999–2000) may be sparser than recent years.

## License

MIT
