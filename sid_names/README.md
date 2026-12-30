# Neighborhood names for Sarpy County SIDs

People know a sanitary and improvement district (SID) by its subdivision, not its number.
`sarpy_sid_names.csv` gives the county's description of each of the 160 Sarpy County SIDs that filed
for 2025-26. Join it to the budget data on `county_name` and `subdivision_name`.

| Column | Meaning |
|---|---|
| `county_description` | The subdivision or subdivisions, as the county words it |
| `county_location` | The city or county the lookup lists beside it. Blank for two |

**Source:** Sarpy County's [SID lookup](https://apps.sarpy.gov/sidslookup/), read December 30, 2026.

- The lookup says Papillion annexed SID 232 and cites the same city ordinance for SID 191. Both still filed
  2025-26 budgets.
- SID 285 is listed twice, in Gretna and Papillion.
- Names for other counties aren't here. Douglas County has an address search but we found no full list.
