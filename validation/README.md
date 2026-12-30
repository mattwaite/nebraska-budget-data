# Validation status

_Last updated 2026-12-30. Counts come from `python3 validate_budgets.py`,
then `python3 compare_revenue.py`._

## Do not use before reading this: Omaha-area schools, 2009-10 to 2016-17

The Auditor's property tax totals for 11 districts in Douglas and Sarpy counties
leave out the Learning Community's common levy, their main property tax in those
years. Omaha Public Schools appears to drop from $226 million to $49 million in
2009-10 and rebound to $264 million in 2017-18. Neither happened as shown. The
Auditor's statewide school total is about $500 million (22%) below Revenue's in
both 2015 and 2016, the two affected years Revenue's file covers. All 88 records
are flagged `common_levy_missing`. The repeal took effect July 1, 2017
([LB1067 fiscal note](https://www.nebraskalegislature.gov/FloorDocs/104/PDF/FN/LB1067_20160401-115159.pdf)).

## What is verified so far

**Against filed PDFs:** county valuations from 2014-15 on, 1,115 of 63,945
records. Most were compared by software; 44 were read by eye. Three county budget
totals were also checked. So were 69 filings from other governments for
2024-25 and 2025-26, for valuation and property tax only, 363 sanitary and improvement
districts, 408 fire districts, 447 townships, airports and agricultural societies, 82 cemetery districts, and 56 other special districts, for
2025-26 (below). The `valuation_check` column does not reflect those last five checks.

**Against the Department of Revenue:** an independent source, built from what
county officials certify as levied.

- **Completeness, tax year 2025** (fiscal 2025-26): of 2,266 taxing governments and
  levies Revenue lists, 2,251 match an Auditor record and 9 are part of a county's
  budget. Six have no match, worth $1.1 million of $5.6 billion. In 2024, 8 of
  2,265 have none.
- **Agreement, 2025:** 2,232 of 2,274 matched governments agreed at first (valuation
  within 5%, tax within 10% or $1,000). All 42 others were checked against their
  filings (below). After corrections and matching fixes, 2,250 agree.
- **Agreement, 2024:** 2,243 of 2,269 agree. All 27 that did not were checked too, and
  one was corrected into agreement. One of the 8 with no match is not missing: it is
  the Harlan County part of Oxford's redevelopment authority.
- **County valuations, 2015 to 2025:** 1,019 of 1,023 are within 1%. The largest
  gap is Seward 2016-17 (11% low): the county's own form repeats the prior year's
  superseded figure.

**Not verified:** debt, resources and disbursements for most governments and years; any
government that levies no property tax (Revenue does not list most of them); and
individual governments other than counties before 2024.

## The 69 disagreements with Revenue

Each filing was opened and read: 42 for 2025-26 and 27 for 2024-25. Details are in
the two `lead_checks_*.csv` files.

| Outcome | 2025-26 | 2024-25 | Meaning |
|---|---|---|---|
| `state_error` | 9 | 2 | The state's valuation is not what the filing shows. Corrected |
| `blank_on_form` | 6 | 1 | The government left the valuation blank. Five were filled from the assessor's certificate in the same filing. Byron's building district attached none, and Sutton fire attached one of two |
| `no_tax_requested` | 10 | 8 | No property tax, so no current valuation was reported. Not an error |
| `counting_difference` | 6 | 3 | The sources, or our comparison, count territory or tax differently |
| `filing_in_doubt` | 2 | 1 | The state matches the form, but the form leaves out a second county (Crawford, Cairo and Avoca fire) |
| `later_change` | 3 | 5 | Revenue's valuation differs from the August certificate the budget used |
| `revenue_in_doubt` | 2 | 0 | Revenue's figure looks wrong or incomplete |
| `tax_unexplained` | 4 | 7 | The state matches the form, but a different amount was levied. Ask the county |

Three of the 2025-26 state errors came from crossed-out cover pages the state kept.
In 2024-25 the state gave Plainfield Cemetery District (York County) the valuation
of Thayer Cemetery District. Plainfield's form is blank, so the corrected value is
blank too, and `valuation_check` says `state_value_removed`.

Only valuation and property tax were checked, not debt or spending.

## County valuation review

The March audit listed 27 discrepancies. All 27 filings were read by eye:

- **8 were errors in the state's data.** They are in `corrections.csv`.
- **19 were errors in our audit.** The state's number was right. OCR had read a
  different number on the page, or one the auditor had struck out and replaced.

The audit also treated differences under 1% as matches. Fifteen "matches" differ
by $1 or more: 7 are one-digit errors in the state's data (now corrected), 7 are
right, and Johnson County 2022-23 disagreed with its cover form. Revenue's figure
supports the form, so it is corrected too. Revenue is within 0.4% of every
corrected county valuation.

Every by-eye check, with its PDF page and outcome, is in `reviewed.csv`.

Holt 2025-26 and Madison 2022-23, listed as unverifiable, match their filings.

`valuation_discrepancies.md` predates this review. **Do not cite its "PDF Value"
column**, and note that re-running either audit script overwrites the file,
including its hand-entered "Valid" column.

## Other county flags

Three more flagged county budgets were compared with their filings:

- **Gosper 2020-21 and Saunders 2018-19:** the state holds totals from a page that
  was crossed out and revised. Corrected. Other governments may have the same
  problem, and it is invisible unless the old figures look wrong.
- **Brown 2018-19:** the state matches the filing, but the filing shows resources
  jumping from $52.7 million to $72.3 million. Ask the county before using it.

Still open: Fillmore 2012-13 valuation (looks like an extra digit, and causes the
Fillmore 2013-14 flag), Webster 2013-14 disbursements, Merrick 2006-07 (zero
property tax, no PDF), McPherson 2010-11 and Phelps 2009-10 valuations.

## The 2025-26 refresh

The state revises its files after budgets are first posted. The main dataset now uses
its 2025-26 file as downloaded 2026-12-29, replacing the one from 2026-02-27. Both are
in `raw/snapshots/`. No other year changed.

- **Eleven more governments**, 2,377 in all. Among them are the Learning Community, and
  the Homer, Walthill and Humboldt Table Rock Steinauer schools.
- **No property tax or valuation changed** for a government in both files.
- **50 governments have revised resources or spending.** The 14
  counties among them filed amended budgets (see `county_detail/README.md`). We have not
  checked the other 36, except for the school districts among them (below). The largest percentage change among schools is Louisville
  Public Schools, whose spending went from $19.6 million to $55.1 million.
- **Unused budget authority changed for 595 governments**, nearly every county and city.
  February's file appears to hold the authority they started the year with; the new one
  holds what is left for next year. In 45 of the 50 county filings with readable text,
  the new figure is on the "available for future years" line. City filings were not
  checked.
- **That column has a new meaning.** The 2025-26 county form converts "restricted funds
  authority" into "property tax request authority". Do not compare counties or cities
  across 2024-25 and 2025-26.
- **Two governments were renamed.** Elwood Rural Fire Protection District is now Gosper
  County Rural Fire District 1, and Cheyenne County Historical Society is now Historical
  Association. The checked file uses the new names for every year. The amounts and the
  filing are the same under both names.
- **One link was repaired.** The state's new link for Gordon Rural Fire District is
  broken, so the checked file keeps the February one.

## City and county totals corrected to the filings

Reading every 2025-26 city and county filing turned up 11 governments whose resources or
spending differ from the state's data. The checked file now uses the filing for all 11
(16 figures). They are not all state mistakes:

- **Six amended their budgets in September 2026**, weeks before the year ended: Beatrice,
  Chadron, Doniphan, Hampton, Hyannis and Lyons. The state still has the original budget.
  We use the amended one because the state does so elsewhere, as with Papillion, Auburn
  and 15 counties. For the budget as first adopted, use `original_value` in
  `corrections.csv`, except Beatrice's resources: the original page says $102,086,478, and
  the state has $102,186,478.
- **Four replaced a page, with no amendment stamp:** Alliance, Hooper, Ragan and Pawnee
  County. The state has the crossed-out page.
- **Steele City** is $200 off in the state's data, with no crossed-out page.

Property tax, valuation and debt on all 11 covers match the state.

## School budgets and debt checked against the filings

All 245 school filings for 2025-26 were compared with the state's total budget, resources
and bond debt. Results are in `school_filings_2025_check.csv`, and nine districts have
corrections (12 figures).

- **Total budget: 243 of 245 match.** Fullerton and Southern Valley amended their budgets
  in July and August 2026, and the state still has the old totals.
- **Bond debt: 243 of 244 match.** The state left out Bertrand's interest. The Learning
  Community's form has no place to report debt.
- **Resources: 237 of 245 match.** Besides Fullerton and Southern Valley, the state is
  wrong for McCool Junction, Wahoo, South Sioux City, Pawnee City, Mead and Hampton.
- **Crossed-out totals mislead software.** On eight amended filings, the printed total is
  crossed out and the new one is typed beside it. Software reads the old number.
- **How they were read:** software read 174 filings, and Claude, an AI model, looked at page
  images for the other 71, including all 27 stamped as amended. No person has checked them.

Only 2025-26 was checked. Sandy Creek's 2024-25 debt ($232,072, then $2,320,504 a year
later) may be missing a digit.

## Statewide district budgets and debt checked against the filings

All 47 filings from natural resources districts, community colleges and educational service units
for 2025-26 were compared with the state's total budget, resources and bond debt. Results are in
`district_filings_2025_check.csv`.

- **All 47 match** on budget, resources and debt, apart from 50 cents of Lower Republican NRD's
  interest.
- **One correction in an earlier year.** The state has $0 for Upper Republican NRD's 2024-25 debt;
  the filing says $28,820,673.80. Other earlier years were not checked.
- **Some debts match the form but look doubtful.** Northeast Community College and South Platte NRD
  report no bond debt but budget bond payments. Papio-Missouri River and Upper Republican NRDs list
  too little interest for it to be all their future interest.
- **How they were read:** Claude, an AI model, looked at images of every cover and totals page.
  Software separately confirmed every budget and resources total. No person has checked them.

## Sanitary and improvement district filings

All 370 filings for 2025-26 were compared with the state's property tax, valuation, debt, budget
and resources. Results are in `sid_filings_2025_check.csv`.

- **356 of 363 budgets match,** six of them with resources off by less than $1. Seven districts
  have corrections (11 figures): Douglas 535, 559 and 573, and Sarpy 34, 264, 274 and 317.
- **Seven filed a one-page waiver** and have no figures: Colfax 1, Douglas 640 and 641, Lancaster 3,
  Sarpy 378 and 382, and Washington 6. The state shows them as zeros.
- **Debt includes registered warrants,** which are IOUs, as well as bonds. The 2011-12 and 2014-15
  forms we opened asked only about bonds; those from 2016-17 on ask about both. Some jumps in debt
  may come from the form.
- **Some debts match the form but look doubtful.** Douglas 177 and Knox 1 report $0 but budget
  $120,000 and $45,000 in bond payments. Sarpy 353, Stanton 1, Douglas
  135 and Hall 2 report $0 but budget $151,000 to $439,000 in other debt payments. Douglas 258 requests
  $4,513.02 for bonds but lists none. Of the districts with debt, 33 list interest under 3% of
  principal, and four list none (Douglas 619, Sarpy 92, 163 and 268).
- **Budgets may count money twice.** Some districts appear to pay a bill with a warrant, then budget
  again to repay it. That is our reading of the forms, not a finding.
- **How they were read:** software confirmed every figure in 288 filings. For the other 75, Claude,
  an AI model, looked at page images for the figures in the `read_by_eye` column. No person has
  checked them.

**One-year gaps in older debt.** In 18 cases, debt drops to $0 for one year and then returns. Each is
in `reviewed.csv`.

- Three are state errors, now corrected: Douglas 540 and 544 in 2014-15, and Sarpy 65 in 2018-19.
- Ten forms really say $0 or are blank, so the state's data matches them. Notes on two say bonds were
  about to be issued.
- Five have no PDF online: Cass 1 (2001-02), Douglas 443 and Sarpy 204 (2005-06), Sarpy 212 (2007-08)
  and Gosper 1 (2009-10).

Another 18 gaps last two years or more. Those filings were not opened.

## Five Omaha and Lincoln agencies

The 2025-26 filings of the state's five largest "Miscellaneous Districts" were compared with its property tax,
valuation, debt, budget and resources: Omaha's transit authority, the Omaha-Douglas and
Lincoln-Lancaster public building commissions, and Lancaster County's railroad safety district and
jail agency. Results are in `agency_filings_2025_check.csv`.

- **One 2025-26 correction.** The state's resources for the Omaha-Douglas commission come from a
  crossed-out page and are $1,000 too low.
- **Don't calculate a tax rate for the jail agency.** It taxes the whole county for part of its bonds and
  only Lincoln for the rest. The state's valuation is sometimes the county's alone and sometimes
  appears to add the two together.
- **Six odd older debts were opened.** The state had $0 for the jail agency in 2021-22; the form says
  $33,987,100 (corrected). The other five match their forms but may mislead. Details are in `reviewed.csv`.
- **The transit authority's 2006-07 valuation looks like it is missing a digit** ($2.2 billion, between
  $21.6 billion and $25.3 billion). That filing isn't online.
