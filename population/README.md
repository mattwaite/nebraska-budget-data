# Population for cities, villages and counties

_Census Bureau estimates released May 2026, downloaded 2026-12-29._

`population.csv` has one row for each of Nebraska's 93 counties and 528 cities and villages,
with the estimated population on July 1 of each year from 2020 to 2025. Join it to the
budget data on `subdivision_type`, `county_name` and `subdivision_name`. (`city_detail` holds
only `Cities and Villages`, and `county_detail` only `Counties`.)

## Which year to use

Use the year the budget starts: `population_2025` for 2025-2026, `population_2023` for
2023-2024. There is nothing here for budgets before 2020-2021. Omaha budgets by calendar
year, so its 2026 budget also uses `population_2025`.

## How it was checked

- All 617 cities, villages and counties with a 2025-26 budget match one Census place each,
  in the same county. Two needed a different name: Greeley (Census: Greeley Center) and
  Boelus (Howard City).
- The 93 counties add up to the Census total for Nebraska in all six years.
- Huntley, Lamar, Santee and Winslow have a population but no 2025-26 budget in the
  state's data. They are marked `no` under `filed_2025_26_budget`.

## Before using per-resident figures

- **Small places swing wildly.** 111 places have fewer than 100 people and 331 have fewer
  than 500. One project can multiply spending per person. Compare places of similar size.
- **These are estimates, not counts,** and are least certain for the smallest places. The
  Census Bureau revises every year each time it releases new ones, so don't mix releases.
- **Residents are not everyone who pays or is served.** Visitors, commuters and farmland
  owners pay taxes too. Counties with few people and a lot of farmland look very high on
  property tax per resident.
- **City and county figures overlap.** A county's population includes its cities.
- Ten cities and villages cross county lines. Their population is for the whole place;
  `census_counties` lists the counties, largest share first.

## Files

| File | What it is |
|---|---|
| `population.csv` | The matched populations, with Census IDs |
| `sub-est2025_31.csv` | The [Census file](https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/cities/totals/sub-est2025_31.csv), unchanged |
| `build_population.py` | Rebuilds `population.csv`; stops if a government has no match |
