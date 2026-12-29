"""
Second-pass OCR audit for rows the main audit could not verify.

Handles two cases from valuation_audit_results.csv:
  SCANNED_PDF    — image-based PDF; pdftotext produced no text
  LABEL_NOT_FOUND — native PDF but 'Total Certified Valuation' label absent
                    (e.g. older levy-limit-form layout)

Strategy
--------
For each unverified row:
  1. Render up to MAX_PAGES pages to PNG with pdftoppm (200 DPI).
  2. Send each page image to glm-ocr via the Ollama API asking for
     "Total Certified Valuation".
  3. Collect every numeric value returned that is above MIN_VALUATION
     (county assessed values in Nebraska are always in the hundreds of
     millions; smaller numbers are misreads of per-fund tax levy amounts).
  4. Take the maximum — the countywide assessed value dominates all
     sub-fund valuations in the document.
  5. Stop scanning early once a value above EARLY_STOP_THRESHOLD is found.

Updates valuation_audit_results.csv in-place and regenerates
valuation_discrepancies.md when finished.

Usage:
    python3 ocr_unverified.py
"""

import base64
import csv
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from typing import Optional

# ── Configuration ──────────────────────────────────────────────────────────

RESULTS_CSV   = "valuation_audit_results.csv"
REPORT_MD     = "valuation_discrepancies.md"
CACHE_DIR     = "pdf_cache"

OLLAMA_URL    = "http://localhost:11434/api/chat"
OCR_MODEL     = "glm-ocr:latest"           # best performer in testing
OLLAMA_TIMEOUT = 180                        # seconds per page

MAX_PAGES            = 30      # don't render more than this many pages per PDF
RENDER_DPI           = 200     # higher = better OCR, slower + more RAM
MIN_VALUATION        = 50_000_000    # ignore values below $50 M (misreads)
EARLY_STOP_THRESHOLD = 100_000_000   # stop scanning once we find a value this large
DISCREPANCY_THRESHOLD = 0.01          # 1 % — same as main audit

# Pause between Ollama calls to avoid hammering the local server
OCR_PAGE_DELAY = 0.5

# ── Helpers ────────────────────────────────────────────────────────────────

def parse_number(text: str) -> Optional[float]:
    cleaned = re.sub(r"[,$]", "", text.strip())
    try:
        return float(cleaned)
    except ValueError:
        return None


def extract_number_from_response(response: str) -> Optional[float]:
    """
    Pull the first plausible number out of the model's free-text reply.
    Handles formats like:
        3,229,876,009
        $3,229,876,009
        3229876009
        Total Certified Valuation: 3,229,876,009
    Returns None if no number found or model said NOT FOUND / no value.
    """
    if re.search(r"not found|not present|no.*valuation|blank|empty", response, re.I):
        return None
    # Strip common prefixes the model sometimes adds
    cleaned = re.sub(r"(?i)(total certified valuation\s*[:=]?\s*\$?\s*)", "", response)
    # Find all numbers (with optional commas/decimals)
    candidates = re.findall(r"[\d,]+(?:\.\d+)?", cleaned)
    for c in candidates:
        val = parse_number(c)
        if val is not None and val >= MIN_VALUATION:
            return val
    return None


def ocr_page(image_path: str) -> Optional[float]:
    """Send one page image to glm-ocr and return the extracted valuation (or None)."""
    with open(image_path, "rb") as f:
        img_b64 = base64.b64encode(f.read()).decode()

    payload = {
        "model": OCR_MODEL,
        "messages": [{
            "role": "user",
            "content": (
                'This is a page from a Nebraska county government budget form. '
                'Find the field labeled "Total Certified Valuation" and return ONLY '
                'the dollar amount (digits and commas, no dollar sign, no other text). '
                'If the field is not visible on this page, respond with exactly: NOT FOUND'
            ),
            "images": [img_b64],
        }],
        "stream": False,
    }
    req = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=OLLAMA_TIMEOUT) as resp:
            result = json.loads(resp.read())
        return extract_number_from_response(result["message"]["content"])
    except Exception as exc:
        print(f"      Ollama error: {exc}")
        return None


