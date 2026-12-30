# City budget detail from the filed PDFs

_Run 2026-12-29, for budget year 2025-26. Kept apart from the main dataset._

The state's data has about ten numbers per city. The filed PDFs also show where the money
comes from, what it is spent on, and what was actually spent in earlier years. This folder
holds that detail for every city and village: 69,444 figures from 527 filings (524 for
2025-26, plus three earlier ones from Blair).

## Results

- **523 of the 524 cities and villages have complete figures**, and in all of them rows and
  columns add up and pages agree with each other. The other, Anoka, filed a waiver
  instead of a budget.
- **508 match the state's totals.** Ten do not (below), and the state has no totals for six.
- **No person has checked these pages yet.** Claude, the AI system that built this, read
  the page images for 63 filings the software could not settle. In 24 it entered 265
  figures, listed in `claude_corrections.csv`; in 39 it set aside crossed-out or
  repeated pages, listed in the script. **Start a human check with Valley, Smithfield and
  South Bend**, which hold most of those figures. Some blurry digits in Valley were
  settled by what the rows and columns had to add up to.

## How accuracy was checked

| Check | Result |
|---|---|
| Scan reader against the PDF's own text, 171 filings | 15 of 23,057 figures wrong; the totals caught all 15 |
| Figures from PDF text against the form's printed line numbers | All 13,851 lines match |
| Property tax against the state's figure | All agree; Smithfield subtracted the 1% fee instead of adding it |
| 24 random pages compared with their images by Claude | 23 right to within a dollar; the other, from Valley, had failed the tests and Claude has since entered it |
| Pages after 14, which the reader skips, searched for more budget pages | None missed; Hallam has a second, matching copy |
| Automatic repairs compared with the page by Claude | All right |

Images made from text PDFs are cleaner than real scans, so expect a few more misreads in
scans. A figure on the wrong line of the income page would still add up, so scans were
also searched for figures on blank or shaded lines (none) and for neighboring lines that
split the years between them (10 scans, all placed as the form shows).

## Where the state's totals differ from the filing

| City | Filed resources | State resources | Filed spending | State spending |
|---|---|---|---|---|
| Alliance | 96,610,418.60 | 98,033,234.60 | 74,123,567.00 | same |
| Beatrice | 106,096,478.00 | 102,186,478.00 | 81,246,272.00 | 76,957,272.00 |
| Chadron | 28,339,679.65 | 27,923,052.64 | 17,691,804.35 | 16,067,194.23 |
| Doniphan | 3,287,264.24 | 2,859,264.24 | 1,983,691.00 | 1,458,691.00 |
| Hampton | 3,080,837.63 | 2,498,637.63 | 1,973,052.52 | 1,390,852.52 |
| Hooper | 4,036,699.74 | 3,990,517.47 | 2,308,591.00 | same |
| Hyannis | 5,090,788.68 | same | 4,792,670.00 | 4,776,170.00 |
| Lyons | 5,719,105.22 | same | 4,650,951.00 | 4,012,551.00 |
| Ragan | 189,903.56 | 192,370.23 | 151,033.00 | same |
| Steele City | 1,491,497.55 | 1,491,297.55 | 1,491,000.00 | same |

Beatrice, Chadron, Doniphan, Hampton, Hyannis and Lyons amended their budgets in September
2026, and the state still has the original. Alliance, Hooper and Ragan replaced a page, and
the state has the crossed-out one. Steele City's is a $200 difference in the state's figure.
`nebraska_budgets_checked.csv` now uses the filed figures; `nebraska_budgets_all.csv` keeps
the state's.

The state has no totals for Burton, Gandy, Lorton, South Bend and Stockham, but all five
filed budgets, and they are here.

## Before using these numbers

- **A budget is a ceiling, not a forecast.** The median city spent 59% of its 2023-24
  budget. Use `actual` figures for what a city spent. Thirty appear to have spent more
  than they budgeted; check for an amended budget before reporting that.
- **Totals include transfers** between a city's own funds. Subtract `transfers_out` or
  the same dollars are counted twice.
- **Utilities can be a large share.** Some cities list them on the spending page, others
  in `utilities`.
- **`actual_or_estimated` is often an estimate.** Cities file before the year is final.
- **Passing the tests means the page was read correctly, not that the city was right.**
  Springfield's form lists $28,063,000 in sales tax for 2024-25, against $1.1 million
  the year before.
- **Four cities file two-year budgets.** For Lincoln and La Vista the actual columns are
  2022-23 and 2023-24, a year older than elsewhere. Each form's second adopted year
  (2024-25 for those two, 2026-27 for Fremont and Nenzel) is left out. Always use `budget_year`, not the column's position.
- **Omaha budgets by calendar year.** Its 2026 budget appears here as 2025-2026.
- **Cents from scans are not reliable.** The reader sometimes drops the last digit.
- **South Bend's village board had not approved its budget** when it was filed, according
  to the auditor's letter in the same PDF.
- **Auburn's Water reserve is out of date on its own form.** The city raised Water spending
  by $220,000 but left the old reserve, so its utility figures are marked `no`.
- **Smithfield's balances do not carry from year to year** on its own form.

## Blair's debt

The state recorded $41,334,933.86 for both 2022-23 and 2024-25, with $56.9 million
between them. Both match the city's own cover pages, so the state copied them
correctly. The city may have carried an old figure forward; ask before using it.

## Files

| File | What it is |
|---|---|
| `city_detail.csv` | One row per figure, with year, purpose, type, page and whether totals agree |
| `filings.csv` | One row per filing: how it was read, state comparison, problems, link |
| `claude_corrections.csv` | Figures Claude entered from the page image. `ALL` clears a table first |
| `filing_list.csv` | The filings and the state's totals for them |
| `scan_text/` | Words and positions read from the page images |

## Running it

1. `python3 city_detail/get_filings.py` lists the filings and downloads any missing ones.
2. `city_detail/read_scans.sh` reads the page images. macOS only; about 20 minutes.
3. `python3 city_detail/extract_city_detail.py` builds the two result files.

For a new year, look at every filing marked `CHECK BY EYE` in `filings.csv` and list its
crossed-out pages under `CROSSED_OUT` in the script. The scripts read everything on this
computer. For the 2025-26 review, images of some pages were also shown to Claude, which
is an outside service. The filings are public records.
