# Counties taxed by districts that can cross county lines

The auditor's data lists natural resources districts, community colleges and educational service
units under "Multiple Counties". It lists each fire district, and almost every cemetery district,
under one county even if it taxes several. `district_counties.csv` says which counties each one
taxes: 1,244 rows for 591 districts. Of the 410 fire districts, 171 tax property in more than one
county. So do 13 of the 82 cemetery districts that request property tax. It also lists 53 hospital, historical, road, drainage and other special
districts that request property tax. Join it to
the budget data on `subdivision_type` and `subdivision_name`.

| Column | Meaning |
|---|---|
| `taxable_value_2025` | Taxable value inside both the district and the county |
| `taxes_levied_2025` | Property tax levied there, as the state lists it |
| `tax_rate_2025` | Dollars per $100 of taxable value |
| `note` | Filled in where a county's rate differs from the district's usual rate |

**Source:** the Nebraska Department of Revenue's 2025 list of taxing subdivisions,
`../revenue/taxsubdiv_allcnty_compvtr_2024-2025.xlsx`.

## How it was checked

- Natural resources districts, community colleges and educational service units each cover the whole
  state. In all 93 counties, each of those three kinds adds up to the county's taxable value, so none
  is missing.
- Fire districts cover the land outside cities and villages. In all 93 counties, fire districts,
  cities and villages together cover at least 99.99% of the taxable value, so none is missing there
  either. In most counties they add to more than 100%, because some fire districts also include a city
  or village.
- Each district's counties add to within 2% of the taxable value in its own budget, except three
  fire districts. Crawford's budget leaves out Sioux County, Cairo's leaves out Howard County, and
  Table Rock's adds the village.
- Cemetery districts don't cover the whole state, so there is no such check for them. Every cemetery
  district on the list that levies a tax matches one that filed a budget.
- The 53 other special districts don't cover the whole state either. Counties often list them under
  general names, such as "Historical Society", so each was matched by name and total taxable value.
- Counties list the same fire
  district under different names, so its rows are joined by the state's code and name. All 641
  rows belong to a district that filed a budget.

## Before you use it

- **Don't use the Nuckolls County tax for Central Community College.** The list shows 20 cents per
  $100 there, for $2,875,019. The county set the rate at 20 cents instead of 2 cents by mistake, then
  found and fixed it, according to the [state audit of the county](https://auditors.nebraska.gov/APA_Reports/2026/CO65-12022026-July_1_2025_through_June_30_2026_Audit_Report_and_Management_Letter.pdf)
  for the year ending June 30, 2026 (management letter, page 3). At 2 cents, the tax is about $287,500.
  The file keeps the state's figure, with a note on that row. The audit doesn't say whether any tax
  statements went out with the wrong rate.
- **Ask before using the odd fire rates.** Bellwood and Campbell have a different rate in one county
  than in the others. The `note` column marks them. We don't know why.
- **A district may tax only part of a county.** The file doesn't say which addresses.
- **Taxes levied can differ from taxes requested** in the budget data.
- The Educational Service Unit Coordinating Council and two cemetery districts, Plainfield and Union
  Lincoln Precinct, collect no property tax, so they aren't here.
- Three special districts that request property tax aren't here. The Arapahoe and Beaver City redevelopment
  authorities are counted with their cities, and Bell Creek Drainage District isn't on the state's list.
- Public health departments aren't here. They collect no property tax.
- SIDs, townships, airport authorities, agricultural societies and five Omaha and Lincoln agencies aren't here.

`build_district_counties.py` rebuilds the file and repeats the checks.
