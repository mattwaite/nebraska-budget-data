# School district spending from the filed PDFs

_Run 2026-12-29, for budget year 2025-26. Kept apart from the main dataset._

28,275 figures from the 2025-26 filings of 244 school districts and the Learning Community
of Douglas and Sarpy Counties. Each filing shows three years: 2023-24 actual, 2024-25
actual or estimated, and the 2025-26 budget.

## What is here

- **Spending by fund**, for all 245, with cash left over.
- **Special education's share of General Fund spending**, except for Blue Hill and Broken Bow
  in 2025-26 (they amended the budget without updating the split) and Omaha in 2024-25
  (the form shows none). The Learning Community's form has no such line.
- **General Fund spending by purpose** (instruction, transportation, principals and so on),
  for the 28 districts whose filings include that worksheet. Most leave it out. To find
  them, the text of every filing was searched, and Claude looked at pages that
  software could not identify. A badly scanned one could still have been missed.

Three districts left earlier years blank: Exeter-Milligan-Friend (2023-24 and 2024-25),
Lawrence-Nelson (2023-24) and Sandy Creek (2023-24). The first merged from two districts for
2025-26; the other two reported as one unified district until 2024.

## How accuracy was checked

| Check | Result |
|---|---|
| Money in, money out and cash left balance for every fund and year | All |
| Funds add to the filing's total | All |
| 2025-26 spending and resources against `nebraska_budgets_checked.csv` | All 245 match |
| Purposes add to the General Fund, three years each | All 28 |
| No fund has a figure in a box the form blacks out (a test of fund names) | All |
| Special education lines match the fund page, 28 worksheets | All |
| 15 random pages compared with their images by Claude, 8 of them with a repaired fund name | All match |

**No person has checked these pages yet.** Software read most of them. Claude, the AI system
that built this, entered 1,890 figures from page images or page text, listed in
`claude_entered.csv`. On pages it typed by hand, General Fund spending other than special
education and past year-end balances were calculated from the figures beside them.

Adding up cannot always catch a figure filed under the wrong fund. The software misread some fund
names, and those were settled by the row's position on the form.

## Before using these numbers

- **Fund totals include transfers.** Money moved from the General Fund to Depreciation or
  Activities is counted in both. The form does not give one figure for transfers.
- **A budget is a ceiling.** Many districts budget every dollar in their smaller funds. The
  median district spent 75% of its 2023-24 budget. Use `actual` figures for what was spent.
- **`actual_or_estimated` is often an estimate.** Budgets are filed as the year ends.
- **Some budget lines are not spending plans.** A few worksheets list "Headroom", "Reserves"
  or "Budget Authority": room to spend, not a purpose. Sidney's come to $6.55 million. Labels
  a district wrote in are marked `Written in:`.
- **`property_tax` is after the county treasurer's 1% commission**, so it is a little lower
  than the tax request in the main data.
- **`resources_before_property_tax` includes the starting balance.** It is not yearly income.
- **School years run September through August.**
- **Boyd County's extra fund** is labeled only "CICF" on its form.
- **The Learning Community's filing opens with an auditor's letter** saying its budget had
  numerous errors. The corrected pages are used here, not the struck-out originals.

## Files

| File | What it is |
|---|---|
| `school_detail.csv` | One row per figure. `table` is `funds` or `general_fund` (by purpose) |
| `filings.csv` | One row per filing: how it was read, notes, link |
| `claude_entered.csv` | The figures Claude entered |
| `check_school_detail.py` | Repeats the checks above. Shares no code with the reader |
| `reading/` | The working scripts and readings, kept as a record |

`python3 school_detail/check_school_detail.py` checks the data. In `reading/`,
`python3 gf_final.py && python3 build_detail.py` rebuilds it from the saved readings.
Rereading the PDFs also needs the filings, `tesseract`, and for a few pages macOS. For a new year, plan to
adapt those scripts.
