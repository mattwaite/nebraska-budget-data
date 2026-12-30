# County budget detail from the filed PDFs

_Run 2026-12-29, for budget year 2025-26. Kept apart from the main dataset._

Every county's filing shows where its money comes from, what it is spent on, and what was
actually spent in the two years before. This folder holds that for all 93 counties, plus
totals by fund and by department (sheriff, jail, clerk) where they could be proved.

## Results

- **All 93 counties have income, spending by type and purpose, reserves, property tax by
  fund, and debt:** 7,470 figures in `county_detail.csv`. All but 13 are in tables that
  add up. The 13 are Seward's for 2024-25, where the county's own form is $10,000 off.
- **92 of 93 match the state** on property tax, valuation, debt, resources and spending.
  Pawnee does not. The state has the crossed-out page (resources $11,586,084, spending
  $11,136,084); the replacement says $11,888,722.77 and $11,438,722.77. The checked
  file now uses the replacement; `nebraska_budgets_all.csv` keeps the state's figures.
- **Fund and department totals are partial:** 6,938 totals in `department_totals.csv`.
  A year is included only if its funds add up to the county's total, or its general-fund
  departments add up to the general fund.

| Counties that add up, of 93 | 2023-24 actual | 2024-25 actual | 2025-26 budget |
|---|---|---|---|
| Totals by fund | 68 | 63 | 68 |
| General-fund departments | 59 | 54 | 58 |

`department_coverage.csv` says which. Douglas, Lancaster and Sarpy, the three largest
counties, are among those with nothing at this level: their detail pages use other layouts.
A county missing here has not necessarily done anything wrong.

**No person has checked these pages yet.** Claude, the AI system that built this, entered
225 figures from page images the software could not read, listed in
`claude_corrections.csv`. **Start a human check with Kimball, Dodge, Johnson and Nance**,
which hold most of them.

## Amended budgets

The auditor reposted 20 county filings after the first copies were downloaded in March
2026. Fifteen are stamped "Amended": Banner, Box Butte, Boyd, Brown, Burt, Dawes, Dodge,
Johnson, Lancaster, Nance, Red Willow, Sarpy, Saunders, Washington and York. The state's
current totals for them are the amended ones, and so are these. Replaced pages stay in the
PDF with a line drawn through them; `filing_list.csv` lists the ones skipped. Banner's PDF
also holds its whole original budget, unmarked, on pages 96-169. Don't quote those pages.

## How accuracy was checked

| Check | Result |
|---|---|
| Rows and columns of every table | All add up except Seward 2024-25 |
| Scan reader against the PDF's own text, 3,350 figures | 16 missing and 18 apart by a dime or more, before hand-entered figures and repairs |
| Six pages compared with their images by Claude, all of Washington County's included | All right to within a dime |
| 27 fund and department totals compared with their images by Claude | All right |
| Department figures printed twice, on an overview and on the department's page: 1,278 in 22 counties | 1,272 agree; the other six are Platte's own error (below) |
| Line through the page, on every page behind a published figure | None used is crossed out |

## Before using these numbers

- **A budget is a ceiling, not a forecast.** Use `actual` figures for what was spent.
- **Totals include transfers** between a county's own funds. Subtract `Transfers out`, or
  the same dollars are counted twice.
- **A department total covers the general fund only.** A sheriff or road department may
  also be paid from other funds, and some counties contract for a sheriff or a jail. Check
  before comparing counties.
- **`department` is a standard name based on the state's code.** `name_on_form` is what the
  county wrote. Scanned names can have typos.
- **A department missing from a year that adds up** has zero on the form or is not listed.
  Garfield's sheriff, for example, has $154,702 for 2023-24 and a dash after that.
- **One fund code can cover two funds.** Cherry and Franklin each use 0650 for two. Tell
  them apart by `name_on_form`.
- **Cents from scans are not reliable.** The reader sometimes drops the last digit.
- **Passing the tests means the page was read correctly, not that the county was right.**
  Some forms disagree with themselves; `filings.csv` lists these under
  `county_tables_disagree`. In many counties transfers in do not equal transfers out for
  past years.

Forms worth a call to the county:

- **Douglas:** property tax is $219,335,634 on the cover and $245,257,865 in the summary.
- **Dodge:** operating spending is $27,988,296 on one page and $35,555,228 on another.
- **Blaine:** property tax is $812,152.96 on the cover and $821,652.96 in the summary.
- **Clay:** the form shows a negative transfer in of $9,551,869.67 for 2024-25. A note from the auditor
  says a mismatch in transfers was raised and not corrected as of 12/8/2025.
- **Platte:** the general-fund overview (page 38) puts the assessor's $557,635 on the
  election line, and the election office's $291,230 on the zoning line. The totals here
  come from the departments' own pages.
- **Thurston:** an auditor's email in the PDF says the county did not comply with the law
  on joint public hearings for property tax increases (77-1633).

## Files

| File | What it is |
|---|---|
| `county_detail.csv` | One row per figure, with year, table, item, page and whether totals agree |
| `department_totals.csv` | Totals by fund and by general-fund department |
| `department_coverage.csv` | Which counties and years add up at that level |
| `department_readings.csv` | Every fund and department total as read, proved or not. Working file; do not quote |
| `filings.csv` | One row per county: state comparison, amendments, problems, link |
| `claude_corrections.csv` | Figures Claude entered from page images |
| `filing_list.csv` | The filings, the pages used, crossed-out pages, and the state's totals |
| `scan_text/` | Words and positions read from the 279 pages used |

## Running it

`python3 county_detail/extract_county_detail.py` and then
`python3 county_detail/departments.py` rebuild the results. The first needs the PDFs, saved
in `pdf_cache/` under the names in `filing_list.csv`; the links are in `filings.csv`.

To read the scans again (macOS only):

1. `county_detail/read_scans.sh used` reads the 279 pages; seconds if they are here already.
2. `county_detail/read_scans.sh all` reads every scanned page, more than 6,000, into
   `pdf_cache/county_scans/`. Then run `python3 county_detail/departments.py read`.
3. `county_detail/read_scans.sh totals` rereads pages in counties that do not add up at
   higher resolution. Then run `departments.py read` again.

For a new year, the page numbers in `filing_list.csv` have to be found again and crossed-out
pages listed. The scripts run on this computer. Images of some pages were also shown to
Claude, which is an outside service. The filings are public records.
