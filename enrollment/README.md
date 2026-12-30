# School district enrollment

_Files downloaded December 2026 from the Nebraska Department of Education's
[data downloads page](https://nep.education.ne.gov/#/data-downloads)._

`enrollment.csv` has one row per school district per school year, 2001-02 through 2025-26:
5,907 rows for the 244 districts with a 2025-26 budget. Each has total students, preschool,
K-12 and every grade. Join it to the budget data on `county_name` and `subdivision_name`.

The state calls this count membership. It is a fall count: the state's 2026-27 calendar sets it
as of October 1, and older state reports used the last Friday in September. `data_as_of`
comes from the state's file and is not the day students were counted.

## Before you use it

- **Start trends in 2006-07.** The state's files list 449 districts in 2005-06 and 254 the next
  year, when elementary-only districts were merged into others. Some districts here had only
  high school students before that, so their counts jump. Adams Central went from 467 to 854.
- **`students` includes preschool.** Preschool is 8% of students in the middle district. Use
  `k_12` to leave it out.
- **Loup City's preschool count went from 53 to 138 in 2025-26,** a third of its students. That
  is what the state's file says. Ask the district before using it.
- **Mergers cause jumps.** Laurel-Concord-Coleridge, Hartington-Newcastle and Shelby-Rising City
  kept a state ID through a merger, so later years cover more schools.
- **Some districts start late.** A district formed by merger starts when its current state ID does.
  Lawrence-Nelson and Sandy Creek start in 2024-25, because the state counted them as one unified
  district before that. Verdigre starts in 2020-21, the year another unified district (02-2001)
  left the state's list.
- **Exeter-Milligan-Friend** adds its two former districts together through 2024-25.
- **Students are counted where they are enrolled,** which may not be where they live. Property tax
  per student is not tax per local child.
- **Dollars per student from these files are not the state's per-pupil cost.** The state leaves out
  preschool and some other spending, adds building depreciation and uses a yearly average of students.

## How it was checked

| Check | Result |
|---|---|
| Grades add to the total, for the state and every district and school, all 25 years | All |
| Schools add to districts, and districts to the state | All |
| The two state files agree where they overlap, 2011-12 to 2015-16 | All 1,237 district counts |
| The 244 districts here add to the state's 2025-26 total | Yes, 328,148 |
| 2023-24 state total against the department's published statistics report | Same, 328,649 |
| 2024-25 K-12 students against the count behind 2025-26 state aid | 230 of 244 within 5%, all within 10% |

The last check is separate from the enrollment files. The state aid formula pays $1,500 per
student in foundation aid, so the aid shows how many students it counted. That count follows its
own rules and is not meant to match exactly, but a district matched to the wrong record would stand out.

## Files

| File | What it is |
|---|---|
| `enrollment.csv` | The matched enrollment |
| `source/Membership_20252026.csv` | The state's file for 2011-12 to 2025-26, unchanged |
| `source/Membership_20152016.txt` | The state's file for 2001-02 to 2015-16, unchanged. It ends with two lines of database messages |
| `source/foundation_aid_2025_26.csv` | Foundation aid from the state's 2025-26 aid calculation, used in the last check |
| `build_enrollment.py` | Rebuilds `enrollment.csv`; stops if counts don't add up or a district has no match |
| `check_enrollment.py` | Repeats the checks separately |

The source files also have counts by race and ethnicity and by school, which `enrollment.csv` leaves out.
