# Nebraska Local Government Budget Data

Budgets for Nebraska's counties, cities, schools, fire districts and other local governments, 1999–2000 through 2025–2026, with checks against the original filings and Nebraska Department of Revenue records.

**For reporting, use `nebraska_budgets_checked.csv`**, and read the warnings below first.

## Before you publish

- **Most records have not been checked.** Of 63,945 records, about 2,500 have had their valuation checked against the filing, mostly counties since 2014–15, and SIDs, fire districts, townships, airports, agricultural societies, cemetery districts and other special districts in 2025–26. (The `valuation_check` column does not yet reflect those 2025–26 checks.) For 2024–25 and 2025–26, valuations and property taxes were also compared with Department of Revenue figures wherever a government could be matched. Resources and spending were compared with the filings only for cities, villages, counties, school districts, the 47 statewide districts, five Omaha and Lincoln agencies, sanitary and improvement districts (SIDs), fire districts, townships, airport authorities, county agricultural societies, cemetery districts and 76 other special districts (hospital districts, public health departments, historical societies, redevelopment authorities, and road, drainage and similar districts), in 2025–26. Debt was too, except for cities, villages and counties. Everything else, including most other debt figures, is unchecked. Open the PDF in `report_link` before you publish a number.
- **Don't use Omaha-area school property taxes for 2009–10 through 2016–17.** The state's data leaves out the Learning Community's common levy for 11 districts in Douglas and Sarpy counties. Omaha Public Schools appears to drop from $226 million to $49 million, then rebound to $264 million. Statewide school and property tax trends that cross those years are wrong too.
- **Property tax is the amount requested, not the amount levied.** The two are usually close, but not always.
- **Zero or blank does not always mean $0.** It can mean the government filed no figures or the state's record is incomplete.
- **Don't compare unused budget authority before and after 2025–26 for counties and cities.** The state switched from tracking restricted funds to tracking property tax requests, so the column now measures something different.
- **SID debt includes warrants, which are IOUs, as well as bonds.** The 2014–15 forms asked only about bonds, and the forms since at least 2016–17 ask about warrants too. Don't compare SID debt across that change.
- **Fire district debt counts bonds only.** The form doesn't ask what a district owes on bank loans. In 2025–26, 18 districts report no bond debt but budget payments on loans or other debt.
- **Township, airport and agricultural society debt also counts bonds only.** In 2025–26, 78 of them report no bond debt but budget debt payments. The largest are the Antelope County Agricultural Society ($1,000,000), the Lancaster County Agricultural Society ($660,674) and the Cozad Airport Authority ($606,000).
- **Not every township or airport is here.** Places with no 2025–26 record include 15 Harlan County townships that levied no tax and the Omaha, Beatrice, Crete, Gothenburg and Sargent airports.
- **Three cemetery districts have tax rates above the usual legal limit for cemetery upkeep** in 2025–26, by our calculation: Bayard, Morning View and Tekamah. State law lets a county board or voters allow more, so ask before calling it a violation.
- **Public health departments' forms have no line for property tax, taxable value or debt.** A $0 or blank there does not mean the department reported none.
- **Hospital and other special district debt counts bonds only.** In 2025–26, 12 of them report no bond debt but budget debt payments. The largest are the Community Memorial ($1,894,644), Pender Community ($1,498,400) and Gothenburg ($1,368,049) hospital districts and the Hastings redevelopment authority ($1,204,968).
- **Don't treat Bell Creek Drainage District's figures as property tax.** Its 2024–25 form says the charge is a special assessment, and its "taxable value" of 1,211 since 2023–24 counts units of benefit, not dollars.
- **A flag is a lead, not an error**, and a record with no flag has not necessarily been verified.

[validation/README.md](validation/README.md) explains what was checked, what was found and what is left to do.

## Files

| File | What it is |
|---|---|
| `nebraska_budgets_checked.csv` | The data with 190 documented corrections and four checking columns |
| `nebraska_budgets_all.csv` | The state's data as downloaded, reshaped but never corrected |
| `validation/` | Corrections with evidence, flags, coverage by county, and comparisons with the Department of Revenue |
| `city_detail/` | Income, spending and debt detail read from the 2025–26 filings of every city and village |
| `county_detail/` | The same for all 93 counties, plus fund and department totals where they could be proved |
| `school_detail/` | Spending by fund for 244 school districts and the Learning Community, special education's share, and spending by purpose for the 28 whose filings were found to list it |
| `school_income/` | Where 244 school districts get General Fund money: actual income by source for two years from the Department of Education, and state aid in the 2025–26 budgets |
| `population/` | Census population estimates for every city, village and county, 2020 to 2025, for per-resident figures |
| `district_counties/` | Which counties each natural resources district, community college, educational service unit, fire district, cemetery district and other special district taxes, from the Department of Revenue |
| `sid_names/` | Subdivision names for the 160 Sarpy County SIDs that filed for 2025–26, from the county |
| `enrollment/` | Students in 244 school districts by grade, 2001–02 to 2025–26, from the Department of Education, for per-student figures |
| `raw/` | The state's yearly files. `raw/snapshots/` holds dated copies, including a partial 2026–27 not yet merged |
| `revenue/` | Department of Revenue spreadsheets used for comparison |