- **How they were read:** Claude, an AI model, looked at page images. No person has checked them.

## Fire district filings

All 410 filings for 2025-26 were compared with the state's data on taxable value, property tax,
bond debt, total budget and resources. `fire_filings_2025_check.csv` has every comparison.

- **396 match,** three of them within 20 cents.
- **14 have corrections.** Three (Butte, Gordon, Harvard) were fixed earlier. This check added 17
  corrections in 11 districts, including new ones for Kenesaw and O'Neill:

| District | What was wrong |
|---|---|
| Bennington Suburban | Debt $652,736, not $4,828,736, and taxable value $10 million too low. The PDF is stamped amended June 1, 2026 |
| Scribner, Wilsonville-Hendley | Debt $0. The state used crossed-out covers; the replacements show $276,335 and $208,172.50 |
| Kenesaw | Budget $9,000 too low, from a crossed-out page |
| Mason City, Benkelman, O'Neill | Resources from crossed-out pages |
| Wymore, Chapman | Resources $225,000 too high and $100 too low |
| Franklin, Rising City | Wrong digits in taxable value |

**Questions the filings raise.** These match the forms, so they are not corrected.

- Four districts report no bond debt but budget bond payments: Bellwood ($4,420), North Platte
  ($134,500), Rock County ($75,000) and Shickley ($54,465).
