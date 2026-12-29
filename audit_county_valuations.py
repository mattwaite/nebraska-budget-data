"""
Audit Nebraska county valuation data by comparing the dataset's 'valuation' column
to the 'Total Certified Valuation' extracted directly from each county's budget PDF.

Outputs: valuation_audit_results.csv  (all rows, including verified matches)
         valuation_discrepancies.md   (researcher-facing report of problems found)

Usage:
    python3 audit_county_valuations.py

PDFs are cached under pdf_cache/ to avoid re-downloading. The script is safe to
re-run: already-cached PDFs are reused, and rows with existing results in
valuation_audit_results.csv are skipped.
"""

import csv
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from typing import Optional

# ── Configuration ────────────────────────────────────────────────────────────

INPUT_CSV   = "nebraska_budgets_all.csv"
RESULTS_CSV = "valuation_audit_results.csv"
REPORT_MD   = "valuation_discrepancies.md"
CACHE_DIR   = "pdf_cache"

TARGET_TYPE  = "Counties"
FIRST_YEAR   = 2014   # fiscal year starting year
LAST_YEAR    = 2025   # fiscal year starting year (2025 → 2025-2026)

# Pause between each HTTP request (seconds).  Government server — be polite.
DOWNLOAD_DELAY = 2.5
# Extra pause after a failed request before retrying once.
RETRY_DELAY    = 10
# Tolerance: flag when abs(pdf_val - dataset_val) / max(pdf_val, 1) > threshold
DISCREPANCY_THRESHOLD = 0.01   # 1 %


# ── Helpers ──────────────────────────────────────────────────────────────────

def fiscal_year_range():
    return {f"{y}-{y+1}" for y in range(FIRST_YEAR, LAST_YEAR + 1)}


def parse_number(text: str) -> Optional[float]:
    """Return the numeric value of a string like '3,477,905,743' or '6,986,264.00'."""
    cleaned = text.strip().replace(",", "").replace("$", "").strip()
    try:
        return float(cleaned)
    except ValueError:
        return None


# Minimum plausible assessed valuation for a Nebraska county ($50 M).
# Per-fund tax levy amounts and garbled checkbox artifacts will be below this.
MIN_COUNTY_VALUATION = 50_000_000


def parse_valuation(text: str) -> Optional[float]:
    """
    Parse a county assessed-valuation string with two extra sanity checks:

    1. Comma-group integrity: in properly formatted numbers every group after
       the first must be exactly 3 digits.  pdftotext sometimes bleeds an
       adjacent checkbox character into the last group, producing strings like
       '584,378,9981' (4-digit last group) → strip-comma → 5843789981 (10×
       the real value).  Reject such strings immediately.

    2. Minimum plausibility: Nebraska county assessed values are always at
       least $50 M.  Anything smaller is a misread of a per-fund tax levy
       amount or an unrelated field the extractor fell into after a blank
       value cell.
    """
    stripped = text.strip().replace("$", "").strip()
    if "," in stripped:
        # Reject numbers whose comma-separated groups are malformed
        integer_part = stripped.split(".")[0]
        groups = integer_part.split(",")
        if any(len(g) != 3 for g in groups[1:]):
            return None
    val = parse_number(stripped)
    if val is None or val < MIN_COUNTY_VALUATION:
        return None
    return val


def download_pdf(url: str, dest: str) -> bool:
    """Download *url* to *dest*.  Returns True on success."""
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        )
    }
    req = urllib.request.Request(url, headers=headers)
    for attempt in (1, 2):
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = resp.read()
            with open(dest, "wb") as f:
                f.write(data)
            return True
        except (urllib.error.URLError, OSError) as exc:
            if attempt == 1:
                print(f"    ⚠  Download failed ({exc}), retrying in {RETRY_DELAY}s…")
                time.sleep(RETRY_DELAY)
            else:
                print(f"    ✗  Download failed after retry: {exc}")
                return False
    return False


def pdf_to_text(pdf_path: str) -> Optional[str]:
    """Extract text from a PDF using pdftotext.  Returns None if unreadable."""
    result = subprocess.run(
        ["pdftotext", pdf_path, "-"],
        capture_output=True,
        text=True,
    )
    text = result.stdout
    # Scanned PDFs produce only form-feed characters
    if all(c in ("\x0c", "\n", " ", "\r") for c in text):
        return None
    return text