## Where the data comes from

`download_nebraska_budgets.py` is a bulk downloader for Nebraska local government budget data published by the [Nebraska Auditor of Public Accounts](https://auditors.nebraska.gov/). Fetches budget filings for all counties and all subdivisions across all available fiscal years (1999–2000 through 2025–2026) and reshapes the data into a single tidy CSV.

The source is the [Basic Budget Data Query](https://www.nebraska.gov/auditor/reports/index.cgi?budget=1) tool, which covers the ten most commonly requested fields from Nebraska local government budget forms:

- Property Tax Request (bond P&I and all other purposes)
- Assessed Valuation
- Outstanding Bonded Indebtedness
- Total Available Resources
- Total Disbursements & Transfers
- Unused Budget Authority

Subdivision types include: Counties, Cities and Villages, School Districts, Fire Districts, Sanitary Improvement Districts, Natural Resources Districts, Community Colleges, Airport Authorities, and more.

## Columns

Both data files have one record per subdivision per fiscal year (63,945 rows):

| Column | Description |
|---|---|
| `county_name` | Nebraska county the subdivision belongs to |
| `subdivision_type` | Category (e.g. Counties, Cities and Villages, School Districts) |
| `subdivision_name` | Name of the specific entity. Two renamed governments carry their newest name in every year of the checked file |
| `fiscal_year` | Fiscal year in `YYYY-YYYY` format |
| `report_link` | URL to the PDF budget form filed with the state (if available) |
| `property_tax_bonds` | Property tax requested for bond principal & interest |
| `property_tax_other` | Property tax requested for all other purposes |
| `total_property_tax` | Total property tax request |
| `valuation` | Assessed valuation of the subdivision |
| `outstanding_debt_principal` | Outstanding bonded debt principal |
| `outstanding_debt_interest` | Outstanding bonded debt interest |
| `outstanding_debt_total` | Total outstanding bonded indebtedness |
| `total_resources_available` | Total available resources |
| `total_disbursements` | Total disbursements and transfers |
| `unused_budget_authority` | Unused budget authority (`N/A` for school districts and some others) |

`nebraska_budgets_checked.csv` adds:

| Column | Description |
|---|---|
| `filing_status` | `reported`, `partial` (a main figure is zero or blank) or `no_data` (every amount is zero or blank) |
| `open_flags` | Number of unresolved warnings, listed in `validation/flags.csv` |
| `corrected_fields` | Fields changed from the state's data, including later amendments by six cities and two school districts, explained in `validation/corrections.csv` |
| `valuation_check` | How the valuation was checked (below) |

| `valuation_check` | Meaning |
|---|---|
| `not_checked` | Not compared with the filing |
| `software_match` | Software found the same or nearly the same number (within 1%) in the filing |
| `state_value_confirmed` | A reviewer read the filing and it matches the state's data |
| `corrected` | The state's value was wrong or missing and has been replaced |
| `state_value_removed` | The state's value was wrong and the filing gives no replacement |
| `not_on_filing` | The filing gives no usable valuation |

Numeric columns are stored as text. Schools have no valuation (`NA`) through 2008–09. Cast to `float` for analysis.

## Usage

Install the only dependency:

```bash
pip install requests
```

Run the downloader:

```bash
python3 download_nebraska_budgets.py
```

The script fetches one fiscal year at a time (all counties in a single request per year), with a 2-second pause between requests. Raw per-year CSVs are cached in `raw/` so re-running skips already-downloaded years. To re-fetch a year, delete its file, such as `raw/2025-2026.csv`. The state revises recent years, so save the old file in a dated folder under `raw/snapshots/` first. Don't delete the whole `raw/` directory, which also holds the dated snapshots.

Then rebuild the checked data and the comparison. Neither script needs any added packages:

```bash
python3 validate_budgets.py
```

```bash
python3 compare_revenue.py
```

`validate_budgets.py` stops if the state has changed a value that was already corrected, so the filing can be checked again.

Don't rerun `audit_county_valuations.py` or `ocr_unverified.py` casually. They overwrite `valuation_discrepancies.md`, including its hand-entered notes.

## Source Data Notes

- The CGI endpoint returns a transposed CSV (fields as rows, subdivisions as columns). The script pivots this into standard tidy format.
- `Multiple Counties` is a valid `county_name` for subdivisions that span county lines (e.g. community colleges, natural resources districts).
- The `report_link` column contains cleaned URLs. The raw data wraps these in Excel `=HYPERLINK(...)` syntax, which the script strips.
- 1999–2000 contains school districts only.

## License

MIT