- Eighteen report no bond debt but budget payments on bank loans or other debt. The form asks only
  about bonds. The `note` column has each amount.
- 42 list interest under 3% of principal, and seven list none, so future interest may be incomplete.
- Mason City and Rock County left taxable value blank on the cover. The state's figures agree with the
  Department of Revenue.

**None is missing.** In every county, fire districts, cities and villages together cover at least 99.99%
of the taxable value the Department of Revenue lists.

**How it was read.** Software matched most figures. Claude, an AI model, looked at the page images for
every $0 debt, every filing with replaced pages, and every figure the software could not confirm. The
`read_by_eye` column lists them. No person has checked them. Older years were not opened: 42 one-year
drops to $0 debt and nine one-year debt spikes are unchecked.

## Township, airport and agricultural society filings

All 460 filings for 2025-26 were compared with the state's data: 330 townships, 48 airport authorities
and 82 county agricultural societies, which run county fairs.
`township_airport_fair_filings_2025_check.csv` has every comparison.

- **Six filed one-page waivers, not budgets:** the Ainsworth, Broken Bow and Tecumseh airports and the
  Boyd, Burt and Thurston county agricultural societies.
- **445 budgets match the state's data.**
- **Nine have corrections.** Four taxable values (Bloomfield airport, Madison and Otoe agricultural
  societies, Sheridan Township in Clay County) were fixed earlier. This check added five:

