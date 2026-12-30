# School district income by source

_Run 2026-12-29. Kept apart from the main dataset._

Where 244 school districts get their General Fund money: local taxes, state aid, federal
grants and so on. It joins two sources that should not be mixed:

- **Actual income, 2023-24 and 2024-25**, from the yearly financial reports districts send
  to the Nebraska Department of Education. 16,464 figures by account code.
- **The 2025-26 budget**, from the filings in `../school_detail/`. The form names only three
  sources for the General Fund: property tax, state aid and motor vehicle taxes.

The Learning Community of Douglas and Sarpy Counties is not included. It has no report here.

## How accuracy was checked

| Check | Result |
|---|---|
| Accounts add to the state's section totals and grand total, every district and year | All |
| 2023-24 property tax in the filings against the state's reports | 217 of 241 the same, 22 more within 5% |
| All money available in 2023-24, filings against the state's reports | 147 of 241 the same, 88 more within 5% |
| 2024-25 state aid received against the state's aid list | 243 of 245 the same |
| 2025-26 state aid in the filings against the state's official list | 225 match, 8 match the calculated amount instead, 11 differ |
| 2025-26 motor vehicle taxes | Two programs agree and the figure is near last year's, or Claude read the page image. Four forms list none |

Two programs read the state aid and vehicle tax boxes. Claude, the AI system that built this,
entered both figures for 37 districts where the programs failed or disagreed, or where a
figure looked wrong. They are marked in `budget_2025_26.csv`. **No person has checked these.** One digit of Loup City's
state aid is blurred; it was read as the 0 in the official figure.

## Before using these numbers

- **Property tax is not comparable across years without care.** The state pays part of property
  tax bills through credits. A 2024 law (LB34) raised those credits statewide from $176 million
  in 2023-24 to $879 million in 2024-25, so property tax income fell while state income rose.
  The 2025-26 budget form counts all of it as property tax.
- **"State aid" is only the main school formula (TEEOSA).** Special education, credits and
  other state money are separate lines.
- **General Fund only.** Bond, building and school meal money is not here.
- **State aid that differs from the official list** is kept as filed. Papillion La Vista's form
  shows none; the official figure is $21,632,916. Osceola's $490,110 may be a typing error
  for $530,110.
- **There is no "everything else" figure for 2025-26.** In 14 filings the starting balance and the
  named sources add to more than the form's own total before property tax.
- **Mergers and splits.** Exeter-Milligan and Friend were separate until 2025-26 and have
  separate rows under one name. Sandy Creek and Lawrence-Nelson reported as one unified district
  until 2024; those 2023-24 rows have no `subdivision_name`.
- **Four districts reported few or no property tax credits for 2024-25:** Eustis-Farnam (none),
  Alliance, Bridgeport and Fairbury. Credits are under 10% of their property tax and credits
  combined; the middle district is at 36%. The credits may be inside their property tax line,
  which would make their local share look too high.
- **Two state totals about doubled in 2024-25:** Title I ($47 million to $110 million) and state
  apportionment ($60 million to $120 million, up in all 244 districts). The cause is not
  confirmed, so neither is a local story without more reporting.
- **A few amounts are negative**, as reported. The state can revise these reports later.

## Files

| File | What it is |
|---|---|
| `actual_income.csv` | One row per district, year and account. `line` is our plain-language grouping |
| `state_totals.csv` | The state's own totals, used by the checker |
| `budget_2025_26.csv` | The three sources on the 2025-26 form, with the official aid figures |
| `check_school_income.py` | Repeats the checks of totals, 2023-24 filings and 2025-26 state aid. Shares no code with the builder |
| `make_school_income.py` | Builds the three data files |
| `reading/` | The working scripts, raw box readings and settled readings, kept as a record. Rereading the PDFs also needs the filings and saved page words |

`state_district_id` is the state's own district number, useful for joining other school data.

## Source files

Downloaded 2026-12-29 from the Nebraska Department of Education. Put them in one folder, unzip
the two reports there, and run `python3 school_income/make_school_income.py FOLDER`.

- [afr2324.zip](https://sfos.education.ne.gov/FOS/Data/afr2324.zip) and
  [afr2425.zip](https://sfos.education.ne.gov/FOS/Data/afr2425.zip): annual financial reports
- [State aid calculated by system](https://www.education.ne.gov/wp-content/uploads/2025/02/2526SA_A1StateAidCalcBySystem.xlsx)
- [State aid to be paid, compared with 2024-25](https://www.education.ne.gov/wp-content/uploads/2025/02/2526SA_2526SAToBePaidBySystemComparedTo2425Paid.pdf)
