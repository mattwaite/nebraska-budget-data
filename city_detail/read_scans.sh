#!/bin/bash
# Read the first 14 pages of each filing in pdf_cache with Apple's on-device
# text recognition. macOS only; needs poppler and imagemagick.
# Skips files already read, so it is safe to run again.
# Usage: city_detail/read_scans.sh
cd "$(dirname "$0")" || exit 1
WORK=$(mktemp -d)
swiftc -O read_scans.swift -o "$WORK/read_scans" || exit 1
mkdir -p scan_text
export WORK
one() {
  b=${1%.pdf}
  [ -s "scan_text/$b.tsv" ] && return 0
  [ -s "../pdf_cache/$1" ] || return 0
  mkdir -p "$WORK/$b"
  pdftoppm -r 200 -gray -f 1 -l 14 -png "../pdf_cache/$1" "$WORK/$b/$b" 2>/dev/null
  for i in "$WORK/$b"/*.png; do magick "$i" -deskew 40% +repage "$i"; done
  "$WORK/read_scans" "$WORK/$b"/*.png > "$WORK/$b/out.tsv"
  mv "$WORK/$b/out.tsv" "scan_text/$b.tsv"
  rm -r "${WORK:?}/${b:?}"
}
export -f one
python3 -c 'import csv
for r in csv.DictReader(open("filing_list.csv")): print(r["file"])' |
  tr '\n' '\0' | xargs -0 -P 6 -I{} bash -c 'one "$1"' _ {}
rm -r "${WORK:?}"