| Place | What was wrong |
|---|---|
| Seward Airport | Budget $4,250 too low, from a crossed-out page |
| Dawes County Agricultural Society | Resources $42,500 too low |
| Boone County Agricultural Society | Resources $300 too high |
| Western Nebraska Regional Airport | Resources off by $1.34, from a crossed-out page |
| Sand Creek Township, Holt County | One wrong digit in taxable value |

**Two older errors were corrected too.** Blair Airport's 2019-20 debt is $2,691,357.50, not $0. Neligh
Township (Cuming County) had its 2019-20 taxable value in the debt box. Fourteen other odd debts match
their forms and are in `reviewed.csv`. Valley County Airport's 2021-22 filing was not opened. Its debt is the
same $436,150 as 2022-23, when the interest on the form looks like a mistake.

**Questions the filings raise.** These match the forms, so they are not corrected.

- 78 places report no bond debt but budget debt payments: 45 townships, 22 agricultural societies and 11
  airports. The form's debt box asks only about bonds. Four columns, from `bond_payments` to
  `other_debt_payments`, have the amounts. They are blank for places that report bond debt. Six of the
  78 list the payments as bond payments: the Cozad, Seward and Rushville airports, the Hitchcock County
  Agricultural Society, Basin Township (Boyd County) and Everett Township (Dodge County).
