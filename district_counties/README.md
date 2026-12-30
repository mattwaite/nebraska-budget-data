# Counties taxed by districts that cross county lines

The auditor's data lists natural resources districts, community colleges and educational service
units under "Multiple Counties". `district_counties.csv` says which counties each one taxes: 427
rows for 46 districts. Join it to the budget data on `subdivision_type` and `subdivision_name`.

| Column | Meaning |
|---|---|
| `taxable_value_2025` | Taxable value inside both the district and the county |
| `taxes_levied_2025` | Property tax levied there, as the state lists it |
| `tax_rate_2025` | Dollars per $100 of taxable value |
| `note` | Filled in where a county's rate differs from the district's usual rate |

**Source:** the Nebraska Department of Revenue's 2025 list of taxing subdivisions,
`../revenue/taxsubdiv_allcnty_compvtr_2024-2025.xlsx`.

## How it was checked

- In all 93 counties, the districts of each kind add up to the county's taxable value. So every
  county is covered by all three kinds, with none missing.
- Each district's counties add to within 2% of the taxable value in its own budget.

## Before you use it

- **Don't use the Nuckolls County tax for Central Community College.** The list shows 20 cents per
  $100 there, for $2,875,019. The county set the rate at 20 cents instead of 2 cents by mistake, then
  found and fixed it, according to the [state audit of the county](https://auditors.nebraska.gov/APA_Reports/2026/CO65-12022026-July_1_2025_through_June_30_2026_Audit_Report_and_Management_Letter.pdf)
  for the year ending June 30, 2026 (management letter, page 3). At 2 cents, the tax is about $287,500.
  The file keeps the state's figure, with a note on that row. The audit doesn't say whether any tax
  statements went out with the wrong rate.
- **A district may tax only part of a county.** The file doesn't say which addresses.
- **Taxes levied can differ from taxes requested** in the budget data.
- The Educational Service Unit Coordinating Council collects no property tax, so it isn't here.
- Other kinds of districts that cross county lines, such as some hospital districts, aren't here.

`build_district_counties.py` rebuilds the file and repeats the checks.