def extract_certified_valuation(text: str) -> Optional[float]:
    """
    Find 'Total Certified Valuation' in *text* and return its value.

    Three PDF layouts observed in the wild:

      Pattern A (clean):
          Total Certified Valuation
          <blank>
          5,592,346,662          ← direct value

      Pattern B ($ prefix):
          Total Certified Valuation
          <blank>
          $
          <blank>
          4,228,263,279          ← value after $

      Pattern C (interleaved columns, the error case):
          Total Certified Valuation
          <blank>
          6,986,264.00           ← budget total leaked into this column
          <blank>
          $
          <blank>
          3,477,905,743          ← actual certified valuation

    Known extraction hazards handled by parse_valuation():
      - Checkbox bleed: pdftotext reads '[ $' or '[ s' next to the value and
        the closing bracket bleeds in as a trailing digit, e.g. '584,378,9981'
        (4-digit last comma group → rejected by comma-integrity check).
      - Blank value fields: some counties filed with the field empty; the
        extractor must not fall through to the next unrelated number.
        parse_valuation() enforces a $50 M floor so debt/levy amounts
        (typically < $30 M) are ignored.

    All occurrences of the label are tried; the first one yielding a valid
    value wins.
    """
    lines = text.split("\n")
    for i, line in enumerate(lines):
        if "Total Certified Valuation" not in line:
            continue
        # Skip lines where the label is embedded inside a longer sentence
        # (e.g. instructional text: "3,603,661,734 Total Certified Valuation
        # will come from the County Assessor's…").  Real field label lines
        # contain little else besides the label itself.
        if len(line.strip()) > len("Total Certified Valuation") + 10:
            continue
        if True:
            window = lines[i + 1 : i + 20]

            # Find the first '$' sign in the window
            dollar_pos = None
            for k, wl in enumerate(window):
                if wl.strip() == "$":
                    dollar_pos = k
                    break

            if dollar_pos is not None:
                # Take the first valid value AFTER the '$'
                for wl in window[dollar_pos + 1 : dollar_pos + 6]:
                    val = parse_valuation(wl)
                    if val is not None:
                        return val
            else:
                # Take the first valid value directly after the label
                for wl in window:
                    val = parse_valuation(wl)
                    if val is not None:
                        return val
            # If this occurrence yielded nothing, try the next one

    return None


def audit_row(row: dict, cache_dir: str) -> dict:
    """
    Download (or reuse cached) the PDF for *row* and compare valuations.

    Returns a result dict with keys:
        county_name, fiscal_year, dataset_valuation, pdf_valuation,
        status, notes
    """
    county      = row["county_name"]
    fy          = row["fiscal_year"]
    url         = row["report_link"]
    dataset_val = row["valuation"]

    result = {
        "county_name":       county,
        "fiscal_year":       fy,
        "report_link":       url,
        "dataset_valuation": dataset_val,
        "pdf_valuation":     "",
        "status":            "",
        "notes":             "",
    }

    if not url or not url.startswith("http"):
        result["status"] = "NO_URL"
        return result

    # Build a safe cache filename from the URL's last path component
    pdf_name  = url.rstrip("/").split("/")[-1]
    pdf_path  = os.path.join(cache_dir, pdf_name)

    # Download if not cached
    if not os.path.exists(pdf_path):
        print(f"  Downloading {county} {fy} …")
        ok = download_pdf(url, pdf_path)
        time.sleep(DOWNLOAD_DELAY)
        if not ok:
            result["status"] = "DOWNLOAD_FAILED"
            return result
    else:
        print(f"  Cached      {county} {fy}")

    # Extract text
    text = pdf_to_text(pdf_path)
    if text is None:
        result["status"] = "SCANNED_PDF"
        result["notes"]  = "Image-based PDF; text extraction not possible"
        return result

    # Extract valuation
    pdf_val = extract_certified_valuation(text)
    if pdf_val is None:
        result["status"] = "LABEL_NOT_FOUND"
        result["notes"]  = (
            "'Total Certified Valuation' label not found in PDF text; "
            "PDF may use a different form layout"
        )
        return result

    result["pdf_valuation"] = f"{pdf_val:.0f}"

    # Compare
    try:
        ds_val = float(dataset_val)
    except (ValueError, TypeError):
        result["status"] = "DATASET_PARSE_ERROR"
        result["notes"]  = f"Could not parse dataset value: {dataset_val!r}"
        return result

    if ds_val == 0 and pdf_val == 0:
        result["status"] = "MATCH"
        return result

    denom = max(abs(ds_val), abs(pdf_val), 1.0)
    pct_diff = abs(pdf_val - ds_val) / denom

    if pct_diff <= DISCREPANCY_THRESHOLD:
        result["status"] = "MATCH"
    else:
        result["status"] = "DISCREPANCY"
        result["notes"]  = (
            f"Dataset: {ds_val:,.0f}  |  PDF: {pdf_val:,.0f}  |  "
            f"Diff: {pct_diff*100:.1f}%"
        )

    return result