- Hebron's airport requests $40,646 in property tax for bonds but lists none. The minutes in the filing say
  the bonds are still to be issued, for a hangar project.
- Six covers with a figure in the state's data leave taxable value blank. The state's figures closely agree
  with the Department of Revenue.
- Pender's airport relabeled three lines of the form by hand, so its insurance, engineering and fuel costs
  sit on lines meant for debt and judgments.
- Twelve townships were levied at least 1% more than they requested: seven in Dodge County, four in
  Washington County and one in Thurston County. State law gives a city or village half of what a
  township's tax collects inside it. That explains Arlington Township's $14,190 gap (Washington County),
  and comes close for Hooper Township's $18,175 gap (Dodge County). We haven't tested it on the other ten.

**Not here:** places with no 2025-26 record in the auditor's data. They include 15 Harlan County townships that
levied no tax and the Omaha, Beatrice, Crete, Gothenburg and Sargent airports.

**How it was read.** Software matched most figures. Claude, an AI model, looked at the page images for
every debt figure, every filing with replaced pages, every figure the software could not confirm, and the debt
payment lines on scanned forms. The `read_by_eye` column lists the figures. No person has checked them.

## Cemetery district filings

All 84 filings for 2025-26 were compared with the state's data. `cemetery_filings_2025_check.csv` has every
comparison. The districts request $1,257,230 in property tax, and none reports debt.

- **Two filed one-page waivers, not budgets:** Plainfield (York County) and Union Lincoln Precinct
  (Furnas County).
- **75 budgets match the state's data.**
- **Seven have corrections.** Five taxable values (Crete Pleasant View, Hackberry, Lamar Green Lawn, Pleasant
  Dale and Upland) were fixed earlier. This check added two: Brady's budget is $8,800, not $8,300, and Chase's
  is $3,752.50, not $3,752.
- **Property tax and taxable value agree with the Department of Revenue** for all 82.

**Older years.** Filings were opened where a figure was zero or far out of line with the years around it.
Smaller errors would not have been caught. That led to corrections for 22 district-years:

| What was wrong | Districts |
|---|---|
| State recorded 0, form has the figure | Hackberry (4 years), Lamar Green Lawn (2), Redington (2), Ash Hollow 3, Crete Pleasant View, Fairview 2, Hamburg, Pleasant Dale and Pleasant Hill |
| Wrong number of digits | East Cass Pioneer and Gaslin, 2016-17 |
| Tax recorded as bond tax | Dickens, 2014-15 |
| Blank on the form, figure is in an attached county document | Cozad 6, Crete Pleasant View, Oakland and Union Precinct |
| Blank on the form, state had one of two counties | Morning View, 2015-16 |

**Not corrected.** Details are in `reviewed.csv`.

- West Garden 1 (2019-20) and Forest Lawn Rural (2012-13) wrote taxable values that don't match their own county
  certificates. The state copied the forms correctly.
- Ash Hollow 3's 2014-15 taxable value is only the Keith County part.
- Eight older forms leave taxable value blank, with no certificate found. The 0 in the data means missing.

