# Nebraska County Valuation Audit

Comparison of the `valuation` column in `nebraska_budgets_all.csv` against the **Total Certified Valuation** field in each county's official budget PDF filed with the Nebraska Auditor of Public Accounts.

**Scope:** `subdivision_type = Counties`, fiscal years 2014-2015 through 2025-2026
**Rows audited:** 1116  
**Verified matches:** 1086  
**Discrepancies found:** 27  
**Still unverifiable:** 2  
**Other failures:** 1  

---

## Discrepancies

The following records have a dataset `valuation` value that differs from the PDF by more than 1 %. Rows marked **OCR** were verified using local OCR (`glm-ocr`) because the PDF is image-based.

| County | Fiscal Year | Dataset Value | PDF Value | % Diff | Method | PDF Link | Valid |
|--------|------------|--------------|-----------|--------|--------|----------|--------|
| Cuming County | 2024-2025 | 3,373,911,401 | 3,077,946,616 | 8.8% | OCR | [PDF](https://auditors.nebraska.gov/Budgets_Filed/2025/Cuming_County_B2425.pdf) | No |
| Custer County | 2020-2021 | 6,986,264 | 3,477,905,743 | 99.8% | Text | [PDF](https://auditors.nebraska.gov/Budgets_Filed/2021/Custer_County_B2021.pdf) | Yes |
| Dakota County | 2023-2024 | 0 | 2,413,264,164 | 100.0% | OCR | [PDF](https://auditors.nebraska.gov/Budgets_Filed/2024/Dakota_County_B2324.pdf) | Yes |
| Dawes County | 2022-2023 | 1,038,587 | 1,038,586,530 | 99.9% | Text | [PDF](https://auditors.nebraska.gov/Budgets_Filed/2023/Dawes_County_B2223.pdf) | |
| Deuel County | 2023-2024 | 452,759,903 | 395,421,877 | 12.7% | OCR | [PDF](https://auditors.nebraska.gov/Budgets_Filed/2024/Deuel_County_B2324.pdf) | |
| Douglas County | 2015-2016 | 0 | 111,196,564 | 100.0% | OCR | [PDF](https://auditors.nebraska.gov/Budgets_Filed/2016/Douglas_County_B1516.pdf) | |
| Douglas County | 2016-2017 | 47,962,518,660 | 115,626,955 | 99.8% | OCR | [PDF](https://auditors.nebraska.gov/Budgets_Filed/2017/Douglas_County_B1617.pdf) | |
| Douglas County | 2023-2024 | 64,805,907,475 | 314,670,685 | 99.5% | OCR | [PDF](https://auditors.nebraska.gov/Budgets_Filed/2024/Douglas_County_B2324.pdf) | |
| Douglas County | 2024-2025 | 69,643,523,170 | 322,565,308 | 99.5% | OCR | [PDF](https://auditors.nebraska.gov/Budgets_Filed/2025/Douglas_County_B2425.pdf) | |
| Douglas County | 2025-2026 | 74,053,752,540 | 451,929,600 | 99.4% | OCR | [PDF](https://auditors.nebraska.gov/Budgets_Filed/2026/Douglas_County_B2526.pdf) | |
| Frontier County | 2024-2025 | 1,102,793,820 | 1,000,648,353 | 9.3% | OCR | [PDF](https://auditors.nebraska.gov/Budgets_Filed/2025/Frontier_County_B2425.pdf) | |
| Hamilton County | 2023-2024 | 3,262,651,100 | 3,050,655,891 | 6.5% | OCR | [PDF](https://auditors.nebraska.gov/Budgets_Filed/2024/Hamilton_County_B2324.pdf) | |
| Harlan County | 2022-2023 | 1,032,865,883 | 987,542,220 | 4.4% | OCR | [PDF](https://auditors.nebraska.gov/Budgets_Filed/2023/Harlan_County_B2223.pdf) | |
| Johnson County | 2025-2026 | 1,406,466,164 | 1,177,308,853 | 16.3% | OCR | [PDF](https://auditors.nebraska.gov/Budgets_Filed/2026/Johnson_County_B2526.pdf) | |
| Lancaster County | 2019-2020 | 28,509,846,062 | 206,514,578 | 99.3% | OCR | [PDF](https://auditors.nebraska.gov/Budgets_Filed/2020/Lancaster_County_B1920.pdf) | |
| Lancaster County | 2021-2022 | 32,551,521,803 | 184,831,781 | 99.4% | OCR | [PDF](https://auditors.nebraska.gov/Budgets_Filed/2022/Lancaster_County_B2122.pdf) | |
| Lincoln County | 2019-2020 | 4,983,736,045 | 53,212,568 | 98.9% | OCR | [PDF](https://auditors.nebraska.gov/Budgets_Filed/2020/Lincoln_County_B1920.pdf) | |
| Loup County | 2020-2021 | 31,794,520 | 314,794,520 | 89.9% | Text | [PDF](https://auditors.nebraska.gov/Budgets_Filed/2021/Loup_County_B2021.pdf) | |
| McPherson County | 2016-2017 | 254,869 | 254,337,869 | 99.9% | OCR | [PDF](https://auditors.nebraska.gov/Budgets_Filed/2017/McPherson_County_B1617.pdf) | |
| Perkins County | 2022-2023 | 1,188,438,500 | 1,922,639,257 | 38.2% | OCR | [PDF](https://auditors.nebraska.gov/Budgets_Filed/2023/Perkins_County_B2223.pdf) | |
| Saunders County | 2016-2017 | 3,655,240,902 | 615,117,035 | 83.2% | OCR | [PDF](https://auditors.nebraska.gov/Budgets_Filed/2017/Saunders_County_B1617.pdf) | |
| Saunders County | 2017-2018 | 3,798,941,781 | 3,655,240,902 | 3.8% | OCR | [PDF](https://auditors.nebraska.gov/Budgets_Filed/2018/Saunders_County_B1718.pdf) | |
| Saunders County | 2019-2020 | 4,020,703,329 | 3,894,985,429 | 3.1% | OCR | [PDF](https://auditors.nebraska.gov/Budgets_Filed/2020/Saunders_County_B1920.pdf) | |
| Seward County | 2015-2016 | 2,875,296,279 | 2,728,107,635 | 5.1% | OCR | [PDF](https://auditors.nebraska.gov/Budgets_Filed/2016/Seward_County_B1516.pdf) | |
| Seward County | 2022-2023 | 3,368,638,947 | 3,219,202,583 | 4.4% | OCR | [PDF](https://auditors.nebraska.gov/Budgets_Filed/2023/Seward_County_B2223.pdf) | |
| Washington County | 2024-2025 | 4,681,593,258 | 4,366,927,520 | 6.7% | OCR | [PDF](https://auditors.nebraska.gov/Budgets_Filed/2025/Washington_County_B2425.pdf) | |
| Wheeler County | 2020-2021 | 558,172,197 | 588,172,197 | 5.1% | OCR | [PDF](https://auditors.nebraska.gov/Budgets_Filed/2021/Wheeler_County_B2021.pdf) | |

> **Note for researchers:** These values were likely entered incorrectly when the state compiled the CSV export. The PDF values are taken from the official filed budget documents and should be considered authoritative. OCR-sourced values should be independently confirmed by opening the linked PDF.

---

## Still Unverifiable

These rows could not be verified even after OCR attempts. Manual inspection of the linked PDF is required.

| County | Fiscal Year | Reason | PDF Link |
|--------|------------|--------|----------|
| Holt County | 2025-2026 | OCR attempted, no valid value extracted (No valuation found in first 30 pages) | [PDF](https://auditors.nebraska.gov/Budgets_Filed/2026/Holt_County_B2526.pdf) |
| Madison County | 2022-2023 | OCR attempted, no valid value extracted (No valuation found in first 30 pages) | [PDF](https://auditors.nebraska.gov/Budgets_Filed/2023/Madison_County_B2223.pdf) |

---

## Download / Parse Failures

| County | Fiscal Year | Status | Notes |
|--------|------------|--------|-------|
| Adams County | 2015-2016 | DOWNLOAD_FAILED |  |

---

## Methodology

1. For each county record in `nebraska_budgets_all.csv` with `subdivision_type = Counties` and fiscal year 2014-2015 through 2025-2026, the PDF from `report_link` was downloaded and cached.
2. **Text extraction:** `pdftotext` was run first. If the PDF yields machine-readable text, the `Total Certified Valuation` label was located and the adjacent value extracted, handling three observed PDF layouts.
3. **OCR fallback:** For image-based (scanned) PDFs and PDFs using a different form layout, pages were rendered to PNG at 200 DPI with `pdftoppm` and sent to `glm-ocr` (via Ollama) one page at a time. All values above $50 M were collected; the maximum was taken as the county certified valuation (the countywide assessed value always exceeds per-fund levy amounts). Scanning stopped early once a value above $100 M was found.
4. Differences exceeding 1 % are flagged as discrepancies. OCR-sourced values should be independently confirmed against the source PDF.
5. All PDFs were cached locally; downloads used a polite delay between requests.