# ── Main ─────────────────────────────────────────────────────────────────────

def load_existing_results(path: str) -> set:
    """Return a set of (county_name, fiscal_year) already in the results CSV."""
    done = set()
    if not os.path.exists(path):
        return done
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            done.add((row["county_name"], row["fiscal_year"]))
    return done


def write_markdown_report(results_path: str, report_path: str) -> None:
    """Read the results CSV and write the researcher-facing Markdown report."""
    discrepancies = []
    scanned       = []
    not_found     = []
    failed        = []
    matches       = 0
    total         = 0

    with open(results_path, newline="") as f:
        for row in csv.DictReader(f):
            total += 1
            s = row["status"]
            if s == "MATCH":
                matches += 1
            elif s == "DISCREPANCY":
                discrepancies.append(row)
            elif s == "SCANNED_PDF":
                scanned.append(row)
            elif s == "LABEL_NOT_FOUND":
                not_found.append(row)
            elif s in ("DOWNLOAD_FAILED", "NO_URL", "DATASET_PARSE_ERROR"):
                failed.append(row)

    lines = []
    lines.append("# Nebraska County Valuation Audit")
    lines.append("")
    lines.append(
        "Comparison of the `valuation` column in `nebraska_budgets_all.csv` "
        "against the **Total Certified Valuation** field in each county's "
        "official budget PDF filed with the Nebraska Auditor of Public Accounts."
    )
    lines.append("")
    lines.append(
        f"**Scope:** `subdivision_type = Counties`, fiscal years 2014-2015 through 2025-2026  "
    )
    lines.append(f"**Rows audited:** {total}  ")
    lines.append(f"**Verified matches:** {matches}  ")
    lines.append(f"**Discrepancies found:** {len(discrepancies)}  ")
    lines.append(f"**Scanned PDFs (unverifiable):** {len(scanned)}  ")
    lines.append(f"**Label not found in PDF:** {len(not_found)}  ")
    lines.append(f"**Download / parse failures:** {len(failed)}  ")
    lines.append("")
    lines.append("---")
    lines.append("")

    # ── Discrepancies ────────────────────────────────────────────────────────
    lines.append("## Discrepancies")
    lines.append("")
    if discrepancies:
        lines.append(
            "The following records have a dataset `valuation` value that differs "
            "from the PDF by more than 1 %. Values are shown as whole numbers "
            "(the PDF never stores cents for the certified valuation)."
        )
        lines.append("")
        lines.append(
            "| County | Fiscal Year | Dataset Value | PDF Value | % Diff | PDF Link |"
        )
        lines.append(
            "|--------|------------|--------------|-----------|--------|----------|"
        )
        for r in sorted(discrepancies, key=lambda x: (x["county_name"], x["fiscal_year"])):
            try:
                ds  = float(r["dataset_valuation"])
                pdf = float(r["pdf_valuation"])
                denom = max(abs(ds), abs(pdf), 1.0)
                pct = abs(pdf - ds) / denom * 100
                ds_fmt  = f"{ds:,.0f}"
                pdf_fmt = f"{pdf:,.0f}"
                pct_fmt = f"{pct:.1f}%"
            except ValueError:
                ds_fmt  = r["dataset_valuation"]
                pdf_fmt = r["pdf_valuation"]
                pct_fmt = "?"
            link = f"[PDF]({r['report_link']})"
            lines.append(
                f"| {r['county_name']} | {r['fiscal_year']} "
                f"| {ds_fmt} | {pdf_fmt} | {pct_fmt} | {link} |"
            )
        lines.append("")
        lines.append(
            "> **Note for researchers:** These values were likely entered "
            "incorrectly when the state compiled the CSV export. "
            "The PDF values above are taken directly from the official filed "
            "budget documents and should be considered authoritative."
        )
    else:
        lines.append("No discrepancies found.")
    lines.append("")
    lines.append("---")
    lines.append("")

    # ── Unverifiable rows ────────────────────────────────────────────────────
    lines.append("## Unverifiable Rows")
    lines.append("")
    lines.append(
        "These rows could not be verified because the PDF is image-based "
        "(scanned) and contains no machine-readable text, or the "
        "`Total Certified Valuation` label was not found in the extracted text."
    )
    lines.append("")
    unverifiable = sorted(
        scanned + not_found,
        key=lambda x: (x["county_name"], x["fiscal_year"]),
    )
    if unverifiable:
        lines.append("| County | Fiscal Year | Reason | PDF Link |")
        lines.append("|--------|------------|--------|----------|")
        for r in unverifiable:
            reason = "Scanned PDF" if r["status"] == "SCANNED_PDF" else "Label not found"
            link   = f"[PDF]({r['report_link']})"
            lines.append(
                f"| {r['county_name']} | {r['fiscal_year']} | {reason} | {link} |"
            )
    else:
        lines.append("None.")
    lines.append("")
    lines.append("---")
    lines.append("")

    # ── Download failures ────────────────────────────────────────────────────
    if failed:
        lines.append("## Download / Parse Failures")
        lines.append("")
        lines.append(
            "These rows could not be checked because the PDF could not be "
            "downloaded or the dataset value could not be parsed."
        )
        lines.append("")
        lines.append("| County | Fiscal Year | Status | Notes |")
        lines.append("|--------|------------|--------|-------|")
        for r in sorted(failed, key=lambda x: (x["county_name"], x["fiscal_year"])):
            lines.append(
                f"| {r['county_name']} | {r['fiscal_year']} "
                f"| {r['status']} | {r['notes']} |"
            )
        lines.append("")
        lines.append("---")
        lines.append("")

    lines.append("## Methodology")
    lines.append("")
    lines.append(
        "1. For each county record in `nebraska_budgets_all.csv` with "
        "`subdivision_type = Counties` and fiscal year 2014-2015 through "
        "2025-2026, the corresponding PDF was downloaded from the URL in "
        "the `report_link` column."
    )
    lines.append(
        "2. Text was extracted with `pdftotext`. "
        "PDFs that yield only whitespace/form-feeds are image-based scans "
        "and are marked **Scanned PDF**."
    )
    lines.append(
        "3. The text was searched for the label `Total Certified Valuation`. "
        "The numeric value following it was extracted, accounting for three "
        "observed PDF layouts (value directly after label, value after a `$` "
        "currency marker, or budget total appearing between the label and the "
        "actual valuation with a `$` marker separating them)."
    )
    lines.append(
        "4. The extracted PDF value was compared to the `valuation` field in "
        "the dataset. Differences exceeding 1 % are flagged as discrepancies."
    )
    lines.append(
        "5. PDFs were downloaded with a ~2.5-second delay between requests "
        "and cached locally to avoid repeated load on the state server."
    )

    with open(report_path, "w") as f:
        f.write("\n".join(lines) + "\n")

    print(f"\nReport written to {report_path}")