**Questions the filings raise.** Three districts have rates above the legal limit for cemetery maintenance,
[1.7 cents per $100](https://nebraskalegislature.gov/laws/statutes.php?statute=12-914), by our calculation: Bayard
(4.26 cents), Morning View (2.69) and Tekamah (1.87). The law allows
[another 1.7 cents](https://nebraskalegislature.gov/laws/statutes.php?statute=12-923) to buy cemetery land. The
[county board](https://nebraskalegislature.gov/laws/statutes.php?statute=77-3443) or
[voters](https://nebraskalegislature.gov/laws/statutes.php?statute=77-3444) can allow more. We found no explanation
in the filings, so ask the district and the county.

**Broken links.** The state's links to J Precinct Mt Pleasant and Union Lincoln Precinct filings leave out the
parentheses in the file names. `validate_budgets.py` repairs 11 of them. J Precinct's links for 2018-19,
2019-20 and 2021-22, and Union's for 2012-13, are still broken.

**Not here:** Miller, Lodgepole Rural, Big Springs and Czechoslovakian Rural 2 have no 2025-26 record in the
auditor's data. The Department of Revenue lists all four with no tax.

**How it was read.** Claude, an AI model, looked at the cover and totals page of every 2025-26 filing. No person
has checked them.

## Hospital, public health and other special district filings

These are the last kinds of local government in the state's data: health care facilities, historical societies,
redevelopment authorities, road improvement districts, water districts and miscellaneous districts. All 139
filings for 2025-26 were opened, and `special_filings_2025_check.csv` lists them. (The five Omaha and Lincoln
agencies have their own file.)

- **76 filed budgets.** 56 of them request $6,087,862 in property tax. Six report $17.2 million in bond debt,
  counting future interest.
- **63 filed one-page waivers.**
- **74 budgets match the state's data, and two were corrected.** The Gage County Historical Society's budget is
  $884,470, not $688,270. Gothenburg Hospital District's resources were 20 cents off.
- **Four forms leave taxable value blank:** Byron Community Building District, Central City CRA, and the Cotterell
  and North Bend drainage districts. Byron is the only one of them that requests property tax.
- **Health departments' forms** have no line for property tax, taxable value or debt.

**Older years.** Filings were opened where a figure was zero or far out of line with the years around it.
Smaller errors would not have been caught. That led to corrections for 36 district-years:

| What was wrong | Districts |
|---|---|
| Lincoln counted twice in the taxable value | Lancaster County's jail agency (8 years) |
| State recorded 0, form or attached certificates have the figure | Twin Loups (2 years), Saline and Sheridan County historical societies; Lancaster fairgrounds debt, 2017-18 |
| Dropped digits | Belvidere, Lancaster fairgrounds, and Sheridan County Historical Society |
| Blank on the form, figure is in an attached county document | Byron (2), Community Memorial Hospital (2), Cozad and Perkins County hospitals, Lancaster County's jail agency, Minatare and Twin Loups |
| Only one of two counties recorded | Byron (3) |
| Every county counted twice | Twin Loups, 2019-20 |
| Special assessment recorded as property tax or taxable value | North Bend (3) and Cotterell (2) drainage districts |
| Another place's taxable value | Bell Creek Drainage District, 2011-12: exactly Bell Creek Township's. Set to blank |
| Debt recorded as property tax | Louisville CRA, 2015-16 |

**Unresolved.** Oxford CRA's 2013-14 to 2015-16 taxable values, and Byron's 2018-19 property tax ($4,212.60 on the
cover, $4,130 in the hearing notice; the state has $4,130). `reviewed.csv` marks them `unresolved`, and the state's figures stand.

**Questions the filings raise.**

- Bell Creek Drainage District's $1,253.02 may not be a property tax, and may not have been charged. Its 2024-25 form
  says the amount is "actually a special assessment - NOT a property tax levy" (page 2). A letter with that filing
  says the assessor certifies no value because the district uses units of benefit (page 14), which explains the 1,211
  on the taxable value line. The board voted in July 2025 for no levy in 2026 (2025-26 filing, page 10), but the form
  still lists the amount. The state copied the forms correctly, so the figures stand. The Department of Revenue's
  list doesn't include the district.
- Gordon Memorial Hospital District's 2013-14 form leaves taxable value blank, but the state has $209,798,340. We
  don't know where that came from.
- Banner County Historical Society's rate is 0.302 cents per $100, by our calculation. The
  [usual limit](https://nebraskalegislature.gov/laws/statutes.php?statute=23-355.01) is 0.3 cents, though the county
  board or voters can allow more.
- Callaway Hospital District's property tax fell from $311,100 to $40,800, all of it tax for bonds ($270,300 to $0).
  The district still reports $440,000 in bond principal.
- Twelve places report no bond debt but budget debt payments. The form doesn't say how much they owe.

**Not here:** the Department of Revenue lists a Grand Island and Hall County redevelopment authority with
$799,609 in property tax. The auditor's data has no record of it.

**How it was read.** Claude, an AI model, and software read the filings. The `read_by_eye` column lists the figures
the model read from page images. No person has checked them.

## Files

| File | What it is |
|---|---|
| `corrections.csv` | Hand-verified fixes with PDF page. The script stops if the state's value has changed since |
| `reviewed.csv` | Older filings read by eye: dataset value, filing value, page, outcome. `unresolved` means the filing doesn't settle it |
| `revenue_comparison.csv` | Every government in either source, tax years 2024 and 2025, with a `finding` |
| `revenue_county_valuations.csv` | County valuations in both sources, 2015 on |
| `revenue_statewide_taxes.csv` | Statewide property tax by type in both sources, 2015 on |
| `lead_checks_2025-26.csv`, `lead_checks_2024-25.csv` | The 69 filings read by eye, with outcome, page and link |
| `school_filings_2025_check.csv` | Every 2025-26 school filing: budget, debt and resources in both sources, with page and link |
| `district_filings_2025_check.csv` | Every 2025-26 filing from the 47 statewide districts: the same comparison, with notes on doubtful debts |
| `sid_filings_2025_check.csv` | Every 2025-26 filing from the 370 sanitary and improvement districts: five figures in both sources, with pages, notes and link |
| `fire_filings_2025_check.csv` | Every 2025-26 filing from the 410 fire districts: five figures in both sources, with pages, notes and link |
| `cemetery_filings_2025_check.csv` | Every 2025-26 filing from 84 cemetery districts, in the same layout |
| `special_filings_2025_check.csv` | Every 2025-26 filing from 76 hospital, public health, historical, redevelopment, road, drainage and other special districts, plus 63 waivers, in the same layout as townships |
| `township_airport_fair_filings_2025_check.csv` | Every 2025-26 filing from 330 townships, 48 airports and 82 agricultural societies: five figures in both sources, budgeted debt payments, pages, notes and link |
| `agency_filings_2025_check.csv` | The 2025-26 filings from five Omaha and Lincoln agencies: five figures in both sources, with notes and link |
| `flags.csv` | Suspicious values to check, with the PDF link where there is one |
| `coverage.csv` | Filings by county, type and year: reported, partial, no data, missing year |
| `../nebraska_budgets_checked.csv` | Data with corrections applied, plus `filing_status`, `open_flags`, `corrected_fields`, `valuation_check`. Most records are `not_checked` |

Findings in `revenue_comparison.csv`: `levied_through_city` means Revenue counts an
airport or redevelopment levy inside the city's. `part_of_county_budget` is the
reverse for counties. The Auditor holds tax *requested* and Revenue tax *levied*,
so small gaps are normal.

The downloaded data in `raw/` and `nebraska_budgets_all.csv` is never edited.

## Reading the results

- **A flag is a lead, not an error.** Governments do have unusual years.
- **No flag does not mean verified.** Run `--backtest`: the rules catch 77 of the
  190 corrected values. That overstates them, because many older errors were found by
  following a flag. Small errors, and plausible large ones, only show up against the filing
  or another outside source. The county threshold was set with these errors in
  hand, so this is not an independent test, and it says nothing about other types.
- **Zeros and blanks between real values** are the largest group: 527 high-severity
  flags, 278 of them valuations. Blank valuations concentrate in 2007-08 through
  2010-11, which may be a gap in the state's export, not separate errors.
- **`no_data` is not $0.** Every amount is zero or blank. These jump from about one
  a year to 74 or more a year starting in 2012-13. All 16
  such filings opened for 2024-25 and 2025-26 were budget waivers. Earlier years are
  unchecked.
- **School valuations** are `NA` through 2008-09, as the state publishes them. They
  are not flagged.
- **1999-2000** contains school districts only.
- **`missing_year`** counts gaps between a government's first and last record. It
  cannot reveal a government the state never listed, and a renamed government
  looks like one that ended and another that began.

## Roadmap

1. **Follow up by phone.** Twelve tax gaps need an answer from the county. For
   2025-26: Axtell, Brown County fire, Diller fire and Hooper Township. For 2024-25:
   Staplehurst, Rock County ag society, Concord Township, Hooper Township, and the
   Decatur, Cook, Indianola and Avoca fire districts. Hooper's is probably the
   village-share adjustment, so call it last.
2. **Add 2026-27** once the state's file is complete. The copy in
   `raw/snapshots/2026-12-29/` has 81 of 93 counties.
3. **Extend back.** Revenue posts older yearly lists. They would allow the same
   government-by-government check before 2024 and supply the missing common levy.
4. **Work the remaining flags**, high severity first.
5. **Sample unflagged records** against filings to publish an error rate.
6. **Package for newsrooms**: data dictionary, caveats, examples.