def ocr_pdf(pdf_path: str) -> tuple[Optional[float], str]:
    """
    Render pages of *pdf_path* and OCR them one by one.

    Returns (best_value, notes_string).
    best_value is None if nothing usable was found.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        # Render up to MAX_PAGES pages
        prefix = os.path.join(tmpdir, "page")
        render = subprocess.run(
            [
                "pdftoppm",
                "-r", str(RENDER_DPI),
                "-f", "1",
                "-l", str(MAX_PAGES),
                "-png",
                pdf_path,
                prefix,
            ],
            capture_output=True,
        )
        if render.returncode != 0:
            return None, "pdftoppm failed"

        pages = sorted(
            os.path.join(tmpdir, f)
            for f in os.listdir(tmpdir)
            if f.endswith(".png")
        )
        if not pages:
            return None, "No pages rendered"

        candidates = []
        for i, page_path in enumerate(pages, 1):
            val = ocr_page(page_path)
            time.sleep(OCR_PAGE_DELAY)
            if val is not None:
                print(f"      Page {i}: {val:,.0f}")
                candidates.append(val)
                if val >= EARLY_STOP_THRESHOLD:
                    print(f"      Early stop at page {i}")
                    break
            else:
                print(f"      Page {i}: not found")

        if not candidates:
            return None, f"No valuation found in first {len(pages)} pages"

        best = max(candidates)
        notes = f"OCR ({OCR_MODEL}), {len(pages)} pages scanned, max of {len(candidates)} values found"
        return best, notes


# ── Core logic ─────────────────────────────────────────────────────────────

def compare(dataset_val_str: str, pdf_val: float) -> tuple[str, str]:
    """Return (status, notes) given a dataset value string and extracted PDF value."""
    try:
        ds_val = float(dataset_val_str)
    except (ValueError, TypeError):
        return "DATASET_PARSE_ERROR", f"Cannot parse dataset value: {dataset_val_str!r}"

    denom = max(abs(ds_val), abs(pdf_val), 1.0)
    pct_diff = abs(pdf_val - ds_val) / denom

    if pct_diff <= DISCREPANCY_THRESHOLD:
        return "MATCH", ""
    else:
        return "DISCREPANCY", (
            f"Dataset: {ds_val:,.0f}  |  PDF: {pdf_val:,.0f}  |  "
            f"Diff: {pct_diff*100:.1f}%"
        )


def process_row(row: dict) -> dict:
    """Attempt OCR for a single unverified row. Returns updated row dict."""
    county = row["county_name"]
    fy     = row["fiscal_year"]
    url    = row["report_link"]

    pdf_name = url.rstrip("/").split("/")[-1]
    pdf_path = os.path.join(CACHE_DIR, pdf_name)

    if not os.path.exists(pdf_path):
        row["status"] = "DOWNLOAD_MISSING"
        row["notes"]  = "PDF not in cache — re-run main audit first"
        return row

    print(f"  OCR: {county} {fy} ({pdf_name})")
    pdf_val, notes = ocr_pdf(pdf_path)

    if pdf_val is None:
        row["status"] = "OCR_NO_VALUE"
        row["notes"]  = notes
        return row

    row["pdf_valuation"] = f"{pdf_val:.0f}"
    status, cmp_notes = compare(row["dataset_valuation"], pdf_val)
    row["status"] = f"OCR_{status}"   # prefix so results are distinguishable
    row["notes"]  = f"{cmp_notes}  [{notes}]".strip(" []")

    if status == "DISCREPANCY":
        print(f"    *** OCR DISCREPANCY: {cmp_notes}")
    else:
        print(f"    ✓  OCR Match: {pdf_val:,.0f}")

    return row


# ── Report generation (copied & extended from main audit) ──────────────────

def write_markdown_report(results_path: str, report_path: str) -> None:
    discrepancies = []
    scanned_unverified = []
    ocr_no_value = []
    failed = []
    matches = 0
    total = 0

    with open(results_path, newline="") as f:
        for row in csv.DictReader(f):
            total += 1
            s = row["status"]
            if s in ("MATCH", "OCR_MATCH"):
                matches += 1
            elif s in ("DISCREPANCY", "OCR_DISCREPANCY"):
                discrepancies.append(row)
            elif s in ("SCANNED_PDF", "LABEL_NOT_FOUND", "OCR_NO_VALUE"):
                scanned_unverified.append(row)
            elif s not in ("MATCH", "OCR_MATCH"):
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
        "**Scope:** `subdivision_type = Counties`, fiscal years 2014-2015 through 2025-2026"
    )
    lines.append(f"**Rows audited:** {total}  ")
    lines.append(f"**Verified matches:** {matches}  ")
    lines.append(f"**Discrepancies found:** {len(discrepancies)}  ")
    lines.append(f"**Still unverifiable:** {len(scanned_unverified)}  ")
    lines.append(f"**Other failures:** {len(failed)}  ")
    lines.append("")
    lines.append("---")
    lines.append("")

    # Discrepancies
    lines.append("## Discrepancies")
    lines.append("")
    if discrepancies:
        lines.append(
            "The following records have a dataset `valuation` value that differs "
            "from the PDF by more than 1 %. Rows marked **OCR** were verified "
            "using local OCR (`glm-ocr`) because the PDF is image-based."
        )
        lines.append("")
        lines.append("| County | Fiscal Year | Dataset Value | PDF Value | % Diff | Method | PDF Link |")
        lines.append("|--------|------------|--------------|-----------|--------|--------|----------|")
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
                ds_fmt = r["dataset_valuation"]
                pdf_fmt = r["pdf_valuation"]
                pct_fmt = "?"
            method = "OCR" if r["status"].startswith("OCR_") else "Text"
            link = f"[PDF]({r['report_link']})"
            lines.append(
                f"| {r['county_name']} | {r['fiscal_year']} "
                f"| {ds_fmt} | {pdf_fmt} | {pct_fmt} | {method} | {link} |"
            )
        lines.append("")
        lines.append(
            "> **Note for researchers:** These values were likely entered "
            "incorrectly when the state compiled the CSV export. "
            "The PDF values are taken from the official filed budget documents "
            "and should be considered authoritative. OCR-sourced values should "
            "be independently confirmed by opening the linked PDF."
        )
    else:
        lines.append("No discrepancies found.")
    lines.append("")
    lines.append("---")
    lines.append("")

    # Unverifiable
    lines.append("## Still Unverifiable")
    lines.append("")
    if scanned_unverified:
        lines.append(
            "These rows could not be verified even after OCR attempts. "
            "Manual inspection of the linked PDF is required."
        )
        lines.append("")
        lines.append("| County | Fiscal Year | Reason | PDF Link |")
        lines.append("|--------|------------|--------|----------|")
        for r in sorted(scanned_unverified, key=lambda x: (x["county_name"], x["fiscal_year"])):
            reason_map = {
                "SCANNED_PDF":      "Scanned PDF, OCR not yet attempted",
                "LABEL_NOT_FOUND":  "Different form layout, OCR not yet attempted",
                "OCR_NO_VALUE":     "OCR attempted, no valid value extracted",
            }
            reason = reason_map.get(r["status"], r["status"])
            if r["notes"]:
                reason += f" ({r['notes']})"
            link = f"[PDF]({r['report_link']})"
            lines.append(
                f"| {r['county_name']} | {r['fiscal_year']} | {reason} | {link} |"
            )
    else:
        lines.append("None — all rows either verified or failed with a known error.")
    lines.append("")
    lines.append("---")
    lines.append("")

    # Failures
    if failed:
        lines.append("## Download / Parse Failures")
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
        "2025-2026, the PDF from `report_link` was downloaded and cached."
    )
    lines.append(
        "2. **Text extraction:** `pdftotext` was run first. If the PDF yields "
        "machine-readable text, the `Total Certified Valuation` label was "
        "located and the adjacent value extracted, handling three observed "
        "PDF layouts."
    )
    lines.append(
        "3. **OCR fallback:** For image-based (scanned) PDFs and PDFs using a "
        "different form layout, pages were rendered to PNG at 200 DPI with "
        "`pdftoppm` and sent to `glm-ocr` (via Ollama) one page at a time. "
        "All values above $50 M were collected; the maximum was taken as the "
        "county certified valuation (the countywide assessed value always "
        "exceeds per-fund levy amounts). Scanning stopped early once a value "
        "above $100 M was found."
    )
    lines.append(
        "4. Differences exceeding 1 % are flagged as discrepancies. "
        "OCR-sourced values should be independently confirmed against the "
        "source PDF."
    )
    lines.append(
        "5. All PDFs were cached locally; downloads used a polite delay "
        "between requests."
    )

    with open(report_path, "w") as f:
        f.write("\n".join(lines) + "\n")
    print(f"\nReport written to {report_path}")


# ── Main ───────────────────────────────────────────────────────────────────

def main():
    if not os.path.exists(RESULTS_CSV):
        print(f"ERROR: {RESULTS_CSV} not found — run audit_county_valuations.py first.")
        sys.exit(1)

    # Read all rows
    with open(RESULTS_CSV, newline="") as f:
        all_rows = list(csv.DictReader(f))
        fieldnames = csv.DictReader(open(RESULTS_CSV)).fieldnames

    targets = ["SCANNED_PDF", "LABEL_NOT_FOUND"]
    todo = [r for r in all_rows if r["status"] in targets]
    print(f"Rows to OCR: {len(todo)}  (of {len(all_rows)} total)")

    if not todo:
        print("Nothing to do.")
        write_markdown_report(RESULTS_CSV, REPORT_MD)
        return

    # Build an index for fast lookup & update
    row_index = {(r["county_name"], r["fiscal_year"]): i for i, r in enumerate(all_rows)}

    processed = 0
    for row in todo:
        updated = process_row(dict(row))
        idx = row_index[(updated["county_name"], updated["fiscal_year"])]
        all_rows[idx] = updated
        processed += 1

        # Write the full CSV after every row so progress is never lost
        with open(RESULTS_CSV, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(all_rows)

        print(f"  [{processed}/{len(todo)}] saved")

    print("\nOCR pass complete. Writing report…")
    write_markdown_report(RESULTS_CSV, REPORT_MD)


if __name__ == "__main__":
    main()