def main():
    os.makedirs(CACHE_DIR, exist_ok=True)

    # Load input data
    with open(INPUT_CSV, newline="") as f:
        all_rows = list(csv.DictReader(f))

    target_years = fiscal_year_range()
    rows = [
        r for r in all_rows
        if r["subdivision_type"] == TARGET_TYPE and r["fiscal_year"] in target_years
    ]
    print(f"Rows to audit: {len(rows)}")

    # Load already-completed results so we can resume safely
    done = load_existing_results(RESULTS_CSV)
    print(f"Already processed: {len(done)}")

    # Open results CSV (append mode if resuming)
    write_header = not os.path.exists(RESULTS_CSV)
    results_fields = [
        "county_name", "fiscal_year", "report_link",
        "dataset_valuation", "pdf_valuation", "status", "notes",
    ]

    with open(RESULTS_CSV, "a", newline="") as out_f:
        writer = csv.DictWriter(out_f, fieldnames=results_fields)
        if write_header:
            writer.writeheader()

        for idx, row in enumerate(rows, 1):
            key = (row["county_name"], row["fiscal_year"])
            if key in done:
                continue

            print(f"[{idx}/{len(rows)}] {row['county_name']} {row['fiscal_year']}")
            result = audit_row(row, CACHE_DIR)
            writer.writerow(result)
            out_f.flush()   # write immediately so a Ctrl-C doesn't lose work

            status = result["status"]
            if status == "DISCREPANCY":
                print(f"    *** DISCREPANCY: {result['notes']}")
            elif status == "MATCH":
                print(f"    ✓  Match: {result['pdf_valuation']}")
            else:
                print(f"    –  {status}: {result['notes']}")

    print("\nAll rows processed.  Writing Markdown report…")
    write_markdown_report(RESULTS_CSV, REPORT_MD)


if __name__ == "__main__":
    main()
